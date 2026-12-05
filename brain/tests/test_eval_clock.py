"""m400 (Batch 21): the evaluation clock. The gate's travellers are pinned to Fri 4 Dec 2026 and the API refuses a trip
that has ended, so from 5 Dec the gate, the benches and five tests stopped running. `Settings.today`
(BRAIN_EVAL_TODAY) is the date the planning paths take as "today"; unset, as in Render always, it is the real date."""
from datetime import date, timedelta

from fastapi.testclient import TestClient

from brain.api import create_app
from brain.config import DATA_DIR, Settings, get_settings

PAST = date(2026, 12, 4)   # the gate's Friday: already over on any day this test runs


def _client(tmp_path, today=None):
    return TestClient(create_app(Settings(
        today=today, database_url=f"sqlite:///{tmp_path}/clock.db", data_dir=DATA_DIR, admin_token="x",
        alert_webhook_url=None, planner_time_limit_s=0.2)))


def _trip(client, start):
    with client as c:
        return _post(c, start)


def _post(c, start):
    r = c.post("/v1/installs", json={"channel": "stranger", "src": "clock", "consent": {
        "version": "2026-09", "research": True, "ai_processing": False}})
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    return c.post("/v1/me/trips/days", headers=h, json={
        "start_date": start.isoformat(), "nights": 0, "per_day": 3, "day_start": "10:00", "day_end": "17:00"})


def test_without_the_clock_a_trip_that_has_ended_is_refused(tmp_path):
    out = _trip(_client(tmp_path), PAST)
    assert out.status_code == 422 and "ended" in out.text


def test_with_the_clock_the_same_trip_plans(tmp_path):
    out = _trip(_client(tmp_path, today=PAST), PAST)
    assert out.status_code == 201, out.text
    assert out.json()["days"][0]["date"] == PAST.isoformat()


def test_the_clock_also_sets_how_far_ahead_a_trip_may_start(tmp_path):
    with _client(tmp_path, today=PAST) as c:
        assert _post(c, PAST + timedelta(days=331)).status_code == 422   # about 11 months from the clock's date
        assert _post(c, PAST - timedelta(days=1)).status_code == 422     # and yesterday, by the clock, has ended


def test_the_setting_is_read_from_the_environment_and_is_off_by_default(monkeypatch):
    monkeypatch.delenv("BRAIN_EVAL_TODAY", raising=False)
    assert get_settings().today is None
    monkeypatch.setenv("BRAIN_EVAL_TODAY", "2026-12-04")
    assert get_settings().today == PAST
    monkeypatch.setenv("BRAIN_EVAL_TODAY", "  ")
    assert get_settings().today is None
