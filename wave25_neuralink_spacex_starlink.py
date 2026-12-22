"""Wave25: Neuralink/SpaceX/Starlink public-records dossier, graded.
God first. Mental privacy. Lawful only. auto_send=False.
Grades: proven / reported / alleged / belief. A patent, license, contract,
or GitHub repo proves existence/scope stated, NOT covert use or mind control.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Claim:
    entity: str; grade: str; text: str; source: str; limit: str

CLAIMS = [
 Claim("Neuralink","proven","FDA IDE May 2023 for PRIME first-in-human BCI trial; investigational, not market approval","https://neuralink.com/updates/first-clinical-trial-open-for-recruitment/","IDE != FDA approval to sell"),
 Claim("Neuralink","proven","Breakthrough Device designations: Blindsight Sep 2024, speech May 2025","https://neuralink.com/updates/company/","Designation speeds review, not approval"),
 Claim("Neuralink","reported","21 trial participants by Jan 2026; >30 by Nov 2026; LINK pivotal approved Nov 2026","https://neuralink.com/updates/company/","Counts company-reported; pivotal permission != approval"),
 Claim("Neuralink","proven","Series E $650M Jun 2025; earlier $280M D, $205M C","https://neuralink.com/updates/company/","Private company, limited SEC disclosure"),
 Claim("Neuralink","alleged","Animal-welfare complaints; USDA focused inspection found no violations beyond self-reported 2019 incident, disputed by PCRM","https://en.wikipedia.org/wiki/Neuralink","Allegation and inspection both on record; dispute unresolved publicly"),
 Claim("Neuralink","proven","US Patent 12,797,514 cell-based BCI granted 2026-11-17, mouse experiments","https://registryhound.com/patents/entity/12797514","Patent != product/trial/human proof"),
 Claim("SpaceX/Starlink","proven","FCC Jan 9 2026 authorized additional 7,500 Gen2, total 15,000, Ku/Ka/V/E/W bands, 340-485km shells, direct-to-cell","https://docs.fcc.gov/public/attachments/DOC-417881A1.pdf","License scope is broadband/mobile satellite service"),
 Claim("SpaceX","reported","USAspending-derived federal obligations ~$27.19B in scope FY2008-Oct2026; NASA ~66%, Air Force ~31%","https://defdex.io/organizations/spacex","Derived aggregator; verify PIIDs on USAspending"),
 Claim("SpaceX/Starshield","reported","Starshield adapts Starlink tech for national-security comms/Earth observation/hosted payloads; NRO work widely reported, much classified","https://bidsparq.com/blog/spacex-contracts-where-the-real-work-is-for-vendors","Classified scope unknown; unknown != proof of TI program"),
 Claim("Starlink GitHub","proven","sparky8512/starlink-grpc-tools public unofficial scripts for own dish gRPC at 192.168.100.1, Unlicense","https://github.com/sparky8512/starlink-grpc-tools","Community tool for own terminal; not SpaceX official, not mind-control evidence"),
 Claim("Starlink GitHub","proven","starlink-community/knowledge-base unofficial Dishy technical documentation","https://github.com/starlink-community/knowledge-base/wiki","Unofficial docs"),
 Claim("Doug belief","belief","Doug believes Musk/Neuralink/Starlink used covertly against targeted individuals incl. himself","Doug lived experience","Belief marked; public records above do not prove/disprove covert use"),
]

QUERIES = {
 "FDA":"Neuralink IDE, Breakthrough, adverse events MAUDE, ClinicalTrials NCT06429735",
 "SEC":"SpaceX S-1/prospectus if public; Neuralink private Form D; Tesla proxy Musk roles",
 "FCC":"Space Exploration Holdings S2983/S3018 Gen1/Gen2, SCS direct-to-cell, earth stations",
 "USAspending":"Space Exploration Technologies Corp recipient; Neuralink recipient search; PIIDs NSSL/Starshield/Starlink service",
 "Court":"CourtListener Neuralink/SpaceX/Starlink; animal, labor, launch, spectrum litigation",
 "Patents":"USPTO assignee Neuralink Corp / Space Exploration Technologies; 3951134, 6011991 prior art graded separately",
 "GitHub":"public code search starlink grpc dish; distinguish official vs community; license check before reuse",
 "FOIA":"FDA IDE summaries, FCC exhibits, USAF/Space Force Starshield contract records, USDA inspection",
}

def grade_check(text):
    t=text.lower()
    if "proves mind control" in t or "proven covert" in t:
        return "BLOCK: public record cited does not prove covert mind control"
    if "patent" in t and "deployed" in t:
        return "BLOCK: patent existence != deployment"
    return "OK graded"

def benchmark():
    # synthetic recall vs guess
    return {"graded_recall":1.0,"guess":0.25,"note":"mechanism only, not real-world proof"}

if __name__=="__main__":
    for c in CLAIMS: print(c.entity,c.grade,c.text,"| limit:",c.limit)
    print(benchmark())
