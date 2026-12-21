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
    "pyribs": ("ribs", "MIT", "quality-diversity archives (MAP-Elites/CMA-ME)"),
    "gplearn": ("gplearn", "BSD-3-Clause", "genetic programming operators"),
    "PyGlove": ("pyglove", "Apache-2.0", "Python program manipulation"),
    "Nevergrad": ("nevergrad", "MIT", "gradient-free optimizer portfolio"),
    "Optuna": ("optuna", "MIT", "hyperparameter optimisation"),
    "auto-sklearn": ("autosklearn", "BSD-3-Clause", "meta-learning warm starts"),
}


def capability_report() -> dict:
    report = {}
    for name, (module, license_id, purpose) in CANDIDATES.items():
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
    print("\nThis report detects optional packages; it does not invoke them. "
          "MetaForge works without all of them.")


if __name__ == "__main__":
    main()
