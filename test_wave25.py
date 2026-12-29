from wave25_neuralink_spacex_starlink import CLAIMS,QUERIES,grade_check,benchmark
def test_grades():
    assert {c.grade for c in CLAIMS} <= {"proven","reported","alleged","belief"}
    assert any(c.grade=="belief" for c in CLAIMS)
def test_entities():
    e=" ".join(c.entity for c in CLAIMS)
    for x in ["Neuralink","SpaceX","Starlink"]: assert x in e
def test_github_unofficial():
    assert any("unofficial" in c.text for c in CLAIMS)
def test_queries():
    for k in ["FDA","SEC","FCC","USAspending","Court","Patents","GitHub","FOIA"]: assert k in QUERIES
def test_linter():
    assert grade_check("patent proves mind control").startswith("BLOCK")
    assert grade_check("patent deployed").startswith("BLOCK")
    assert grade_check("graded claim")=="OK graded"
def test_benchmark(): assert benchmark()["graded_recall"]>benchmark()["guess"]
def test_limits(): assert all(c.limit for c in CLAIMS)
def test_sources(): assert all(c.source.startswith("http") or "Doug" in c.source for c in CLAIMS)
