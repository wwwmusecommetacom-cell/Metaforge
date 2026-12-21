#!/usr/bin/env python3
"""
Auto-generated dashboard: renders the latest measured results as a
single self-contained HTML page (inline SVG, no dependencies).

    python3 dashboard.py   # reads report.json (+ benchmark.json if present)
"""
from __future__ import annotations

import json, os


def bar(label, value, baseline=None):
    width = int(value * 420)
    base = (f'<rect x="{int(baseline * 420)}" y="0" width="3" height="22" '
            f'fill="#e11d48"/>' if baseline is not None else "")
    return (f'<div class="row"><span class="label">{label}</span>'
            f'<svg width="430" height="22">'
            f'<rect width="420" height="22" fill="#e5e7eb"/>'
            f'<rect width="{width}" height="22" fill="#2563eb"/>{base}</svg>'
            f'<span class="value">{value:.3f}</span></div>')


def build_dashboard(report: dict, benchmark: dict = None) -> str:
    rows = "\n".join(
        bar(r["task"], r["held_out_test_fitness"],
            r.get("naive_baseline_test_fitness"))
        for r in report["results"])
    bench = ""
    if benchmark:
        bench = (f"<h2>Transfer experiment</h2><p>Mean with transfer "
                 f"<b>{benchmark['mean_with_transfer']:.4f}</b> vs without "
                 f"<b>{benchmark['mean_without_transfer']:.4f}</b>; median "
                 f"difference <b>{benchmark.get('median_difference', 0):+.4f}</b>; "
                 f"{benchmark.get('wins', '?')}W / {benchmark.get('losses', '?')}L / "
                 f"{benchmark.get('ties', '?')}T.</p>")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>MetaForge dashboard</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 2rem; color: #111827; }}
.row {{ display: flex; align-items: center; gap: .75rem; margin: .35rem 0; }}
.label {{ width: 13rem; text-align: right; font-size: .9rem; }}
.value {{ font-variant-numeric: tabular-nums; font-weight: 600; }}
.note {{ color: #6b7280; font-size: .85rem; }}
</style></head><body>
<h1>MetaForge — measured results</h1>
<p>Held-out fitness per domain (blue), naive baseline where applicable (red tick).</p>
{rows}
{bench}
<p class="note">Prototype research code. Results measured on held-out
instances; scheduling/knapsack/planning fitness is a fraction of the
provable optimum. No claim of general superintelligence; human review
required before acting on any output.</p>
</body></html>"""


def main():
    with open("report.json") as f:
        report = json.load(f)
    benchmark = None
    if os.path.exists("benchmark.json"):
        with open("benchmark.json") as f:
            benchmark = json.load(f)
    with open("dashboard.html", "w") as f:
        f.write(build_dashboard(report, benchmark))
    print("wrote dashboard.html")


if __name__ == "__main__":
    main()
