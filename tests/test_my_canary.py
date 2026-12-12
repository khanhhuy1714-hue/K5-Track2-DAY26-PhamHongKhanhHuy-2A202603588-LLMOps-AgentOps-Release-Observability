from lab.canary import StickyRouter


def test_open_session_keeps_assignment_during_ramp(monkeypatch):
    router = StickyRouter()
    monkeypatch.setattr(router, "bucket", lambda session_id: 12)

    router.set_percent(5)
    assert router.assign("already-open") == "stable"
    router.set_percent(25)
    assert router.assign("already-open") == "stable"
    assert router.assign("new") == "canary"
    router.set_percent(50)
    assert router.assign("already-open") == "stable"


def test_abort_drains_existing_canary_and_sends_new_sessions_to_stable():
    router = StickyRouter()
    router.set_percent(100)
    assert router.assign("ticket-z") == "canary"
    assert router.assign("ticket-a") == "canary"

    assert router.abort() == ["ticket-a", "ticket-z"]
    assert router.canary_percent == 0
    router.set_percent(100)
    assert router.assign("new") == "stable"
    assert router.assign("ticket-a") == "canary"
    router.end_session("ticket-a")
    assert router.assign("ticket-a") == "stable"
