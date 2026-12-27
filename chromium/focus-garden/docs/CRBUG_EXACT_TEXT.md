# Exact crbug text — Doug approval required before filing

Title: Feature: Focus Garden — playful tab-health score + local graded Privacy Witness journal

Type: Feature
Component: UI>Browser>Tabs

Body:
Tabs are plants, trackers are weeds, stale tabs wilt, and snoozing dormant tabs waters the garden.

I built a working Manifest V3 extension prototype, Focus Garden — Privacy Witness. It shows a garden score in the badge/popup, identifies dormant and duplicate tabs, offers a one-click snooze plan, and keeps a local-only Privacy Witness journal. Tracking signals are graded honestly as proven (observed blocklist domain), reported (known tracker pattern), or belief (campaign-identifier heuristic), never overstated and never uploaded. No network, account, or telemetry in the prototype. Seasons, achievements, weed summary, and journal export make cleanup fun in about ten seconds.

Why native Chromium: tab overload is universal and privacy tools often feel like homework. A playful tab-health surface reusing existing tab-discard infrastructure, plus a components/privacy_witness/ local journal service behind a Finch flag, could teach privacy literacy without fear-mongering.

Seeking owner guidance on native placement (tab strip badge vs side panel) and privacy review expectations before writing C++. Prototype and tests (15/15) available to attach.

— Douglas Shane Davis, Kalamazoo, Michigan. God first.
