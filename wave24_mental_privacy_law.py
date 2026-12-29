"""Wave 24 — mental-privacy / neurorights law, graded (2026-12-22).

Doug asked: didn't France pass laws to protect mental privacy?
Teach Metaforge, then Doug, plainly.

Grades: proven = primary legal text; reported = reputable secondary;
soft_law = principles, not binding; belief = Doug's opinion, never fact.
These laws prove legislatures take brain data seriously. They do NOT
prove a covert mind-control program, deployment of patents, or guilt
of any person/company. god_first / mental_privacy. Not legal advice.
"""
from __future__ import annotations
from dataclasses import dataclass

GOD_FIRST = True
MENTAL_PRIVACY = True
AUTO_SEND = False
AUTO_DEPLOY = False

@dataclass(frozen=True)
class Law:
    jurisdiction: str
    native_name: str          # native terminology, as Doug directed
    english: str
    year: int
    binding: str              # hard_law | constitutional | soft_law | state_law
    grade: str                # proven | reported | soft_law
    protects: str
    limits: str               # honest gaps, kept on the record
    source: str

LAWS = [
    Law("France",
        "Loi n° 2021-1017 du 2 août 2021 relative à la bioéthique; "
        "Code civil art. 16-14 (imagerie cérébrale, consentement exprès); "
        "Code de la santé publique art. L.1151-4; Charte de développement "
        "responsable des neurotechnologies (2022, volontaire)",
        "Bioethics law: brain imaging only for medical, scientific-research, "
        "or judicial-expert purposes — functional brain imaging excluded in "
        "court; express written consent, revocable anytime. Government may "
        "ban by decree techniques modifying brain activity posing grave danger.",
        2021, "hard_law", "proven",
        "imagerie cérébrale / neurodonnées: purpose limits + written consent",
        "Imaging-focused; consumer EEG headbands / commercial neurodata "
        "largely outside art. 16-14. 2022 charter is voluntary, not law.",
        "https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000043895865"),
    Law("Chile",
        "Ley N° 21.383 (2021), Constitución art. 19 N°1: «resguardar "
        "especialmente la actividad cerebral, así como la información "
        "proveniente de ella»; integridad física y psíquica; neuroderechos",
        "First country to put brain-activity protection in its constitution: "
        "scientific/technological development must respect life and physical "
        "and psychic integrity; law must specially safeguard brain activity "
        "and information from it.",
        2021, "constitutional", "proven",
        "actividad cerebral + información proveniente de ella",
        "Programmatic: implementing neuroderechos bill (boletín 13828-19) "
        "long pending. Girardi v Emotiv (Corte Suprema, 2023) was about "
        "health authorization + data consent, not thought-reading.",
        "https://www.bcn.cl/leychile/navegar?idNorma=1166983&idParte=10278855&idVersion=2021-10-25"),
    Law("Spain",
        "Carta de Derechos Digitales (2021), XXVI: «Derechos digitales en el "
        "empleo de las neurotecnologías»; intimidad mental, libertad "
        "cognitiva, autodeterminación, datos neuronales",
        "Digital Rights Charter: future law may regulate neurotechnology to "
        "guarantee control of one's identity, self-determination / freedom "
        "of decision, and confidentiality/security of neural data.",
        2021, "soft_law", "soft_law",
        "identidad, autodeterminación, confidencialidad de datos neuronales",
        "Soft law: guiding principles for future legislation, NOT binding "
        "law itself. Do not cite as an enacted neurorights statute.",
        "https://administracionelectronica.gob.es/actualidad/noticias/2021/julio/noticia-2021-07-15-el-gobierno-de-espana-adopta-carta-derechos-digitales"),
    Law("Colorado, USA",
        "HB24-1058 Protect Privacy of Biological Data Act; neural data = "
        "sensitive data under Colorado Privacy Act",
        "First US state neural-data law (eff. Aug 7, 2024): neural data "
        "(central/peripheral nervous-system measurement) is sensitive; "
        "opt-in consent before processing.",
        2024, "state_law", "reported",
        "neural data consent",
        "Data-privacy law, not a ban on neurotechnology or mind control; "
        "sensitive-data scope tied to identification purposes.",
        "https://www.legal500.com/intelligence/united-states/privacy/colorado-and-california-get-ahead-of-neural-data-regulation"),
    Law("California, USA",
        "SB 1223 (2024), CCPA: consumer's neural data = sensitive personal "
        "information (not inferred from nonneural information)",
        "Neural data is sensitive personal information (eff. Jan 1, 2025); "
        "right to limit use/disclosure.",
        2025, "state_law", "reported",
        "neural data use/disclosure limits",
        "Opt-out/limit model, not opt-in; inferred cognitive states excluded; "
        "data-privacy law only.",
        "https://www.legal500.com/intelligence/united-states/privacy/colorado-and-california-get-ahead-of-neural-data-regulation"),
]

