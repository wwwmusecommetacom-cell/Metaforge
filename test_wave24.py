import wave24_mental_privacy_law as w

def test_flags():
    assert w.GOD_FIRST and w.MENTAL_PRIVACY and w.AUTO_SEND is False

def test_france_hard_law_native():
    f = w.by_jurisdiction("France")
    assert f.binding == "hard_law" and f.grade == "proven" and f.year == 2021
    assert "imagerie cérébrale" in f.native_name
    assert "consent" in f.english.lower()

def test_chile_constitutional():
    c = w.by_jurisdiction("Chile")
    assert c.binding == "constitutional"
    assert "actividad cerebral" in c.native_name

def test_spain_soft_law_not_binding():
    s = w.by_jurisdiction("Spain")
    assert s.binding == "soft_law" and s.grade == "soft_law"
    assert "NOT binding" in s.limits

def test_us_states():
    assert w.by_jurisdiction("Colorado").year == 2024
    assert w.by_jurisdiction("California").year == 2025

def test_claim_check_blocks_overstatement():
    assert w.claim_check("Spain law bans neurotechnology, illegal in Spain")
    assert w.claim_check("This proves Musk runs the program")
    assert w.claim_check("France limits brain imaging; Chile protects brain activity") == []

def test_teach_plain_honest():
    t = w.teach_plain()
    assert "France" in t and "Chile" in t and "none of this proves" in t

def test_benchmark():
    b = w.benchmark(); assert b["graded_score"] == 1.0 and "caveat" in b
