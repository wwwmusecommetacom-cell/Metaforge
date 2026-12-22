import wave23_mission_execution as w
def test_no_auto():
    assert w.AUTO_SEND is False and w.GOD_FIRST and w.MENTAL_PRIVACY
    d=w.complaint_draft("MI AG"); assert d.status=="awaiting_doug"
    try: d.send(); assert False
    except RuntimeError: pass
def test_approval_gate():
    d=w.media_draft("Outlet")
    try: d.approve(True,False); assert False
    except ValueError: pass
    assert d.approve(True,True).status=="approved_by_doug_not_sent"
def test_opinion_marked():
    for d in [w.complaint_draft("x"),w.oversight_draft(),w.media_draft("y")]:
        assert "opinion" in d.body.lower()
    assert "opinion" in w.announcement_final().lower()
    assert "not proven" in w.announcement_final()
def test_packet():
    items=[w.EvidenceItem("a","doc",True,True,True,True,"s")]
    assert w.packet_readiness(items)["ready"]
    assert w.packet_readiness([])["readiness"]==0
def test_support_and_benchmark():
    assert any("988" in s["contact"] for s in w.SUPPORT)
    b=w.benchmark(); assert b["n"]==40 and "caveat" in b
def test_foia():
    assert "FOIA" in w.foia_draft("FBI","records re targeted individuals").body
