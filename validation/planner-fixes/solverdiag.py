"""Diagnostic only: one gate traveller's checks at a given solver time limit, on a given checkout."""
import json, sys, tempfile
from pathlib import Path
root, key, limit = Path(sys.argv[1]).resolve(), sys.argv[2], float(sys.argv[3])
sys.path.insert(0, str(root / "brain" / "src")); sys.path.insert(0, str(root / "brain" / "scripts"))
import brain.ops as ops
ops.LIMITS["install"] = (100000, 3600)
from fastapi.testclient import TestClient
from brain.api import create_app
from brain.config import Settings
import london_gate as gate
import london_examples as ex
tmp = tempfile.mkdtemp()
settings = Settings(database_url=f"sqlite:///{tmp}/d.db", data_dir=root / "brain" / "data", admin_token="x",
                    alert_webhook_url=None, planner_time_limit_s=limit)
with TestClient(create_app(settings)) as c:
    p = next(x for x in gate.travellers() if x["key"] == key)
    r = c.post("/v1/installs", json={"channel": "stranger", "src": "diag",
                                     "consent": {"version": "2026-09", "research": True, "ai_processing": False}})
    h, uid = {"Authorization": f"Bearer {r.json()['token']}"}, r.json()["user_id"]
    c.put("/v1/me/profile", headers=h, json=p["profile"])
    c.post("/v1/me/swipes", headers=h, json={"items": [{"item": i, "reaction": x} for i, x in p["swipes"].items()]})
    trip = c.post("/v1/me/trips/days", headers=h, json={"start_date": ex.START.isoformat(), **p["trip"]}).json()
    f = gate.check(p, trip, gate.chances(c.app, uid))
    print(json.dumps({"key": key, "limit": limit, "fails": {g: len(v) for g, v in f.items() if g in ("G2b", "G11", "G12") },
                      "days": {d["date"]: [gate.base(s["moment_id"]) for s in (d.get("plan") or {}).get("stops", [])] for d in trip["days"]}}))
