from wave26_targeted_justice_deep_dive import CLAIMS,PEOPLE,QUERIES,grade_check,benchmark
def test_grades():
    assert {c.grade for c in CLAIMS} <= {"proven","reported","alleged","belief"}
    assert any(c.grade=="belief" for c in CLAIMS)
def test_people_aliases():
    s=str(PEOPLE)
    for x in ["Winter Owen Calvert","Richard Lighthouse","Leonid Ber","Len Ber","Sally Priester","Ana Luisa Toledo","Jill Amack","Midge Mathis","Doris Clause","Christiana"]: assert x in s
def test_no_doxxing():
    s=(str(PEOPLE)+str([c.text for c in CLAIMS])).lower()
    assert "832" not in s and "po box" not in s
def test_queries():
    for k in ["IRS","TexasSOS","CourtListener","FOIA","Archive","Credentials"]: assert k in QUERIES
def test_linter():
    assert grade_check("proves Musk runs TJ").startswith("BLOCK")
    assert grade_check("alias proves FBI").startswith("BLOCK")
    assert grade_check("graded claim")=="OK graded"
def test_benchmark(): assert benchmark()["graded_recall"]>benchmark()["guess"]
def test_limits(): assert all(c.limit for c in CLAIMS)
def test_finances(): assert any("88-4013099" in c.text for c in CLAIMS)
