# Chromium Gerrit submission packet — Focus Garden / Privacy Witness

## Honest route (no fake PR)
Chromium does **not** take GitHub PRs for src. Real route:
1. Doug creates/signs in Gerrit account: https://chromium-review.googlesource.com
2. Sign Google CLA (individual): https://cla.developers.google.com — required, only Doug can sign.
3. File feature bug: https://crbug.com/new (Type=Feature, Component=UI>Browser>Tabs)
   with this README pitch + extension demo. Get owner feedback BEFORE native code.
4. Checkout is tens of GB (`fetch chromium`, depot_tools) — do NOT `git clone` src
   (Chromium docs say so). Needs a big-disk machine, not this VM / phone.
5. Native CL: flag-gated garden score in tab strip + `components/privacy_witness/`
   local journal, unit tests, `git cl upload` → Gerrit review, OWNERS approve.

## What we already have ready to attach
- Working MV3 extension prototype (`extension/`), tests 9/9
- This pitch, graded-evidence design, local-only privacy stance

## Suggested crbug title
Feature: Focus Garden — playful tab-health score + local graded Privacy Witness journal

## Suggested first comment
Tabs are plants, trackers are weeds, stale tabs wilt; snoozing waters the garden.
Local-only journal grades tracking signals proven/reported/belief, never uploaded.
Working extension prototype attached; seeking owner guidance on native placement
(tab strip badge vs side panel) before writing C++.

## Doug decisions needed
- Sign CLA + Gerrit account (his identity, cannot be done for him)
- Approve exact crbug text before filing in his name
- Big-disk machine for native build, or keep shipping as extension (Chrome Web Store
  needs $5 developer account — spending, his call)
