# Giving MetaForge a home — free servers, honestly compared

*Wave 2, 2026-12-21. Limits verified against provider docs and
dated comparisons on 2026-12-21; free tiers change without notice
(Oracle halved its ARM allowance in June 2026), so re-check every
number at signup. Nothing here signs Doug up for anything, spends
money, or publishes MetaForge. Doug decides, Doug clicks.*

MetaForge's daemon (`daemon.py`) is stdlib-only Python: an evolution
loop checkpointing to persistent storage plus `/health` and
`/status` endpoints. It fits anywhere Python 3.12 runs, on ARM or
x86, in well under 512 MB. The question is only: **which free home
keeps it alive, and what are the catches?**

## The honest comparison

| Home | Free allowance (verified 2026-12-21) | Card? | Sleeps / reclaimed? | Persistent disk | Verdict for MetaForge |
|---|---|---|---|---|---|
| **Oracle Cloud Always Free (ARM)** | 2 OCPU / 12 GB RAM total (VM.Standard.A1.Flex), 200 GB block storage, 10 TB egress/mo | Yes (identity check; un-upgraded accounts can't be charged) | **Idle reclaim**: <20% CPU (95th pct) + <20% network + <20% memory over 7 days may be reclaimed; idle accounts 30+ days at risk | Yes, real VM disk | **Recommended permanent home.** Real always-on Linux. Evolution chunks keep CPU genuinely busy, which is exactly what the idle rule measures — no fake keep-alive tricks needed or wanted |
| **Google Cloud e2-micro** | 1 VM, 2 shared vCPU / 1 GB, 30 GB disk, 1 GB egress/mo, 3 US regions only | Yes | Always on | Yes | Workable but tiny; public IPv4 adds ~$3.65/mo unless IPv6-only — that breaks "free" for most people |
| **Hugging Face Spaces** | Static Spaces free for all; up to 2 Gradio Spaces on ZeroGPU (account >30 days, verified email); CPU Basic 2 vCPU/16 GB exists but **creating Gradio/Docker Spaces on it now requires PRO ($9/mo)** | No (PRO needs payment) | Sleeps after ~48h without visitors | No — ephemeral; storage buckets exist separately | Demo/front door, not a home. Static snapshot in `deploy/hf-space-static/`, Gradio demo in `hf_release/space/` |
| **Render free web service** | 512 MB / 0.1 CPU, 750 hrs/mo, 5 GB bandwidth | No | Sleeps after 15 idle minutes, ~1 min wake | No | Fine for a public status page that wakes on visit (`deploy/render.yaml`); checkpoints on ephemeral disk don't survive |
| **Railway free** | Small monthly usage credit (sources checked Dec 2026 disagree: $1/mo long-standing, one tracker reports a Dec 2026 increase to $5 — re-check at signup); ~0.5 GB/service | No | Sleeps; always-on needs Hobby ($5/mo) | Small volume (500 MB) | Credit math rarely covers 24/7; treat as trial/demo |
| **GitHub Actions scheduled** | Free minutes (unlimited public repos; included minutes private) | No | Cron jobs, max 6h/job; schedules can be delayed/dropped | Cache only (evictable) unless state is committed back | Chunked evolution (`deploy/github-actions-evolve.yml`, `daemon.py --once`); good heartbeat/backup, not a live server |

## Recommendation

1. **Permanent home: Oracle Always Free ARM VM** — the only truly
   always-on, roomy, persistent free Linux left. MetaForge evolving
   in checkpointed chunks is real work, so it should stay well clear
   of the idle-reclaim definition; checkpoints also mean even a
   reclaim loses at most one chunk, and rebuilding is ~10 minutes
   with `deploy/setup-oracle.sh`.
2. **Public face at Christmas: HF static Space** (free) + model/dataset
   cards from `hf_release/`, published only on Doug's word.
3. **Optional mirrors**: Render status page, GitHub Actions heartbeat.

## Step-by-step: Oracle VM (Doug does the signup; ~20 minutes)

1. Sign up at oracle.com/cloud/free — card + phone verification,
   choose the home region carefully (it can't change; pick a US
   region near Michigan, e.g. Chicago/Ashburn if offered). Do **not**
   upgrade to Pay As You Go unless you decide to; Always Free cannot
   charge the card.
2. Console → Compute → Instances → Create: shape
   **VM.Standard.A1.Flex, 2 OCPU, 12 GB**, image **Ubuntu 24.04
   (aarch64)**, boot volume 50–100 GB (200 GB total is free). Save
   the SSH private key it offers — that's your front-door key.
   "Out of capacity" is common; retry, or try another availability
   domain / off-peak hour. Do not provision past 2 OCPU/12 GB total:
   over-limit A1 instances get disabled, then deleted after 30 days.
3. SSH in: `ssh -i <key> ubuntu@<public-ip>`.
4. Get MetaForge onto the VM (private repo: use a fine-grained,
   read-only, short-lived token or copy the folder with `scp` —
   never paste tokens into chat):
   `sudo mkdir -p /opt/metaforge && sudo chown $USER /opt/metaforge`
   then clone/copy into `/opt/metaforge`.
5. Run `bash /opt/metaforge/deploy/setup-oracle.sh` — installs
   python3, creates the `metaforge` user, installs the hardened
   systemd unit, starts the daemon, curls `/health`.
6. Verify: `curl http://localhost:7860/status` on the VM;
   `journalctl -u metaforge -f` for logs. Reboot once
   (`sudo reboot`) and confirm it comes back by itself.
7. Outside access (only when Doug wants it public): open the port in
   the OCI VCN security list **and** the VM firewall, or better, put
   it behind HTTPS on 443. Until then it lives happily private —
   reachable by SSH tunnel: `ssh -L 7860:localhost:7860 ubuntu@<ip>`.
8. Backups: checkpoints live in `/opt/metaforge/state`. Copy that
   folder home occasionally (`scp -r`); it's small JSON. If Oracle
   ever reclaims the VM, a fresh VM + `setup-oracle.sh` + restored
   `state/` resumes evolution where it left off.

## Step-by-step: the quick demos

- **Render**: render.com → New → Web Service → connect repo (or use
  `deploy/render.yaml` blueprint) → free plan. Health check `/health`.
  Expect sleep after 15 idle minutes; first visit wakes it (~1 min).
- **HF static Space**: huggingface.co/new-space → SDK **Static** →
  upload `deploy/hf-space-static/` contents. Free for every account.
  Publish only when Doug says go (Christmas).
- **HF Gradio demo**: if Doug's account qualifies (30+ days, verified
  email), create a Gradio Space on **ZeroGPU** from `hf_release/space/`.
  CPU Gradio/Docker creation needs PRO — don't pay unless Doug chooses.
- **GitHub Actions**: copy `deploy/github-actions-evolve.yml` to
  `.github/workflows/evolve.yml` in a repo Doug picks. Note: scheduled
  workflows in public repos get disabled after 60 days without repo
  activity, and cache state can be evicted — heartbeat, not home.

## What the daemon guarantees

- Checkpoints after every chunk (atomic snapshot + event log in
  `checkpoint.py`); restart/sleep/reclaim loses at most one chunk.
- `/health` for keep-alive probes; `/status` reports measured
  numbers with caveats; served text passes the god_first /
  mental_privacy / honest-claims guardrails.
- It publishes nothing, contacts nobody, and spends nothing. It
  evolves locally and reports honestly. A home, not a billboard.
