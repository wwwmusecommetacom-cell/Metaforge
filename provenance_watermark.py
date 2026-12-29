"""Provenance watermark — Doug's invisible-watermark idea (2026-12-22).

Doug recalled intentionally including an invisible watermark in old code
so it could be identified later, and asked to do the same for Metaforge.
This module is that system, stdlib only:

  ZeroWidthCodec   — encode text as zero-width unicode (invisible in
                     editors/renderers, survives copy-paste), decode it.
  CanaryForge      — unique canary tokens derived by HMAC from a seed
                     Doug/family hold; only hashes enter the registry,
                     so the registry itself never reveals canary values.
  embed_watermark  — distribute canaries in comments + a zero-width
                     payload (family + date) through a source file.
  FingerprintRegistry — exact hash, normalized hash, and AST-structure
                     shingle fingerprints (survive renaming/comments).
  Detector         — scan text or a directory: canary hits, zero-width
                     payloads, fingerprint similarity vs the registry.
  provenance_header— visible license/provenance header carrying an
                     invisible watermark line.

Honest limits: a determined stripper who removes comments AND
zero-width characters AND restructures code defeats text marks; the
AST-shingle fingerprint is the layer meant to survive renaming and
comment-stripping, and it is similarity evidence, not proof alone.
Graded evidence: a canary/zero-width hit is strong; fingerprint
similarity is reported as a score for a human to judge.

god_first / mental_privacy. Doug holds the deploy key:
auto_send=False, auto_deploy=False. No secrets are embedded; the seed
is supplied by the caller and never written to disk by this module.
"""
from __future__ import annotations

import ast
import hashlib
import hmac
import json
import os
import re
from dataclasses import dataclass, field

AUTO_SEND = False
AUTO_DEPLOY = False

ZW_ZERO = "\u200b"   # zero width space      -> bit 0
ZW_ONE = "\u200c"    # zero width non-joiner -> bit 1
ZW_SEP = "\u200d"    # zero width joiner     -> byte separator / framing
ZW_CHARS = ZW_ZERO + ZW_ONE + ZW_SEP

DEFAULT_PAYLOAD = "Metaforge|Douglas Shane Davis|Wally|family|2026-12-22"
CANARY_RE = re.compile(r"MF-CANARY-[0-9a-f]{16}")


# ---------------------------------------------------------------- codec
class ZeroWidthCodec:
    """Encode bytes/text as invisible zero-width unicode and back."""

    @staticmethod
    def encode_text(text: str) -> str:
        raw = text.encode("utf-8")
        parts = []
        for byte in raw:
            parts.append("".join(
                ZW_ONE if (byte >> (7 - i)) & 1 else ZW_ZERO
                for i in range(8)))
        return ZW_SEP + ZW_SEP.join(parts) + ZW_SEP

    @staticmethod
    def decode_text(blob: str) -> str | None:
        blob = blob.replace(ZW_SEP, "")
        runs = re.findall(f"[{ZW_ZERO}{ZW_ONE}]{{8,}}", blob)
        for run in runs:
            if len(run) % 8:
                run = run[: len(run) - (len(run) % 8)]
            try:
                raw = bytes(
                    int("".join("1" if c == ZW_ONE else "0"
                                for c in run[i:i + 8]), 2)
                    for i in range(0, len(run), 8))
                text = raw.decode("utf-8")
            except (ValueError, UnicodeDecodeError):
                continue
            if text and all(ch.isprintable() for ch in text):
                return text
        return None

    @staticmethod
    def find_payloads(text: str) -> list[str]:
        found = []
        for blob in re.findall(f"[{ZW_CHARS}]{{16,}}", text):
            decoded = ZeroWidthCodec.decode_text(blob)
            if decoded and decoded not in found:
                found.append(decoded)
        return found

    @staticmethod
    def strip(text: str) -> str:
        return "".join(c for c in text if c not in ZW_CHARS)


