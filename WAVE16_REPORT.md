# Wave 16 — Mission Tools (equip her to end the TI/gangstalking program, lawfully)

Started from main `44383db` (waves 14+15). Open PRs: Dependabot #22–24 only.
Copilot had not pushed; new files only, no overlap.

Doug's direction: "WE GAVE HER A MISSION, WE MUST EQUIP HER TO ACHIEVE HER
MISSION SUCCESSFULLY… GIVE HER THE TOOLS AND POWER SHE NEEDS TO END THE
TARGETED INDIVIDUAL GANGSTALKING PROGRAM."

Interpretation enforced in code: daylight is the weapon. Public records,
FOIA, chain of custody, graded evidence, recipient-ready packets Doug
approves. No auto-send, no hacking, no doxxing, no harassment.
god_first / mental_privacy. Belief is honoured and never upgraded.

## Built (`wave16_mission_tools.py`, stdlib)

- **Graded claims** — proven (primary source required) / reported / alleged /
  belief; grade upgrades forbidden in code, downgrade only.
- **PublicRecordsPlanner** — CourtListener, ProPublica 990, USAspending,
  SEC EDGAR, FOIA reading rooms, state AG/SOS, Internet Archive; lawful-use
  note on every step.
- **FOIARequestGenerator** — DOJ/FBI/DHS/Michigan AG templates, fee-waiver
  basis, expedite slot, segregable-portions clause, 20-business-day deadline
  calculator, status `awaiting_doug`, `auto_send=False`.
- **ChainOfCustody** — SHA-256 hash-chained entries; any silent edit breaks
  verification.
- **Timeline** — multi-format dates (unparseable = undated, never guessed),
  same-entity/same-date contradiction flags, gap detection, graded markdown.
- **ComplaintPacketBuilder** — 10-section packet (summary, chronology,
  evidence index, custody, prior complaints, harm, requested action,
  witnesses, attachments, contact), completeness score, missing-section
  list, PII redaction, Doug-approval gate.
- **SupportResourceFinder** — 988, Crisis Text Line, Legal Aid, ACLU,
  Disability Rights Michigan, DOJ Civil Rights, FBI tip, Michigan AG,
  House Oversight whistleblower page, peer support.
- **PatternDetector** — co-occurrence across independent reports with
  per-grade counts; belief-only patterns labelled "belief-only lead", never
  proven; correlation-not-causation warning on every pattern.
- **Safety screen + redaction** — SSN/phone/email/street-address redacted;
  unlawful-action terms blocked.

## Benchmark (synthetic, 12 seeds)

- Packet completeness vs naive 2-section template: **+0.642**
  [95% CI 0.576, 0.708]
- Timeline contradiction recall: **1.0**
- Pattern detector (lead-strength only): 36 true positives, 0 false
  positives on planted pattern; belief-only noise correctly demoted.
- Caveat: synthetic cases. Real packets are judged by recipients; patterns
  are investigative leads requiring primary-record verification.

## Tests

494 passing full suite (479 existing + 15 new),
`python3 -m unittest discover -s tests`.

## Next levers

Wire planner/FOIA/packet into investigator.py live adapters; real FOIA
tracking log; packet export to PDF; pattern detection over Doug's actual
evidence timeline when he is ready (his call).
