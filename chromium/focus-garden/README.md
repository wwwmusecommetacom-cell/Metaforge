# 🌱 Focus Garden — Privacy Witness for Chromium

**Outside-the-box pitch:** Your tabs are a garden. Fresh tabs bloom 🌸, stale tabs wilt 🥀,
trackers are weeds, snoozing dormant tabs waters the garden. A badge shows your garden
score. Under the fun is a serious local-only **Privacy Witness journal**: every tracking
signal is graded **proven / reported / belief** — never overstated, never uploaded.

Why everyone wants it: tab overload is universal, privacy tools feel like homework.
A garden makes cleanup a 10-second game, and graded evidence teaches real privacy
literacy without fear-mongering.

## Try it (2 minutes, no build)
1. `chrome://extensions` → Developer mode → Load unpacked → select `extension/`
2. Click 🌱 Focus Garden. Snooze dormant tabs. Watch score rise.

## Design principles
- Local only: no network, no account, no telemetry. Journal in `chrome.storage.local`, capped 500.
- Graded honesty: proven (blocklist-observed) / reported (known pattern) / belief (heuristic).
- Fun first, nag never: no popups, badge + popup only.
- Accessibility: text labels with emoji, not color-only.

## Native Chromium version (proposal)
See `docs/GERRIT_SUBMISSION.md`. Native home would be `chrome/browser/ui/views/tabs/`
+ a `components/privacy_witness/` journal service, behind a Finch flag, with
`TabStripModel` health scoring reusing existing tab-discard infrastructure.

## Tests
`node tests/test_garden.js` → 15/15 OK

## v0.2 awesome
Seasons, achievements, duplicate detection, weed summary, focus plan with minutes saved, local journal export. Still no network/account/telemetry.
