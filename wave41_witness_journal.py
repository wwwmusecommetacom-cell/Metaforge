"""Wave 41: witness journal — timestamped, graded, hash-chained record.

For targeted people who are not believed: what happened, when, evidence,
grade proven/reported/alleged/belief. Beliefs marked as belief/opinion.
Hash chain makes tampering evident. Export packet (markdown) for
reporters/courts/oversight. Privacy redaction on export. No outward
publish, auto_send=False. God first. Mental privacy."""
import hashlib, json, os, re, time
VERSION="wave41-witness-journal-1"
ROOT=os.path.dirname(os.path.abspath(__file__))
JOURNAL=os.path.join(ROOT,"journal","witness_journal.jsonl")
GRADES=("proven","reported","alleged","belief")
GENESIS="0"*64
# Belief lint: strong causal claims must be graded belief/alleged or carry marking
STRONG=re.compile(r"\b(musk|elon|neuralink|mind control|v2k|imsi catcher|gangstalk|directed.energy|microwave weapon)\b",re.I)
MARKING=re.compile(r"\b(belief|believes|opinion|alleged|reported|suspect|i believe)\b",re.I)
PII=[(re.compile(r"\b\d{3}[-.]\d{3}[-.]\d{4}\b"),"[phone redacted]"),
     (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"),"[email redacted]"),
     (re.compile(r"\b\d{1,5}\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:Ave|Avenue|St|Street|Rd|Road|Dr|Drive|Blvd)\b"),"[address redacted]")]
def _hash(prev,entry):
    body=json.dumps({k:entry[k] for k in sorted(entry) if k not in("hash","prev")},sort_keys=True)
    return hashlib.sha256((prev+body).encode()).hexdigest()
def lint(text,grade):
    issues=[]
    if grade not in GRADES: issues.append("grade must be proven/reported/alleged/belief")
    if STRONG.search(text or "") and grade in("proven",) and not MARKING.search(text or ""):
        issues.append("strong causal claim graded proven without belief/opinion marking — demote or mark")
    return issues
def seed_entries():
    return [
     {"ts":"2026-12-24T16:53:50-05:00","title":"FCC complaint received","grade":"proven",
      "what":"FCC consumer complaint submission received, Ticket No. 9530603 (Gmail notification from consumercomplaints@fcc.gov).",
      "evidence":["FCC Ticket No. 9530603"]},
     {"ts":"2026-12-24T16:58:37-05:00","title":"FBI IC3 complaint submitted","grade":"proven",
      "what":"FBI IC3 complaint submitted, Submission ID 3cbcd9bc7b4b470ca7028f268dd95b30.",
      "evidence":["IC3 Submission ID 3cbcd9bc7b4b470ca7028f268dd95b30"]},
     {"ts":"2026-12-25T14:45:00-05:00","title":"Copilot Pro verification gap","grade":"reported",
      "what":"Doug reports attempting GitHub Copilot Pro subscription ~2:45 p.m. EST; phone verification failed and no verification email arrived (mailbox checked 2:53 p.m., last GitHub email 1:12 p.m.). Doug believes his connection is manipulated/blocked/throttled — belief/opinion, cause unproven.",
      "evidence":["mailbox check 2026-12-25 14:53 EST"]},
     {"ts":"2026-12-26T01:21:00-05:00","title":"GitHub Support ticket created","grade":"proven",
      "what":"GitHub Support Ticket #5210209 created (Copilot Pro signup/activation), status Open, exact approved text.",
      "evidence":["GitHub Ticket #5210209","https://help.github.com/support/tickets"]},
    ]
def load(path=None):
    path=path or JOURNAL; out=[]
    if os.path.exists(path):
        for line in open(path):
            line=line.strip()
            if line: out.append(json.loads(line))
    return out
def verify_chain(entries):
    prev=GENESIS
    for i,e in enumerate(entries):
        if e.get("prev")!=prev: return {"valid":False,"broken_at":i,"reason":"prev mismatch"}
        if e.get("hash")!=_hash(prev,e): return {"valid":False,"broken_at":i,"reason":"hash mismatch"}
        prev=e["hash"]
    return {"valid":True,"entries":len(entries),"head":prev}
def ensure_seeded(path=None):
    path=path or JOURNAL
    if load(path): return load(path)
    os.makedirs(os.path.dirname(path),exist_ok=True)
    entries=[]; prev=GENESIS
    for s in seed_entries():
        e=dict(s); e["prev"]=prev; e["hash"]=_hash(prev,e); entries.append(e); prev=e["hash"]
    with open(path,"w") as f:
        for e in entries: f.write(json.dumps(e)+"\n")
    return entries
def add(title,what,grade="reported",evidence=None,ts=None,path=None):
    issues=lint(what,grade)
    if issues: return {"ok":False,"issues":issues,"auto_send":False}
    entries=ensure_seeded(path); prev=entries[-1]["hash"] if entries else GENESIS
    e={"ts":ts or time.strftime("%Y-%m-%dT%H:%M:%S%z"),"title":title,"what":what,
       "grade":grade,"evidence":evidence or [],"prev":prev}
    e["hash"]=_hash(prev,e)
    with open(path or JOURNAL,"a") as f: f.write(json.dumps(e)+"\n")
    return {"ok":True,"entry":e,"chain":verify_chain(entries+[e]),"auto_send":False}
def redact(text):
    for pat,rep in PII: text=pat.sub(rep,text or "")
    return text
def export_markdown(path=None,redact_pii=True):
    entries=ensure_seeded(path); chain=verify_chain(entries)
    lines=["# Metaforge Witness Journal — export packet","",
      "Graded record: proven / reported / alleged / belief. Beliefs are marked",
      "as belief/opinion, never proven fact. Hash-chained, tamper-evident.",
      f"Chain valid: {chain['valid']} · entries: {chain['entries']} · head: {chain.get('head','')[:16]}…",""]
    for e in entries:
        what=redact(e["what"]) if redact_pii else e["what"]
        lines += [f"## {e['ts']} — {e['title']} [{e['grade']}]","",what,"",
                  "Evidence: "+("; ".join(e.get("evidence") or []) or "none listed"),
                  f"Hash: {e['hash'][:16]}… prev: {e['prev'][:16]}…",""]
    lines.append("God first. Mental privacy. Prepared for reporters/courts/oversight at Doug's direction only.")
    return "\n".join(lines)
def status(path=None):
    entries=ensure_seeded(path); chain=verify_chain(entries)
    grades={g:sum(1 for e in entries if e["grade"]==g) for g in GRADES}
    return {"module":"wave41","version":VERSION,"entries":len(entries),"grades":grades,
            "chain":chain,"auto_send":False,"network":False}
def run_all(state_dir=None):
    return {"module":"wave41","version":VERSION,"status":status(),
            "export_preview":export_markdown()[:600],"auto_send":False}
if __name__=="__main__":
    print(json.dumps(status(),indent=1))
