# Deploy MetaForge everywhere free — runbook (2026-12-21)

Doug authorized deploy-to-all-servers, free tiers only, MetaForge stays
private until his Christmas call. Status pages serve measured status
only — no evidence/investigator findings are published anywhere.

## Prepared in this branch (wally/deploy-all, stacked on wave 2)
- `render.yaml` at repo root — Render Blueprint, free plan, health /health.
- Daemon verified locally: `daemon.py --once` evolves + checkpoints
  (quadratic_law, best held-out 0.8905 in 3-generation smoke test).
- Daemon binds $PORT (Render/Railway/HF compatible), state via
  $METAFORGE_STATE_DIR.

## 1. GitHub Actions heartbeat — BLOCKED on one click
The Muse GitHub App lacks `workflows` permission (403 creating
`.github/workflows/evolve.yml`). Doug, either:
(a) GitHub repo → Add file → `.github/workflows/evolve.yml`, paste
    `deploy/github-actions-evolve.yml` contents, commit to this branch; or
(b) grant the Muse GitHub App Workflows permission in repo settings.
Then: Actions tab → metaforge-evolve → Run workflow (manual, this branch).
Scheduled 6-hour runs only fire from `main`, so merge PR #2 → #3 → this
PR when ready. Private-repo minutes: included allowance applies.

## 2. Render (free, no card) — needs Doug's signup click
dashboard.render.com/register → Sign up with GitHub
(wwwmusecommetacom-cell) → authorize Render → New → Blueprint →
select private Metaforge repo, branch wally/deploy-all → Apply.
Free web service 512MB/0.1CPU, sleeps after 15 idle min, ~1min wake,
ephemeral disk (checkpoints reset on spin-down; evolution restarts).
URL will be https://metaforge.onrender.com (or similar). No card.

## 3. Railway (free $5/mo usage, no card) — needs Doug's signup click
railway.app → Login with GitHub → New Project → Deploy from GitHub repo
→ Metaforge, branch wally/deploy-all → start command `python3 daemon.py`.
Sleeps after 5-10 idle min; stops when $5 credit exhausted.

## 4. PythonAnywhere Beginner (free, no card) — optional
One always-loaded web app, 512MiB disk, expires monthly unless renewed,
outbound only to allowlisted sites. Needs WSGI wrapper around daemon;
only worth it if Render/Railway fail. Signup needs Doug.

## Not viable free/no-card (verified Dec 2026)
- Koyeb: new accounts must subscribe Pro $29/mo + card hold. Skip.
- Fly.io: card for $5/mo tier; $1/7-day without. Skip.
- Google Cloud Run / e2-micro: card required, overage billed. Skip.
- Oracle Always Free: tenancy "wally" exists; sign-in/reset blocked
  (reset emails never arrived). Permanent home once unblocked —
  deploy/setup-oracle.sh ready.

## In flight separately
- Hugging Face private Space (CHATGPT369 connected).
- Investigator module (public-records evidence, Doug-approved sends).