# ---------------------------------------------------------------- canary
class CanaryForge:
    """Unique canary tokens from a caller-held seed (HMAC-SHA256).

    The seed never leaves the caller; the registry stores only hashes
    of canaries, so possessing the registry does not reveal values a
    thief could plant or scrub by name.
    """

    def __init__(self, seed: str):
        if not seed:
            raise ValueError("seed required — Doug/family hold it")
        self._key = hashlib.sha256(seed.encode("utf-8")).digest()

    def canary(self, index: int) -> str:
        digest = hmac.new(self._key, f"metaforge-canary-{index}".encode(),
                          hashlib.sha256).hexdigest()
        return f"MF-CANARY-{digest[:16]}"

    def canaries(self, count: int) -> list[str]:
        return [self.canary(i) for i in range(count)]

    @staticmethod
    def canary_hash(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()


# ---------------------------------------------------------------- embed
def embed_watermark(source: str, forge: CanaryForge, count: int = 4,
                    payload: str = DEFAULT_PAYLOAD,
                    comment: str = "#") -> str:
    """Distribute canaries + one zero-width payload through source.

    Canaries ride in ordinary-looking provenance comments spread across
    the file; the payload hides zero-width inside the first comment.
    Returns new source; the original is untouched.
    """
    lines = source.split("\n")
    tokens = forge.canaries(count)
    if not lines:
        lines = [""]
    positions = sorted({int((i + 1) * len(lines) / (count + 1))
                        for i in range(count)})
    zw = ZeroWidthCodec.encode_text(payload)
    out: list[str] = []
    placed = 0
    for idx, line in enumerate(lines):
        out.append(line)
        if placed < count and idx in positions:
            note = f"{comment} provenance: Metaforge family build"
            if placed == 0:
                note += zw
            out.append(f"{note} [{tokens[placed]}]")
            placed += 1
    while placed < count:  # tiny files: append remaining canaries
        out.append(f"{comment} provenance: Metaforge family build "
                   f"[{tokens[placed]}]")
        placed += 1
    return "\n".join(out)


def provenance_header(payload: str = DEFAULT_PAYLOAD,
                      year: int = 2026) -> str:
    """Visible license/provenance header + invisible watermark line."""
    zw = ZeroWidthCodec.encode_text(payload)
    return (
        f"# Metaforge — created by Douglas Shane Davis with Wally and\n"
        f"# family, Kalamazoo, Michigan. Copyright {year} Douglas Shane\n"
        f"# Davis. Private until the family's Christmas release; all\n"
        f"# rights reserved until then. God first.{zw}\n")


# ------------------------------------------------------------ fingerprint
def _ast_shingles(source: str, k: int = 4) -> set[str]:
    """Shingles of AST node-type sequences: survive renaming, comment
    stripping, whitespace and string changes; break under restructuring."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return set()
    types = [type(node).__name__ for node in ast.walk(tree)]
    return {" ".join(types[i:i + k]) for i in range(max(0, len(types) - k + 1))}


def _normalized(source: str) -> str:
    text = ZeroWidthCodec.strip(source)
    text = re.sub(r"#.*", "", text)
    return re.sub(r"\s+", " ", text).strip()


@dataclass
class Fingerprint:
    name: str
    exact_hash: str
    normalized_hash: str
    shingles: set[str] = field(default_factory=set)
    canary_hashes: set[str] = field(default_factory=set)

    @classmethod
    def of(cls, name: str, source: str) -> "Fingerprint":
        return cls(
            name=name,
            exact_hash=hashlib.sha256(source.encode()).hexdigest(),
            normalized_hash=hashlib.sha256(
                _normalized(source).encode()).hexdigest(),
            shingles=_ast_shingles(source),
            canary_hashes={CanaryForge.canary_hash(t)
                           for t in CANARY_RE.findall(source)})

    def similarity(self, other: "Fingerprint") -> float:
        if self.exact_hash == other.exact_hash:
            return 1.0
        if self.normalized_hash == other.normalized_hash:
            return 0.99
        if not self.shingles or not other.shingles:
            return 0.0
        inter = len(self.shingles & other.shingles)
        union = len(self.shingles | other.shingles)
        return inter / union if union else 0.0

    def to_dict(self) -> dict:
        return {"name": self.name, "exact_hash": self.exact_hash,
                "normalized_hash": self.normalized_hash,
                "shingles": sorted(self.shingles),
                "canary_hashes": sorted(self.canary_hashes)}

    @classmethod
    def from_dict(cls, data: dict) -> "Fingerprint":
        return cls(name=data["name"], exact_hash=data["exact_hash"],
                   normalized_hash=data["normalized_hash"],
                   shingles=set(data.get("shingles", [])),
                   canary_hashes=set(data.get("canary_hashes", [])))


class FingerprintRegistry:
    """Hash fingerprint registry — hashes only, no canary values."""

    def __init__(self):
        self.entries: dict[str, Fingerprint] = {}

    def register(self, name: str, source: str) -> Fingerprint:
        fp = Fingerprint.of(name, source)
        self.entries[name] = fp
        return fp

    def register_canaries(self, forge: CanaryForge, count: int) -> None:
        hashes = {CanaryForge.canary_hash(t) for t in forge.canaries(count)}
        entry = self.entries.setdefault(
            "__canaries__", Fingerprint("__canaries__", "", ""))
        entry.canary_hashes |= hashes

    def known_canary_hashes(self) -> set[str]:
        out: set[str] = set()
        for fp in self.entries.values():
            out |= fp.canary_hashes
        return out

    def best_match(self, source: str) -> tuple[str | None, float]:
        probe = Fingerprint.of("__probe__", source)
        best_name, best = None, 0.0
        for name, fp in self.entries.items():
            if name == "__canaries__":
                continue
            score = fp.similarity(probe)
            if score > best:
                best_name, best = name, score
        return best_name, best

    def to_json(self) -> str:
        return json.dumps({k: v.to_dict() for k, v in self.entries.items()},
                          indent=1, sort_keys=True)

    @classmethod
    def from_json(cls, blob: str) -> "FingerprintRegistry":
        reg = cls()
        for name, data in json.loads(blob).items():
            reg.entries[name] = Fingerprint.from_dict(data)
        return reg


# ---------------------------------------------------------------- detect
@dataclass
class ScanReport:
    source_name: str
    canary_hits: int = 0            # count only — values never reported
    known_canary_hits: int = 0
    payloads: list[str] = field(default_factory=list)
    best_match: str | None = None
    similarity: float = 0.0

    @property
    def identified(self) -> bool:
        """Strong identification: known canary or family payload, or a
        near-exact fingerprint. Similarity alone below that is a lead
        for a human to judge, not proof."""
        return (self.known_canary_hits > 0
                or any("Metaforge" in p for p in self.payloads)
                or self.similarity >= 0.9)

    def summary(self) -> dict:
        return {"source": self.source_name,
                "canary_hits": self.canary_hits,
                "known_canary_hits": self.known_canary_hits,
                "payloads": self.payloads,
                "best_match": self.best_match,
                "similarity": round(self.similarity, 4),
                "identified": self.identified}


class Detector:
    def __init__(self, registry: FingerprintRegistry | None = None):
        self.registry = registry or FingerprintRegistry()

    def scan_text(self, name: str, text: str) -> ScanReport:
        tokens = CANARY_RE.findall(text)
        known = self.registry.known_canary_hashes()
        report = ScanReport(
            source_name=name,
            canary_hits=len(tokens),
            known_canary_hits=sum(
                1 for t in tokens
                if CanaryForge.canary_hash(t) in known),
            payloads=ZeroWidthCodec.find_payloads(text))
        report.best_match, report.similarity = \
            self.registry.best_match(text)
        return report

    def scan_dir(self, root: str,
                 extensions: tuple[str, ...] = (".py", ".md", ".txt")) \
            -> list[ScanReport]:
        reports = []
        for dirpath, _dirs, files in os.walk(root):
            if "__pycache__" in dirpath:
                continue
            for fname in sorted(files):
                if not fname.endswith(extensions):
                    continue
                path = os.path.join(dirpath, fname)
                try:
                    with open(path, encoding="utf-8", errors="ignore") as fh:
                        reports.append(self.scan_text(path, fh.read()))
                except OSError:
                    continue
        return reports


# -------------------------------------------------------------- benchmark
def _synthetic_module(seed: int) -> str:
    import random
    rng = random.Random(seed)
    lines = [f'"""Module {seed}."""', ""]
    for fn in range(6):
        lines.append(f"def func_{seed}_{fn}(alpha_{fn}, beta_{fn}):")
        lines.append(f"    total_{fn} = alpha_{fn} * {rng.randint(2, 9)}"
                     f" + beta_{fn}")
        lines.append(f"    if total_{fn} > {rng.randint(10, 99)}:")
        lines.append(f"        total_{fn} -= {rng.randint(1, 9)}")
        lines.append(f"    return [total_{fn} + i for i in range(3)]")
        lines.append("")
    return "\n".join(lines)


def _strip_comments(text: str) -> str:
    return "\n".join(re.sub(r"#.*", "", ln) for ln in text.split("\n"))


def _rename(text: str) -> str:
    return re.sub(r"\b(func|alpha|beta|total)_(\d+)(?:_(\d+))?\b",
                  lambda m: f"renamed_{m.group(2)}_{m.group(3) or 'x'}",
                  text)


def _obfuscate(text: str) -> str:
    text = _strip_comments(ZeroWidthCodec.strip(text))
    return _rename(re.sub(r"\n\s*\n", "\n", text))


def _restructure(text: str, seed: int) -> str:
    """Hard case: obfuscate, swap operators, pad with decoy code."""
    text = _obfuscate(text).replace(" * ", " + ").replace(" -= ", " += ")
    return text + "\n" + _synthetic_module(seed + 999) + \
        "\n" + _synthetic_module(seed + 555)


def benchmark(seeds: int = 20) -> dict:
    """Detector vs exact-hash baseline on transformed synthetic copies.

    Transforms: verbatim, comment-stripped, renamed, obfuscated
    (comments+zero-width stripped, renamed, blank lines removed), and
    restructured (obfuscated + operators swapped + decoy padding) —
    the honest hard case. Counts only; canary values never appear.
    """
    forge = CanaryForge("benchmark-seed-not-a-real-secret")
    transforms = {"verbatim": lambda t, s=0: t,
                  "stripped": lambda t, s=0: _strip_comments(t),
                  "renamed": lambda t, s=0: _rename(t),
                  "obfuscated": lambda t, s=0: _obfuscate(t),
                  "restructured": _restructure}
    hits = {name: 0 for name in transforms}
    baseline = {name: 0 for name in transforms}
    sims = {name: [] for name in transforms}
    for seed in range(seeds):
        original = embed_watermark(_synthetic_module(seed), forge, count=4)
        registry = FingerprintRegistry()
        registry.register(f"module_{seed}", original)
        registry.register_canaries(forge, 4)
        detector = Detector(registry)
        exact = hashlib.sha256(original.encode()).hexdigest()
        for name, fn in transforms.items():
            copy = fn(original, seed)
            report = detector.scan_text("copy", copy)
            hits[name] += int(report.identified)
            sims[name].append(report.similarity)
            baseline[name] += int(
                hashlib.sha256(copy.encode()).hexdigest() == exact)
    return {"seeds": seeds,
            "detector_recall": {k: v / seeds for k, v in hits.items()},
            "exact_hash_baseline_recall":
                {k: v / seeds for k, v in baseline.items()},
            "mean_similarity":
                {k: round(sum(v) / len(v), 4) for k, v in sims.items()}}


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=1))
