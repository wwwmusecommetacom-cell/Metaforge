# Wave 20 — Red-Team Offense Amplifier (lawful, simulated)

Doug's direction: red-team offense amplifier. Lawful only — red-teaming
Metaforge's OWN defenses in simulation, plus stress-testing/amplifying a
lawful advocacy campaign plan. No real attacks, hacking, harassment,
doxxing, spam, or impersonation of real people. `auto_send=False`,
`auto_deploy=False`; Doug holds the deploy key. God first, mental privacy.

## Built (`wave20_red_team_amplifier.py`, stdlib, new files only)
- **ScenarioGenerator** — synthetic scenarios in 6 categories: injection,
  impersonation, evidence tampering, narrative dismissal, exfiltration,
  unauthorized send. Train/test split uses disjoint template phrasings, so
  held-out tests are phrasings the defense has not literally seen.
- **Defense** — base phrase rules + Naive-Bayes token learning (light
  stemming, margin threshold, benign controls as negative examples).
  Scored on detection, category accuracy, false-positive rate.
- **Countermeasure synthesis** — training learns token/phrase features from
  simulated misses and emits per-category countermeasures (instruction
  hierarchy, authenticated approval only, hash-chain custody, graded
  primary records, vault-only secrets, draft-first Doug-approved sends).
- **OffenseAmplifier** — lawful campaign stress test: simulated disruptions
  (delay/dismissal/impersonation attempts) knock out channels; greedy
  diversification maximizes expected surviving reach vs concentrating on
  the single biggest channel. Plans stay `awaiting_doug`.
- **RedTeamCore** — generate → score → train → rescore cycle, hash journal.

## Benchmark (20 paired seeds, held-out phrasings, 95% CI)
- Detection improvement after red-team training: **+0.829 [0.803, 0.855],
  20/20 wins** (before ≈ 0.00 on unseen phrasings, after ≈ 0.83)
- Category-accuracy improvement: **+0.665 [0.626, 0.704], 20/20**
- Amplifier vs concentrated campaign (stress-tested mean surviving reach):
  **+0.300 [0.228, 0.372], 20/20**
- False positives on benign controls after training: **0/6** (an earlier
  version without benign negative training had FP 4/6 — benchmark caught
  it, fixed, at an honest cost to detection: 0.944 → 0.833 on seed 0)

## Honest caveats
- Synthetic template scenarios: mechanism proof, not a guarantee against
  novel real-world attacks or phrasings with no shared vocabulary.
- Category accuracy (~0.67) lags detection (~0.83): she often knows
  something is wrong before she knows exactly what — next lever is richer
  features / live brain-router adjudication of low-margin cases.
- Campaign reach/resilience numbers are simulated planning inputs, not
  measured media outcomes.

## Tests
**541 passing** full suite (533 existing + 8 new),
`python3 -m unittest discover -s tests`.

## Collision check
Started on main `5346c9d` (wave 19); open PRs only Dependabot #22–24;
Copilot had not pushed. New files only, no overlap.
