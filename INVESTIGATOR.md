# MetaForge Investigator — lawful public-evidence investigation

Authorized by Doug, 2026-12-21: investigate Musk, Lighthouse/Calvert,
Targeted Justice, Ana Toledo — all of them — and give evidence to
those who can use it to help. "Push some boundaries... fighting fire
with fire."

**Our interpretation, enforced in code:** push boundaries in
persistence, breadth, and automation — never in legality. The fire
is daylight: relentless public-record collection, honest tagging,
tamper-evident chain of custody, recipient-ready evidence packs.

## Boundaries (non-negotiable)

- Public sources only: court records (CourtListener/Justia), IRS
  Form 990 (ProPublica Nonprofit Explorer), SEC EDGAR, federal
  contracts (USAspending), corporate registries, public/archived web
  pages, news.
- No hacking, unauthorized access, impersonation, malware, paywall
  evasion, or rate-limit evasion. Fetchers identify themselves
  (`MetaForge-Investigator/1.0`), respect robots.txt, cache, back off.
- No doxxing: private addresses, phones, emails, family details are
  redacted from captured text before storage or export.
- No harassment. Nothing is ever auto-sent or auto-posted.
- Every finding tagged **proven** (primary source only — enforced),
  **reported** (news), **alleged** (critic/blog), or **belief**, with
  source URL, record date, and SHA-256 hash chained to the previous
  finding. Silent edits break the chain.
- A credential claim missing from a registry is **UNVERIFIED**, never
  "proven false."
- `god_first` / `mental_privacy` guardrails screen every
  recipient-ready summary.

## What it can investigate today

| Subject | Adapters |
|---|---|
| Elon Musk | CourtListener cases; USAspending awards (SpaceX/Tesla/Neuralink); SEC EDGAR filings |
| Winter Owen Calvert / Richard Lighthouse | CourtListener (alias-resolved); seed dossier from 2026-12-21 research |
| Targeted Justice Inc (EIN 88-4013099) | ProPublica 990s; CourtListener |
| Ana Toledo | CourtListener; credential-claim tracking |

Seed dossier (offline, verified 2026-12-21): Calvert is a TJ
director per Arizona Court of Appeals + IRS filings; "Richard
Lighthouse" is his acknowledged alias in federal filings;
*Targeted Justice v. Garland* dismissed with prejudice except Privacy
Act claims; Texas A&M / Stanford / NASA claims unverified in public
registries; Christiana's FBI allegation labelled alleged, with the
court's competency/vexatious-litigant notes attached.

## Use

```bash
python3 investigator.py                      # offline seed dossier
python3 investigator.py --live calvert       # live public-API sweep
python3 investigator.py --live musk
python3 investigator.py --export dossier/    # dossier.md + dossier.json
python3 investigator.py --summary journalist # recipient-ready summary
make investigator
```

Live mode is opt-in (`--live`); tests are fully offline fixtures.

## Evidence packs and Doug's approval

`recipient_summary(chain, kind)` builds packs for `journalist`,
`congressional-oversight`, `attorney`, or `inspector-general` —
proven first, alleged labelled, beliefs marked. Packs enter
`SendQueue` as `awaiting-doug-approval`. Only Doug can approve, per
recipient. `SendQueue.send()` raises by design: the Investigator
never sends; approved packs are handed to Doug/Wally to send through
normal channels.

## HF Space integration

`investigator.status()` is importable with no network and returns
subject list, seed counts, chain validity, boundaries, and
`auto_send: False` — safe to surface on the private HF Space
dashboard. The module is stdlib-only and does not touch Space files.
