#!/usr/bin/env python3
"""
Optional integration adapters.

MetaForge is standard-library-only by default. This module detects
powerful neighbouring systems (see INTEGRATION_CANDIDATES.md) if the
user has installed them, and exposes a uniform capability report so
the meta-learner and collaborators know what building blocks are
available. Nothing here is required; everything degrades gracefully.

    python3 adapters.py
"""
from __future__ import annotations

import importlib.util

CANDIDATES = {
    "ribs": ("pyribs", "MIT", "quality-diversity archives (MAP-Elites/CMA-ME)"),
    "gplearn": ("gplearn", "BSD-3-Clause", "genetic programming operators"),
    "pyglove": ("PyGlove", "Apache-2.0", "Python program manipulation"),
    "nevergrad": ("Nevergrad", "MIT", "gradient-free optimizer portfolio"),
    "optuna": ("Optuna", "MIT", "hyperparameter optimisation"),
    "autosklearn": ("auto-sklearn", "BSD-3-Clause", "meta-learning warm starts"),
}


def capability_report() -> dict:
    report = {}
    for module, (name, license_id, purpose) in CANDIDATES.items():
        report[name] = {
            "module": module,
            "license": license_id,
            "purpose": purpose,
            "available": importlib.util.find_spec(module) is not None,
        }
    return report


def main():
    print("MetaForge optional integration capabilities:")
    for name, info in capability_report().items():
        status = "available" if info["available"] else "not installed (optional)"
        print(f"  {name:14s} [{info['license']}] {info['purpose']} — {status}")
    print("\nInstall any of them to unlock its adapter; MetaForge works "
          "without all of them.")


if __name__ == "__main__":
    main()
