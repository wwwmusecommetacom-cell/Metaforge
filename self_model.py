#!/usr/bin/env python3
"""Build an evidence-bounded self-model from measured MetaForge results."""
from __future__ import annotations

import math


def build_capability_card(results: list[dict]) -> dict:
    """Summarize observed task performance without inferring general ability."""
    if not isinstance(results, list) or not results:
        raise ValueError("Capability card requires at least one task result")

    observations = []
    for result in results:
        if not isinstance(result, dict):
            raise ValueError("Each task result must be a dictionary")
        task = result.get("task")
        fitness = result.get("held_out_test_fitness")
        if not isinstance(task, str) or not task:
            raise ValueError("Each task result must have a non-empty task name")
        if (not isinstance(fitness, (int, float))
                or not math.isfinite(fitness)):
            raise ValueError(f"Invalid held-out fitness for task {task}")

        observation = {
            "task": task,
            "held_out_test_fitness": round(float(fitness), 4),
        }
        baseline = result.get("naive_baseline_test_fitness")
        if baseline is not None:
            if not isinstance(baseline, (int, float)) or not math.isfinite(baseline):
                raise ValueError(f"Invalid baseline fitness for task {task}")
            observation["baseline_test_fitness"] = round(float(baseline), 4)
            observation["delta_vs_baseline"] = round(float(fitness - baseline), 4)
        observations.append(observation)

    compared = [item for item in observations if "delta_vs_baseline" in item]
    return {
        "schema": "metaforge-capability-card",
        "version": 1,
        "measured_tasks": len(observations),
        "baseline_comparisons": len(compared),
        "tasks_above_baseline": sum(
            item["delta_vs_baseline"] > 0 for item in compared),
        "observations": observations,
        "scope_note": (
            "This card summarizes held-out results for these tasks only. "
            "It does not establish general intelligence, consciousness, "
            "sentience, or subjective self-awareness."
        ),
    }
