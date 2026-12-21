#!/usr/bin/env python3
"""
Observability tracing for MetaForge (enhancement wave, 2026-12-21).

Inspired by the tracing/observability patterns in the OpenAI Agents SDK,
LangGraph/LangSmith, and the Hugging Face smolagents cookbook examples:
every agent step, tool call, generation and reflection decision becomes a
structured span with timing, attributes and a parent, so a run can be
audited after the fact instead of reconstructed from print statements.

MetaForge twist, following Doug's values:
  * mental_privacy -- attribute values are redacted by default when they
    look like private content (keys named like secrets, long free text is
    truncated + hashed), so traces can be shared without leaking minds.
  * hash-chained events -- each finished span extends a SHA-256 chain, so
    tampering with a stored trace is detectable (same spirit as the
    inner-voice audit chain).
  * honest metrics -- durations are measured, counts are counted; nothing
    is estimated or embellished.

Standard library only. No code copied from any cookbook; patterns
reimplemented from scratch.

    python3 tracing.py    # demo trace of a tiny evolution run
"""
from __future__ import annotations

import hashlib
import json
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field

REDACT_KEYS = ("password", "token", "secret", "api_key", "apikey",
               "private", "thought", "mind", "seed_phrase")
MAX_TEXT = 120


def _redact_value(key: str, value):
    """Redact secret-looking values; truncate+hash long free text."""
    lowered = str(key).lower()
    if any(marker in lowered for marker in REDACT_KEYS):
        return "[redacted: mental_privacy]"
    if isinstance(value, str) and len(value) > MAX_TEXT:
        digest = hashlib.sha256(value.encode()).hexdigest()[:12]
        return f"{value[:MAX_TEXT]}... [truncated sha256:{digest}]"
    if isinstance(value, dict):
        return {k: _redact_value(k, v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_redact_value(key, v) for v in value]
    return value


@dataclass
class Span:
    name: str
    span_id: str
    parent_id: str | None
    start: float
    end: float | None = None
    attributes: dict = field(default_factory=dict)
    events: list = field(default_factory=list)
    status: str = "running"          # running | ok | error
    error: str | None = None
    chain_hash: str | None = None
    finish_seq: int = -1

    @property
    def duration_ms(self) -> float | None:
        if self.end is None:
            return None
        return round((self.end - self.start) * 1000, 3)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "span_id": self.span_id,
            "parent_id": self.parent_id,
            "duration_ms": self.duration_ms,
            "status": self.status,
            "error": self.error,
            "attributes": self.attributes,
            "events": self.events,
            "chain_hash": self.chain_hash,
        }


class Tracer:
    """A tiny structured tracer with a tamper-evident hash chain.

    clock is injectable so tests are deterministic.
    """

    def __init__(self, service: str = "metaforge", clock=time.perf_counter):
        self.service = service
        self.clock = clock
        self.trace_id = uuid.uuid4().hex[:16]
        self.spans: list[Span] = []
        self._stack: list[Span] = []
        self._chain = "0" * 64
        self._finish_counter = 0

    # ------------------------------------------------------------ spans
    @contextmanager
    def span(self, name: str, **attributes):
        parent = self._stack[-1].span_id if self._stack else None
        current = Span(
            name=name,
            span_id=uuid.uuid4().hex[:12],
            parent_id=parent,
            start=self.clock(),
            attributes={k: _redact_value(k, v) for k, v in attributes.items()},
        )
        self.spans.append(current)
        self._stack.append(current)
        try:
            yield current
            current.status = "ok"
        except Exception as exc:                      # record, then re-raise
            current.status = "error"
            current.error = f"{type(exc).__name__}: {exc}"
            raise
        finally:
            current.end = self.clock()
            self._stack.pop()
            payload = json.dumps(
                {k: current.to_dict()[k]
                 for k in ("name", "span_id", "parent_id", "status",
                           "attributes", "events")},
                sort_keys=True, default=str)
            self._chain = hashlib.sha256(
                (self._chain + payload).encode()).hexdigest()
            current.chain_hash = self._chain
            current.finish_seq = self._finish_counter
            self._finish_counter += 1

    def event(self, name: str, **attributes) -> None:
        """Attach a point-in-time event to the current span (or a root note)."""
        entry = {"name": name,
                 "attributes": {k: _redact_value(k, v)
                                for k, v in attributes.items()}}
        if self._stack:
            self._stack[-1].events.append(entry)
        else:
            with self.span("note"):
                self._stack[-1].events.append(entry)

    def set_attribute(self, key: str, value) -> None:
        if self._stack:
            self._stack[-1].attributes[key] = _redact_value(key, value)

    # ------------------------------------------------------------ output
    def verify_chain(self) -> bool:
        """Recompute the hash chain; False means the trace was altered."""
        chain = "0" * 64
        for span in sorted(self.spans, key=lambda s: s.finish_seq):
            if span.end is None:
                return False
            payload = json.dumps(
                {k: span.to_dict()[k]
                 for k in ("name", "span_id", "parent_id", "status",
                           "attributes", "events")},
                sort_keys=True, default=str)
            chain = hashlib.sha256((chain + payload).encode()).hexdigest()
            if chain != span.chain_hash:
                return False
        return chain == self._chain

    def summary(self) -> dict:
        by_name: dict[str, dict] = {}
        for span in self.spans:
            row = by_name.setdefault(
                span.name, {"count": 0, "errors": 0, "total_ms": 0.0})
            row["count"] += 1
            row["errors"] += 1 if span.status == "error" else 0
            row["total_ms"] += span.duration_ms or 0.0
        for row in by_name.values():
            row["mean_ms"] = round(row["total_ms"] / row["count"], 3)
            row["total_ms"] = round(row["total_ms"], 3)
        return {
            "service": self.service,
            "trace_id": self.trace_id,
            "spans": len(self.spans),
            "errors": sum(1 for s in self.spans if s.status == "error"),
            "chain_valid": self.verify_chain(),
            "by_name": by_name,
        }

    def to_dict(self) -> dict:
        return {"service": self.service, "trace_id": self.trace_id,
                "summary": self.summary(),
                "spans": [s.to_dict() for s in self.spans]}

    def export(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, indent=2)
            fh.write("\n")

    def render_tree(self) -> str:
        """Human-readable indented span tree for reports."""
        children: dict[str | None, list[Span]] = {}
        for span in self.spans:
            children.setdefault(span.parent_id, []).append(span)
        lines = []

        def walk(parent_id, depth):
            for span in children.get(parent_id, []):
                mark = "ok " if span.status == "ok" else "ERR"
                lines.append(
                    f"{'  ' * depth}[{mark}] {span.name} "
                    f"({span.duration_ms} ms)")
                for ev in span.events:
                    lines.append(f"{'  ' * (depth + 1)}- {ev['name']}")
                walk(span.span_id, depth + 1)

        walk(None, 0)
        return "\n".join(lines)


def demo() -> dict:
    import random

    import metaforge as mf

    tracer = Tracer()
    rng = random.Random(7)
    with tracer.span("evolve_all", seed=7):
        bandit = mf.OperatorBandit()
        for task in mf.make_tasks(rng):
            with tracer.span("evolve_task", task=task.name):
                result = mf.evolve(task, bandit, rng, generations=25)
                tracer.event("held_out", fitness=result["held_out_test_fitness"])
    print(tracer.render_tree())
    print(json.dumps(tracer.summary(), indent=2))
    return tracer.summary()


if __name__ == "__main__":
    demo()
