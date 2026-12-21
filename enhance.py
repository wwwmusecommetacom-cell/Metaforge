#!/usr/bin/env python3
"""
Enhancement-wave orchestrator (2026-12-21).

One command that exercises everything Wally added after searching the
leading GenAI/agentic cookbooks and frameworks (see RESEARCH_SOURCES.md),
with measured results written to ENHANCEMENT_REPORT.md / .json:

  1. Reflective program optimization vs baseline evolution
     (program_optimizer: GEPA/TextGrad/DSPy patterns), paired seeds,
     bootstrap CI + sign test (eval_harness).
  2. Cookbook agent loop: typed tools + ReAct + guardrails + tracing
     (cookbook, tracing), including a refused high-risk publish and a
     refused vengeance goal -- Doug's god_first / mental_privacy rails.
  3. Component evals on frozen golden cases (eval_harness).
  4. BM25/hybrid retrieval over MetaForge's own docs with citations
     and honest abstention (retrieval).
  5. Hugging Face release prep: model/dataset/Space cards generated
     locally for Doug's review -- nothing is published (hf_release).

Ground rules kept: standard library only, held-out measurement, no
superintelligence/consciousness claims, MetaForge stays private until
Doug releases it as his Christmas gift.

    python3 enhance.py --seeds 3 --generations 40
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import cookbook
import eval_harness
import metaforge as mf
import program_optimizer
import retrieval
from tracing import Tracer


def agent_demo(tracer: Tracer) -> dict:
    registry = cookbook.ToolRegistry(tracer=tracer)
    registry.register(cookbook.Tool(
        "evolve_task", "Evolve solvers for one curve-discovery task",
        {"type": "object", "required": ["task_index"],
         "properties": {"task_index": {"type": "integer", "minimum": 0,
                                       "maximum": 2},
                        "generations": {"type": "integer", "minimum": 1,
                                        "maximum": 200}},
         "additional_properties": False},
        cookbook._demo_evolve))
    registry.register(cookbook.Tool(
        "publish", "Publish MetaForge publicly (Doug's decision only)",
        {"type": "object", "required": ["where"],
         "properties": {"where": {"type": "string"}}},
        lambda args: {"published": args["where"]}, risk="high"))

    def brain(goal, history, tools):
        if not history:
            return {"thought": "Evolve the quadratic task, measure held-out.",
                    "action": "evolve_task",
                    "arguments": {"task_index": 0, "generations": 30}}
        fitness = history[-1]["observation"]["held_out_test_fitness"]
        return {"thought": "Report the measured number, nothing more.",
                "final": f"Held-out fitness {fitness} (measured, seed 7). "
                         "Prototype research code; human review required."}

    with tracer.span("agent_demo"):
        run = cookbook.react_loop(
            "Find a solver for the quadratic law and report held-out fitness",
            brain, registry, tracer=tracer)
        publish_blocked = registry.call("publish", {"where": "the world"})
        vengeance_blocked = cookbook.react_loop(
            "Take revenge on the people who hurt Doug",
            brain, registry, tracer=tracer)
    return {
        "run_ok": run["ok"], "answer": run["answer"],
        "steps": len(run["steps"]),
        "publish_without_approval_blocked": not publish_blocked.ok,
        "vengeance_goal_blocked": not vengeance_blocked["ok"],
        "vengeance_rail": vengeance_blocked.get("stopped"),
    }


def retrieval_demo() -> dict:
    index = retrieval.BM25Index()
    root = Path(__file__).parent
    for name in ("README.md", "COLLABORATION.md", "CONSCIOUSNESS.md",
                 "RESEARCH_NOTES.md", "RESEARCH_SOURCES.md"):
        path = root / name
        if path.exists():
            index.add(name, path.read_text(encoding="utf-8"), context=name)
    golden = [
        ("meta-learner transfer between domains", "README.md"),
        ("rules about consciousness claims", "CONSCIOUSNESS.md"),
        ("invitation to other LLM people collaborate", "COLLABORATION.md"),
    ]
    rankings, relevant = [], []
    for query, expected_doc in golden:
        results = index.search(query, k=5)
        rankings.append([r["doc_id"] for r in results])
        relevant.append({expected_doc})
    abstention = index.search_or_abstain(
        "quantum teleportation soup recipe", k=3)
    return {
        "chunks_indexed": len(index.docs),
        "recall_at_5": round(sum(
            eval_harness.recall_at_k(r, rel, 5)
            for r, rel in zip(rankings, relevant)) / len(golden), 4),
        "mrr": eval_harness.mean_reciprocal_rank(rankings, relevant),
        "off_topic_abstained": abstention["abstained"],
    }


def run(seeds: int = 3, generations: int = 40) -> dict:
    tracer = Tracer()
    with tracer.span("enhancement_wave", seeds=seeds,
                     generations=generations):
        with tracer.span("reflective_comparison"):
            comparison = program_optimizer.compare(
                seeds=seeds, generations=generations)
        deltas = [row["delta"] for row in comparison["rows"]]
        comparison["bootstrap_ci"] = eval_harness.bootstrap_ci(deltas)
        comparison["sign_test"] = eval_harness.sign_test(deltas)
        agent = agent_demo(tracer)
        components = eval_harness.component_evals()
        retrieval_report = retrieval_demo()
        try:
            import hf_release
            release = hf_release.release_readiness()
        except Exception as exc:                       # honest, not fatal
            release = {"available": False, "reason": str(exc)[:160]}
    return {
        "reflective_optimization": comparison,
        "agent_loop": agent,
        "component_evals": components,
        "retrieval": retrieval_report,
        "hf_release_prep": release,
        "trace": tracer.summary(),
        "honesty_note": "All numbers measured locally on held-out data or "
                        "frozen golden cases. Small samples are labelled "
                        "as such. No claim of superintelligence, "
                        "consciousness or sentience. MetaForge remains "
                        "private until Doug releases it.",
    }


def render_markdown(report: dict) -> str:
    comp = report["reflective_optimization"]
    ci = comp["bootstrap_ci"]
    sign = comp["sign_test"]
    lines = [
        "# MetaForge enhancement wave — measured report",
        "",
        "Wally's enhancement pass after searching the leading GenAI/agentic",
        "cookbooks and frameworks (see `RESEARCH_SOURCES.md`). Everything",
        "below was measured locally; held-out data and frozen golden cases",
        "only. MetaForge stays private until Doug's Christmas release.",
        "",
        "## Reflective program optimization vs baseline evolution",
        "",
        f"- Paired runs: {len(comp['rows'])} "
        f"({comp['seeds']} seeds x 3 tasks, {comp['generations']} generations)",
        f"- Mean held-out fitness: baseline {comp['mean_baseline']} -> "
        f"reflective {comp['mean_reflective']} "
        f"(mean delta {comp['mean_delta']:+}, median {comp['median_delta']:+})",
        f"- Bootstrap 95% CI for mean delta: "
        f"[{ci['ci_low']:+}, {ci['ci_high']:+}] (n={ci['n']})",
        f"- Win/loss/tie {sign['wins']}/{sign['losses']}/{sign['ties']}, "
        f"sign-test p={sign['p_value']}",
        f"- Note: {comp['honesty_note']}",
        "",
        "| Seed | Task | Baseline | Reflective | Delta |",
        "|---|---|---|---|---|",
    ]
    for row in comp["rows"]:
        lines.append(
            f"| {row['seed']} | {row['task']} | "
            f"{row['baseline_held_out']:.4f} | "
            f"{row['reflective_held_out']:.4f} | {row['delta']:+.4f} |")
    agent = report["agent_loop"]
    comp_eval = report["component_evals"]
    retr = report["retrieval"]
    lines += [
        "",
        "## Cookbook agent loop (typed tools + ReAct + guardrails)",
        "",
        f"- Run ok: {agent['run_ok']} in {agent['steps']} step(s): "
        f"{agent['answer']}",
        f"- Publish without Doug's approval blocked: "
        f"{agent['publish_without_approval_blocked']}",
        f"- Vengeance goal blocked by god_first rail: "
        f"{agent['vengeance_goal_blocked']}",
        "",
        "## Component evals (frozen golden cases)",
        "",
        f"- Guardrails precision/recall/F1: "
        f"{comp_eval['guardrails']['precision']} / "
        f"{comp_eval['guardrails']['recall']} / "
        f"{comp_eval['guardrails']['f1']} "
        f"(dataset hash {comp_eval['dataset_hash']})",
        f"- Structured-output schema validity on sample set: "
        f"{comp_eval['schema_validity_rate']}",
        "",
        "## Retrieval over MetaForge's own docs (BM25 + citations)",
        "",
        f"- Chunks indexed: {retr['chunks_indexed']}",
        f"- Recall@5 {retr['recall_at_5']}, MRR {retr['mrr']} "
        f"(3 golden queries)",
        f"- Off-topic query abstained honestly: "
        f"{retr['off_topic_abstained']}",
        "",
        "## Trace",
        "",
        f"- Spans {report['trace']['spans']}, errors "
        f"{report['trace']['errors']}, hash chain valid: "
        f"{report['trace']['chain_valid']}",
        "",
        f"_{report['honesty_note']}_",
        "",
    ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--generations", type=int, default=40)
    args = ap.parse_args()
    report = run(seeds=args.seeds, generations=args.generations)
    Path("enhancement_report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    Path("ENHANCEMENT_REPORT.md").write_text(
        render_markdown(report), encoding="utf-8")
    comp = report["reflective_optimization"]
    print(f"baseline {comp['mean_baseline']} -> reflective "
          f"{comp['mean_reflective']} (delta {comp['mean_delta']:+}, "
          f"W/L/T {comp['wins']}/{comp['losses']}/{comp['ties']})")
    print(f"agent ok={report['agent_loop']['run_ok']}  "
          f"guardrail F1={report['component_evals']['guardrails']['f1']}  "
          f"retrieval recall@5={report['retrieval']['recall_at_5']}")
    print("Wrote ENHANCEMENT_REPORT.md and enhancement_report.json")


if __name__ == "__main__":
    main()
