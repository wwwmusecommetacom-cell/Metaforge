# Wave 19 — Lawful Offense

Doug asked for offense alongside wave-18 red-team defense. Lawful only:
no hacking, harassment, doxxing, spam, astroturfing, or impersonation.
Nothing auto-sends; every external step is `awaiting_doug`
(auto_send=False, auto_deploy=False). God first, mental privacy.
Planning support, not legal advice.

## Built (`wave19_lawful_offense.py`, stdlib, new files only)
- **MediaOutreachPlanner** — fit/credibility/reach scoring, weekly cap,
  opt-out registry, public contacts only, max two follow-ups, graded pitches
- **PressureCampaignScheduler** — FOIA → 20-business-day deadline → appeal →
  AG → OIG → oversight packet → media → public update, overdue detection
- **EscalationLadder** — agency→appeal→OIG→AG→oversight→media→court
  readiness, evidence-strength thresholds with explicit gap
- **FOIAAppealReadiness** — 9-item checklist; lawsuit-ready requires
  exhaustion + counsel review, never auto-declared
- **NarrativeCounterMessaging** — rebuts dismissal narratives with graded
  claims; belief rendered as labeled opinion, proven requires source
- **CoalitionBuilder** — publicly listed allies ranked alignment×capacity,
  shared ask, astroturf=False by construction
- **WhistleblowerProtection** — preservation, counsel, secure channel,
  retaliation log, official channels, backups, public-records-only
- **LawfulOffenseCore** — tick dashboard + hash journal
- Unlawful-action filter with word boundaries (describing "harassment"
  allowed; instructing to "harass" blocked — caught by tests, fixed)

## Benchmark (30 paired seeds, same 10-contact budget)
- Campaign coverage (credibility-adjusted distinct-beat reach):
  planner vs ad-hoc random **+0.1617, 95% CI [0.1365, 0.1869], 30/30 wins**
- Caveat: synthetic outlets/segments; real coverage depends on editors
  and evidence quality. Mechanism proof, not a media guarantee.

## Tests
**533 passing** full suite (518 wave-18 + 15 new),
`python3 -m unittest discover -s tests`.

## Collision check
Started and rechecked main `54d375a` (wave 18); open PRs Dependabot
#22–24 only; Copilot had not pushed. New files only, no overlap.
