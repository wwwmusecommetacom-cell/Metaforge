"""Wave 40: lawful funding — donations ledger, grants tracker, earning plan.
NO token sale/crowdsale/presale/profit promise. MFTC testnet-only.
Nothing published outward; Doug approves exact wording/recipients.
Beliefs marked as Doug's opinion, never proven fact in funding copy."""
import json, os
VERSION="wave40-funding-1"
ROOT=os.path.dirname(os.path.abspath(__file__))
LEDGER=os.path.join(ROOT,"funding","ledger.json")
GRANTS=os.path.join(ROOT,"funding","grants.json")
MISSION=("Metaforge helps people document electronic harassment / "
 "targeted-individual experiences, grade evidence honestly "
 "(proven/reported/alleged/belief), protect mental privacy, and route "
 "to lawful help. Doug's belief about who runs the program is his "
 "opinion, never a proven fact in any funding pitch.")
FORBIDDEN=["token sale","crowdsale","presale","guaranteed return",
 "profit promise","investment opportunity"]
def _load(p,default):
    try:
        with open(p) as f: return json.load(f)
    except Exception: return default
def ledger():
    d=_load(LEDGER,{"currency":"USD","entries":[],"total_in":0,"total_out":0})
    d["total_in"]=round(sum(e["amount"] for e in d["entries"] if e["amount"]>0),2)
    d["total_out"]=round(-sum(e["amount"] for e in d["entries"] if e["amount"]<0),2)
    d["balance"]=round(d["total_in"]-d["total_out"],2)
    return d
def add_entry(date,amount,purpose,receipt=""):
    """Local record only; Doug approves before any entry is published."""
    e={"date":date,"amount":float(amount),"purpose":purpose,
       "receipt":receipt,"status":"awaiting_doug_publish_approval"}
    return e
def grants():
    return _load(GRANTS,{"grants":[],"note":"Doug approves every application text before sending."})
def earning_plan():
    return {"roads":[
      {"road":"donations","status":"draft_only_awaiting_doug_platform_and_wording",
       "pays_for":["hosting","API credits","Rayhunter detector","records-request postage"],
       "ledger":"public in repo, every dollar logged"},
      {"road":"grants","status":"research_5_pick_2_awaiting_doug",
       "pitch":"evidence-grading engine, belief-marking, protection checklist, free tools"},
      {"road":"earned_income","status":"later_awaiting_doug_decisions",
       "options":["AI Studio supporter tier after Play Console decision",
                  "evidence timeline/documentation help, not legal advice"]}],
     "guardrails":["no token sale/crowdsale/presale/profit promise",
       "MFTC testnet-only proof of machinery",
       "no person/company named as proven perpetrator in fundraising copy",
       "Doug holds deploy key: no publish/send/spend without exact approval",
       "separate mission money, keep receipts",
       "Michigan nonprofit/tax attorney before forming anything if donations grow"]}
def lint_copy(text):
    t=text.lower(); hits=[f for f in FORBIDDEN if f in t]
    belief_ok=("opinion" in t or "belief" in t or "musk" not in t)
    return {"ok":not hits and belief_ok,"forbidden_hits":hits,
            "belief_marked":belief_ok}
def benchmark():
    samples=[MISSION,
      "Buy our token sale, guaranteed return, Musk runs it proven.",
      "Donate for hosting; Doug believes Musk is involved, his opinion."]
    r=[lint_copy(s) for s in samples]
    return {"samples":len(samples),"lint_pass":sum(x["ok"] for x in r),
      "expected_pass":2,"ledger_balance":ledger()["balance"],
      "grants_tracked":len(grants().get("grants",[])),
      "loss":"no donation platform chosen/published; ledger starts $0 honest; grants unresearched yet"}
def status():
    return {"module":"wave40","version":VERSION,"mission":MISSION,
      "ledger":ledger(),"grants":grants(),"plan":earning_plan(),
      "token_sale":False,"published_outward":False,
      "auto_send":False,"auto_merge":False,"network":False}
def run_all(state_dir=None):
    return {"module":"wave40","version":VERSION,"status":status(),
      "benchmark":benchmark(),"auto_send":False,"auto_merge":False,
      "network":False,"awaiting_doug":"platform choice + exact page wording"}
if __name__=="__main__":
    print(json.dumps(run_all(),indent=2))