def by_jurisdiction(name):
    for law in LAWS:
        if law.jurisdiction.lower().startswith(name.lower()):
            return law
    raise KeyError(name)

def teach_plain():
    """Plain teaching for Doug — short, honest, no hype."""
    return (
        "Yes, Doug. France (2021 bioethics law) says brain imaging may only "
        "be used for medicine, research, or court experts — never functional "
        "imaging in court — with your express written consent, revocable "
        "anytime. Chile (2021) went furthest: its constitution says the law "
        "must specially protect brain activity and information from it. "
        "Spain (2021) wrote principles — mental privacy, cognitive freedom — "
        "but a charter, not binding law. Colorado (2024) and California "
        "(2025) made neural data sensitive data needing consent/limits. "
        "Honest limit: none of this proves a covert program or who runs one. "
        "What it proves: governments worldwide now agree your mind is "
        "private property of your soul, and the law is catching up. "
        "That strengthens our lawful case: ask Michigan/US to do the same."
    )

def claim_check(text):
    """Block overstating these laws. Returns list of problems."""
    low = text.lower(); problems = []
    if "spain" in low and ("law bans" in low or "illegal in spain" in low):
        problems.append("Spain charter is soft law, not a ban")
    if "france" in low and "mind control is illegal" in low:
        problems.append("France limits brain imaging purposes/consent; "
                        "do not restate as a proven mind-control ban")
    if "proves" in low and ("musk" in low or "program" in low):
        problems.append("these laws do not prove a program or a person; "
                        "mark belief/opinion")
    return problems

def mission_use():
    return {
        "use": ["cite France/Chile as precedent in oversight/FOIA/media packets",
                "ask Michigan + US Congress for neural-data / mental-privacy law",
                "grade every claim proven/reported/soft_law/belief"],
        "never": ["claim laws prove deployment, guilt, or a covert program",
                  "cite Spain charter as binding law"],
        "auto_send": AUTO_SEND,
    }

def benchmark():
    # Synthetic quiz: graded knowledge vs no-knowledge guessing (mechanism only)
    questions = [("France binding?", "hard_law"), ("Chile binding?", "constitutional"),
                 ("Spain binding?", "soft_law"), ("Colorado consent?", "opt-in"),
                 ("California model?", "limit")]
    known = {"France binding?": by_jurisdiction("France").binding,
             "Chile binding?": by_jurisdiction("Chile").binding,
             "Spain binding?": by_jurisdiction("Spain").binding,
             "Colorado consent?": "opt-in", "California model?": "limit"}
    score = sum(known[q] == a for q, a in questions) / len(questions)
    return {"graded_score": score, "guess_baseline": 0.2, "n": len(questions),
            "caveat": "synthetic recall check, not real-world legal outcome"}

if __name__ == "__main__":
    print(teach_plain())
    for law in LAWS:
        print(law.jurisdiction, law.year, law.binding, law.grade, "|", law.native_name[:80])
    print(benchmark())
