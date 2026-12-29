# Wave 36 — AUPR WITH TEETH

Doug, Dec 25 2026: "BUILD IT TO BE THE MOST INTELLIGENT, BADASS,
COMPLEX DETAILED WAVE YET."

## What changed
Wave35 AUPR decomposed questions into facets with generic findings
and ~0.5 confidence. Wave36 (`wave36_aupr_teeth.py`, stdlib, offline)
grounds her in Metaforge's own mission knowledge and plans campaigns:

- **Grounded knowledge**: 15 graded facts already in this repo
  (TJ EIN 88-4013099/990s, Calvert=Lighthouse, Toledo, Garland
  dismissal, volunteer funnel, patents US3951134/US6011991,
  mental-privacy laws France/Chile/Spain/Colorado/California,
  Neuralink/Starlink status, FOIA 20-business-day clock), plus
  Doug-provided context labeled `doug_context` (FBI tip, FCC
  9530603, IC3 3cbcd9bc7b4b470ca7028f268dd95b30) and Doug's account
  labeled `reported`. Musk attribution stays Doug's belief/opinion.
- **Campaign planner**: 9-step lawful DAG (preserve -> timeline ->
  FOIA -> OIG/oversight -> phone evidence -> media -> coalition ->
  court -> legislative), owners, dependencies, deadlines, evidence
  yield, risks/counter-moves, every step `awaiting_doug`.
- **Reasoning**: 4 competing hypotheses, Bayesian-ish updates with
  likelihood ratios scaled by evidence grade; priors shown.
- **Devil's advocate**: attacks own plan (Garland precedent,
  patent/capability gap, defamation risk, mundane phone causes,
  prior sensitivity).
- **Calibration**: confidence moves with fact quality/coverage/plan
  completeness instead of fixed ~0.5.
- **Chat**: `run aupr:` now returns facts + hypotheses + plan +
  next 3 actions; `run wave36` trigger added. Wave35 module intact.

Gates: auto_send/auto_merge/auto_deploy=False, network=False.
Lawful only. No hacking/doxxing/harassment. God first.

## Benchmark (honest, synthetic, 6 matched problems)
Averages wave35 vs wave36: facets 2.17; wave36 grounded facts 4.17
(proven 2.83), plan steps 7.0 all gated, confidence 0.598 vs 0.588.
Doug's gangstalking question: 6 facts (3 proven), 9-step plan,
critical path 6, confidence 0.7225 vs wave35 0.5167.
**Losses:** world-hunger problem — wave36 confidence 0.282 vs
wave35 0.85 (thin grounded knowledge outside mission domain,
generic 3-step plan); IMSI question gets generic plan. Hypothesis
priors/LRs are Metaforge-chosen, not measured frequencies.
Synthetic recall/plan metrics, not real-world success.

## Tests
New `test_wave36.py` 12/12. Full suite `unittest discover -s tests`:
559 OK. Root wave tests: 50 OK. Remote CI check-runs unverified
(connector cannot read them); local full suite is the evidence.
