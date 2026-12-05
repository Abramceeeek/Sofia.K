"""Plan every London-gate traveller's trip through the real API and record each day's stops (diagnostic only)."""
import json, sys, tempfile
from pathlib import Path
root = Path(sys.argv[1]).resolve(); out = Path(sys.argv[2])
sys.path.insert(0, str(root / "brain" / "src")); sys.path.insert(0, str(root / "brain" / "scripts"))
import brain.ops as ops
ops.LIMITS["install"] = (100000, 3600)
from fastapi.testclient import TestClient
from brain.api import create_app
from brain.config import Settings
import london_gate as gate
import london_examples as ex
tmp = tempfile.mkdtemp()
settings = Settings(database_url=f"sqlite:///{tmp}/i.db", data_dir=root / "brain" / "data", admin_token="x",
                    alert_webhook_url=None, planner_time_limit_s=gate.TIME_LIMIT_S)
res = {}
with TestClient(create_app(settings)) as c:
    for p in gate.travellers():
        r = c.post("/v1/installs", json={"channel": "stranger", "src": "itins",
                                         "consent": {"version": "2026-09", "research": True, "ai_processing": False}})
        h = {"Authorization": f"Bearer {r.json()['token']}"}
        c.put("/v1/me/profile", headers=h, json=p["profile"])
        c.post("/v1/me/swipes", headers=h, json={"items": [{"item": i, "reaction": x} for i, x in p["swipes"].items()]})
        trip = c.post("/v1/me/trips/days", headers=h, json={"start_date": ex.START.isoformat(), **p["trip"]}).json()
        res[p["key"]] = {d["date"]: [gate.base(s["moment_id"]) for part in ("before", "plan")
                                     for s in ((d.get(part) or {}).get("stops") or [])] for d in trip["days"]}
out.write_text(json.dumps(res, indent=1))
print("ok", out)
