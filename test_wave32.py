import wave32_proposals as w, wave31_triggers as t
def test_990():
    r=w.analyze_990(); assert r["mean_revenue"]>0
    assert r["donors_named_publicly"]==[] and not r["auto_send"]
def test_foia():
    ft=w.FoiaTracker(); i=ft.add("DOJ","x")
    assert i["status"]=="draft_awaiting_doug" and not i["auto_send"]
    assert w.foia_deadline("2026-12-23")>"2026-12-23"
def test_ladder_grades():
    r=w.evidence_ladder()
    assert r["counts"]["proven"]>=2 and "belief" in r["counts"]
    assert any("Musk" in x["claim"] and "belief" in x["grade"]
               for x in r["rows"])
def test_tools(): assert w.tool_library()["all_verified"]
def test_run_all_no_send():
    r=w.run_all(); assert len(r["implemented"])==5
    assert not r["auto_send"] and not r["network"]
def test_trigger_wave32():
    r=t.run_trigger("wave32"); assert r["ok"] and not r["auto_send"]
