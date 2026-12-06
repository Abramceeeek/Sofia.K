"""m327 (Abram, 24 Nov): every plan records the Brain commit and the app build, so feedback is read per version."""
from datetime import date, timedelta

from brain import db, versions

from test_api import client, install  # noqa: F401  (the API fixture)


def test_a_plan_records_the_brain_commit_and_the_app_build(client, monkeypatch):
    monkeypatch.setenv("RENDER_GIT_COMMIT", "c2513fa9f08b0a5e04af12e3ceffde488ce19354")
    h, uid = install(client)
    start = (date.today() + timedelta(days=3)).isoformat()
    r = client.post("/v1/me/trips/days", headers={**h, "X-ODYS-Build": "ios-114"},
                    json={"start_date": start, "nights": 0})
    assert r.status_code == 201, r.text
    with client.app.state.Session() as s:
        plans = s.query(db.Plan).filter_by(user_id=uid).all()
    pop = client.app.state.pop.version
    assert pop and plans and all(p.intent["versions"] == {"brain": "c2513fa", "app": "ios-114", "experiments": [],
                                                          "population": pop} for p in plans)


def test_a_plan_records_the_planner_experiments_that_made_it_and_a_blind_plan_records_none(tmp_path):
    """m404 (after-9-Nov #117): without this a rating could not say which rule had planned the stop."""
    from test_rest_not_place import DAY, _app
    with _app(tmp_path, {"rest_not_place", "fill_fix"}) as c:
        h, uid = install(c)
        assert c.post("/v1/me/plans", headers=h, json=DAY).status_code == 201
        assert c.post("/v1/me/plans", headers=h, json={**DAY, "blind": True}).status_code == 201
        start = (date.today() + timedelta(days=3)).isoformat()
        assert c.post("/v1/me/trips/days", headers=h, json={"start_date": start, "nights": 0}).status_code == 201
        with c.app.state.Session() as s:
            rows = s.query(db.Plan).filter_by(user_id=uid).order_by(db.Plan.id).all()
    named = [r.intent["versions"]["experiments"] for r in rows]
    assert named[0] == ["fill_fix", "rest_not_place"] and named[1] == [] and named[2] == ["fill_fix", "rest_not_place"]
    assert all(r.intent["versions"]["population"] for r in rows)


def test_the_test_b_pair_never_records_an_experiment():
    versions.planner({"value_choice"}, "v9")
    try:
        assert versions.stamp({"testb_pair": True})["versions"]["experiments"] == []
        assert versions.stamp({"trip": 1})["versions"] == {"brain": versions.brain_version(), "app": None,
                                                           "experiments": ["value_choice"], "population": "v9"}
        assert versions.stamp(None)["versions"]["experiments"] == ["value_choice"]
    finally:
        versions.planner()


def test_only_a_build_identifier_is_kept_never_free_text():
    assert versions.app_build("android-22") == "android-22" and versions.app_build(" iOS-114 ") == "ios-114"
    assert versions.app_build("ios-114; drop table") is None and versions.app_build("my name") is None
    assert versions.app_build(None) is None
