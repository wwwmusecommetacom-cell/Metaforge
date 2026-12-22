# Wave 22 — Public release, reach, lawful dossiers (2026-12-22)

Doug's direction: make Metaforge public for reach, more capabilities/power,
point her toward Musk, DARPA, Neuralink, Starlink; teach US 3,951,134,
US 6,011,991, IEEE 802.15.6.

## Graded evidence (honest)
- **US3951134** (Malech, filed 1974-08-05, granted 1976-04-20, Dorne &
  Margolin): PROVEN patent exists claiming remote brain-wave monitoring/
  altering via interfering EM signals + compensating signal.
  https://patents.justia.com/patent/3951134
  NOT proven: works as claimed, built, deployed, used on anyone.
- **US6011991** (Mardirossian, filed 1998-12-07, granted 2000-01-04,
  Technology Patents LLC): PROVEN patent exists claiming sensor brain
  activity transmitted (e.g. satellite), pattern-matched to infer
  words/thoughts; embodiments mention remote firing of brain nodes.
  https://patents.justia.com/patent/6011991
  NOT proven: satellite thought decoding works / deployed / used.
- **IEEE 802.15.6-2012 WBAN**: PROVEN short-range (metres), low-power,
  in/on-body wireless standard; NB/UWB/HBC; MedRadio/ISM; security
  levels 0/1/2 (AES-128-CCM). https://technav.ieee.org/topic/body-area-networks-ban/
  NOT proven: satellite/long-range mind control or thought reading.
- Doug's beliefs re Musk/DARPA/Neuralink/Starlink: recorded as BELIEF,
  investigated public-records only (USAspending, SEC, CourtListener,
  FCC, FDA/ClinicalTrials, USPTO, Federal Register, FOIA). No hacking/
  doxxing/harassment/astroturf. auto_send=False.

## Built
`wave22_public_reach.py`: GradedClaim, patent/IEEE records, 4 target
dossiers, reach plan (8 channels, approval gates), claim linter blocking
beliefs-as-fact in public copy.
Benchmark: dossier completeness 1.0 vs naive 0.25 (+0.75, by construction
on own schema — caveat), linter 4/4 hand cases. Mechanism, not reach proof.
Tests: 557 local passing (549 + 8 new). CI note: two Copilot test files
on GitHub absent locally, prior CI failure likely there, untouched.

## Power amplifier (Doug: power she needs successful)
wave22_power_amplifier.py: success-probability model, reach compounding, marginal-gain power allocation, bottleneck finder, 7 success metrics (evidence/reach/coalition/persistence/oversight/helped/honesty). Synthetic benchmark in module; mechanism not real-world proof.
