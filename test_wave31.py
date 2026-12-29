import tempfile, wave31_triggers as t, wave29_chat as c
def test_inventory(): r=t.inventory(); assert r["py_files"]>50 and r["parse_ok"]>50
def test_amplifier(): assert t.amplifier()["verified"]
def test_self_enhance_proposals():
    with tempfile.TemporaryDirectory() as d:
        r=t.run_trigger("self-enhance",d,queue_fn=c.queue_item)
        assert r["ok"] and r["result"]["proposals_queued"]>=1
        assert all(p["status"]=="awaiting_doug" for p in r["result"]["proposals"])
def test_investigator(): r=t.investigator(); assert r["chain_valid"] and not r["auto_send"]
def test_allowlist_blocks(): assert not t.run_trigger("os.system('id')")["ok"]
def test_run_all_chat():
    with tempfile.TemporaryDirectory() as d:
        r=c.handle_message("run all files",state_dir=d)
        assert r["ok"] and len(r["results"])==4 and not r["auto_merge"]
def test_help_lists_run(): assert "run inventory" in c.handle_message("help")["reply"]
