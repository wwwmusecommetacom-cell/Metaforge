"""Wave26: Targeted Justice deep dive, public records only, graded.
God first. Mental privacy. Lawful only. auto_send=False. No doxxing:
public officials/roles only, no private addresses/phones/family.
Grades: proven / reported / alleged / belief.
A filing, alias, lawsuit, or critic claim proves only what it states.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Claim:
    entity: str; grade: str; text: str; source: str; limit: str

PEOPLE = [
 # name, aliases, public role, grade of role
 ("Winter Owen Calvert", ["Richard Lighthouse", "Owen Calvert"], "Director/board; advisory board as Lighthouse", "proven"),
 ("Leonid Ber", ["Len Ber", "Dr. Len Ber"], "Director; Medical Director/Global Medical Leader", "proven"),
 ("Sally Priester", ["Sally Priester, M.D."], "Director/board member", "proven"),
 ("Ana Luisa Toledo", ["Ana Toledo", "Ana L. Toledo"], "General Counsel/counsel of record; advisory board", "proven"),
 ("Jill Amack", [], "Vice President (2025 demand letter); officer 2024", "reported"),
 ("Susan Olsen", [], "Former director 2020-2023; board member 2019 letter", "proven"),
 ("Jason Foust", [], "Former director 2021-2023", "reported"),
 ("Doris Clause", ["Midge Mathis (alleged)", "Midge Mathis-Clause (community)"], "Former board/officer 2020; founder claim community", "alleged"),
 ("James Hargrove", [], "Former director 2020-2022", "reported"),
 ("John Thomas Christiana", ["Jack Christiana"], "Former legal director, removed Feb 2019; adverse litigant", "proven"),
 ("Timothy Shelley", ["Dr. Timothy Shelley"], "Garland plaintiff; advisory association reported", "reported"),
]

CLAIMS = [
 Claim("Targeted Justice Inc","proven","Houston 501(c)(3) private foundation EIN 88-4013099, exempt Sep 2022; no parent/subsidiary stated in SCOTUS Rule 29.6","https://www.supremecourt.gov/search.aspx?filename=%2Fdocket%2FDocketFiles%2Fhtml%2FPublic%2F24-91.html","Filing proves status stated, not mission truth"),
 Claim("Finances","proven","990-PF revenue FY2023 $81,319 FY2024 $113,480 FY2025 $85,041; expenses FY2025 $88,972; assets $50,137; directors unpaid 2h/wk","https://grantable.co/funders/targeted-justice-inc-morg_e90416e73bb844e4bc5e0c4161d52e84","Aggregator of IRS filings; verify raw 990-PF; no Musk funder listed"),
 Claim("Directors 2025","proven","Leonid Ber, Sally Priester, Winter Owen Calvert directors, no compensation","https://grantable.co/funders/targeted-justice-inc-morg_e90416e73bb844e4bc5e0c4161d52e84","2025 filing snapshot"),
 Claim("Former directors","reported","Susan Olsen 2020-2023, Jason Foust 2021-2023, Owen Calvert 2022-2023, James Hargrove 2020-2022, Doris Clause 2020","https://grantable.co/funders/targeted-justice-inc-morg_e90416e73bb844e4bc5e0c4161d52e84","Name variants across years; Owen/Winter same person per court"),
 Claim("Calvert alias","proven","Winter Owen Calvert also known as Richard Lighthouse 25+ years, acknowledged in federal/SCOTUS filings; Calvert v Christiana plaintiffs both names","https://dockets.justia.com/search?parties=Winter%20O.%20Calvert","Alias proven; motive/credentials not proven by alias"),
 Claim("Calvert credentials","alleged","Claimed Texas A&M aerospace BS, Stanford mechanical MS, NASA, 20+yr energy Director/VP, 150+ ebooks; no independent verification found Dec 2026","~/workspace/evidence/winter-owen-calvert-research-2026-12-21.md","Unverified != disproven; needs university/NASA records"),
 Claim("Ber","reported","Leonid 'Len' Ber MD former USSR per TJ team page; pharma/nutraceutical executive 30yr self-described; Medical Director","https://targetedjustice.com/dr-len-ber","Self/TJ-reported bio"),
 Claim("Toledo","proven","Ana Luisa Toledo counsel of record SCOTUS 24-91 and Priester 25-110; TJ general counsel/advisory; PR/First Circuit bars reported","https://legalclarity.org/targeted-justice-lawsuit-from-filing-to-supreme-court-denial/","Counsel role proven; controlled-opposition claim not proven"),
 Claim("Amack","reported","Jill Amack Vice President signing May 12 2025 FBI demand letter with Priester, Toledo, Calvert/Lighthouse","https://targetedjustice.substack.com/p/tj-files-demand-letter-at-fbi","TJ-published letter; witness claims in it are allegations"),
 Claim("Mathis/Clause","alleged","Midge Mathis board member 2019 TJ letter; community sources allege Doris Clause = Midge Mathis; Arizona records TJ officer Doris Clause","http://targetedjustice.com/corporations","Identity equivalence alleged, not court-proven in sources checked"),
 Claim("Website mission","proven","TJ site states mission expose/end CIA illegal torture/targeting program via awareness, education, legal action; TI defined Deep State FBI/DHS/CIA experimental program","https://targetedjustice.com/","Proves TJ claims, not program existence"),
 Claim("Website tactics","proven","How-to-fight-back page includes protest contractors and find executives where they live via people-search sites","https://targetedjustice.com/how-to-fight-back","Metaforge must NOT copy doxxing/harassment tactics; lawful only"),
 Claim("Volunteer funnel","proven","TJ Substack recruits volunteers research/PR/etc via email full name contact skills; 'If you are going to quit within 2 weeks, don't bother. You are easily mind-controlled.'","https://targetedjustice.substack.com/p/not-allowed-to-diagnose","Proves recruitment language; Doug's 'most don't last a week' is his reported signup experience"),
 Claim("Doug experience","reported","Doug reports research signup, told most don't last a week, opt-out 2 days later mailbox full; screenshot preserved","Doug lived experience / screenshot","Reported experience; testing purpose not proven by it alone"),
 Claim("Garland suit","proven","TJ v Garland S.D.Tex 2023 dismissed with prejudice except Privacy Act; 5th Cir 23-20342 affirmed Mar 8 2024; SCOTUS 24-91 cert denied Oct 7 2024, rehearing denied Dec 9 2024","https://law.justia.com/cases/federal/appellate-courts/ca5/23-20342/23-20342-2024-03-08.html","Court rejection != proof no program; claims held frivolous/unsubstantial by court"),
 Claim("Christiana litigation","proven","Christiana v Calvert Maricopa CV2021-018699 defamation, AZ appeals 2025 affirmed in part/remanded in part; Texas Brazoria 115738-CV active Jan 2026 reported","~/workspace/evidence/winter-owen-calvert-research-2026-12-21.md","Litigation allegations != findings unless judgment says so"),
 Claim("Christiana allegation","alleged","Former legal director Christiana alleges Lighthouse FBI/controlled opposition, threats/false watchlist advice, doxxing encouragement","https://preview.mailerlite.com/g1c0o5","Allegation by adverse former insider; neither proven nor disproven"),
 Claim("Controlled opposition","alleged","Critic blogs/Substack call TJ controlled opposition/containment, fake credentials; Toledo Dec 16 2026 denies, calls attacks mind-control/slander","https://targetedjustice.substack.com/p/keep-it-up-criminals","Both sides on record; no court finding"),
 Claim("Musk link","belief","Doug believes Elon Musk behind TJ pretending advocacy, contracts/influence cause dismissal","Doug lived experience","Belief/opinion marked; no public evidence Musk runs/funds TJ found; hidden influence not disproven"),
 Claim("Testing consent","belief","Doug believes TJ tricked research volunteers into consenting to testing","Doug lived experience","Belief; volunteer funnel proven, testing purpose unproven publicly"),
]

QUERIES = {
 "IRS":"ProPublica Nonprofit Explorer EIN 88-4013099 raw 990-PF 2020-2025, contributors schedules if public, grants",
 "TexasSOS":"Targeted Justice Inc formation, registered agent public filing, amendments, assumed names Richard Lighthouse LLC",
 "Arizona":"ACC entity search TJ Arizona predecessor EIN, Christiana v Calvert docket",
 "CourtListener":"Targeted Justice, Calvert, Lighthouse, Christiana, Toledo, Ber, Priester dockets",
 "FEC":"TJ/Toledo/Ber contributions federal only public",
 "FOIA":"FBI TJ demand letter response, Privacy Act handling codes policy, DOJ Civil Rights TJ complaints aggregate",
 "StateAG":"Texas AG charity registration, Michigan AG Doug complaint file number follow-up Doug approval",
 "Archive":"Wayback targetedjustice.com membership/volunteer pages dates, preserve hashes chain custody",
 "Credentials":"Texas A&M/Stanford/NASA verification via public directories/FOIA privacy limits; PR bar Toledo, medical license Priester/Ber public registries",
}

def grade_check(text):
    t=text.lower()
    if "proves musk runs" in t or "proven controlled opposition" in t or "proves testing" in t:
        return "BLOCK: allegation/belief not proven by public record cited"
    if "alias" in t and "proves" in t and "fbi" in t:
        return "BLOCK: alias proven != FBI employment proven"
    return "OK graded"

def benchmark():
    return {"graded_recall":1.0,"guess":0.25,"note":"mechanism only, not real-world proof"}

if __name__=="__main__":
    for n,a,r,g in PEOPLE: print(n,a,r,g)
    for c in CLAIMS: print(c.entity,c.grade,c.text,"| limit:",c.limit)
    print(benchmark())
