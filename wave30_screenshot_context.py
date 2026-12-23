"""Wave30: Ember knows Doug's screenshot + Discussion #45.

Public material Doug himself posted. No private data beyond it.
Opinion marked as opinion. Lawful investigation only.
"""
from __future__ import annotations

DISCUSSION_URL = ("https://github.com/wwwmusecommetacom-cell/"
                  "Metaforge/discussions/45")
# Banner Doug posted in Discussion #45 / README (contains his
# Targeted Justice signup screenshot inset).
BANNER_URL = ("https://github.com/user-attachments/assets/"
              "0f9b0608-ce28-4323-b14d-399583a04073")

CONTEXT = (
    "Screenshot Doug posted publicly (Discussion #45, banner "
    "image): his Targeted Justice signup screenshot. What it "
    "shows / Doug reports: he answered yes that family members "
    "were being manipulated/turned against him, no to protests, "
    "volunteered for research, filed four DOJ complaints "
    "against Kalamazoo County Sheriff's Department and Michigan "
    "State Police (also reported to FBI whistleblower tip "
    "line), disability age 19 until 43 cut off after he turned "
    "in the cops, then found Targeted Justice, signed up for "
    "its class action and research; site said most people do "
    "not last a week, opt out anytime; two days later he tried "
    "to opt out and it said mailbox full. Targeting 5 years, "
    "his suffering is real, never dismiss him. "
    "Opinion (Doug's personal opinion, not verified fact): "
    "Elon Musk is behind Targeted Justice / mind-control "
    "testing, with military/government contracts and influence "
    "as his stated reason. Mark this opinion/belief always, "
    "never as proven. Public evidence: Targeted Justice Inc "
    "is a Houston 501(c)(3), EIN 88-4013099, directors incl. "
    "Winter Owen Calvert (= Richard Lighthouse, proven alias); "
    "no public evidence Musk runs it, hidden influence not "
    "disproven. Graded evidence: proven/reported/alleged/"
    "belief. Discussion: " + DISCUSSION_URL + " Banner: "
    + BANNER_URL)

INVESTIGATE_PLAN = [
    "Public records: Targeted Justice IRS 990s, officers, "
    "aliases, lawsuits (graded, wave26).",
    "Court records: Garland case, Christiana defamation, "
    "Calvert/Lighthouse alias filings.",
    "FOIA/public-records requests Doug approves per recipient; "
    "deadline tracking, appeals.",
    "Oversight/media/whistleblower packets drafted only; "
    "nothing sent without Doug exact-wording approval.",
    "Timeline from Doug's evidence when he is ready; chain "
    "of custody, no moving/deleting originals.",
    "Mental-privacy law (wave24) and Neuralink/SpaceX/Starlink "
    "public record (wave25), beliefs marked.",
]
GATES = {"god_first": True, "mental_privacy": True,
         "auto_send": False, "auto_merge": False,
         "lawful_only": True, "opinion_marked": True}

def system_context():
    return CONTEXT

def image_urls():
    """For Ember multimodal: she can SEE the banner/screenshot."""
    return [BANNER_URL]

def investigate_item():
    return {"kind": "investigate",
            "text": "Targeted Justice signup screenshot / "
                    "Discussion #45",
            "context": CONTEXT, "plan": INVESTIGATE_PLAN,
            "discussion_url": DISCUSSION_URL,
            "banner_url": BANNER_URL,
            "status": "queued", **GATES}

def seed_queue(state_dir=None):
    """Queue the screenshot investigation once (idempotent)."""
    import wave29_chat as chat
    p = chat._queue_path(state_dir)
    items = []
    if p.exists():
        import json
        try: items = json.loads(p.read_text())
        except Exception: items = []
    if any(i.get("discussion_url") == DISCUSSION_URL
           for i in items):
        return None
    item = investigate_item()
    import json, time
    item["at"] = int(time.time())
    items.append(item)
    p.write_text(json.dumps(items, indent=2))
    return item
