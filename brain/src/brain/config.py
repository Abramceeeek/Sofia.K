"""Settings from environment variables, with local-development defaults."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


@dataclass(frozen=True)
class Settings:
    database_url: str
    data_dir: Path
    admin_token: str | None          # unset = admin endpoints disabled
    alert_webhook_url: str | None    # where safety alerts are posted (Abram, and the backup helper)
    planner_time_limit_s: float
    testflight_url: str | None = None   # D114: the public TestFlight link a share page offers; unset until external testing
    duffel_token: str | None = None     # D120: flight search; unset = sample flights, clearly labelled
    liteapi_key: str | None = None      # D120: places to stay; unset = sample stays, clearly labelled
    tfl_app_key: str | None = None      # Stage 1: TfL journey times; unset = the straight-line estimate
    met_office_key: str | None = None   # Stage 1: Met Office forecast; unset = no weather, as before
    backup_key: str | None = None       # Stage 1: the public key nightly backups are encrypted to (backup.py)
    backup_token: str | None = None     # Stage 1: unlocks the encrypted backup only (the nightly GitHub job)
    ops_webhook_url: str | None = None  # Stage 1: where error alerts go; unset = the safety webhook, marked (ops.py)
    # m203: live prices for a stay's nearby dates. Off until Nuitée confirms its terms in writing (Abram, 7 Nov):
    # decisions/liteapi-clarification.md. Off means labelled sample prices.
    stay_dates_live: bool = False
    # m218: the ECB's daily euro reference rates (free, no key), to compare prices in different currencies. Off until
    # Abram switches it on (decisions/currency-comparison.md). Off means: one currency is compared as before; several
    # are grouped by currency, never ranked against each other.
    fx_rates_live: bool = False
    # Audit SEC-07: the interactive API pages (/docs, /redoc, /openapi.json) list every route, the admin ones too.
    # Off unless BRAIN_API_DOCS=1, which is for a developer's own machine and never set in Render.
    api_docs: bool = False
    # m372 (batch 11): more search time for a trip stretch whose plan still has something measurably wrong and whose
    # problem is complex (searchtime.py). m374 (Abram, batch 12: "Keep the experimental behaviour isolated until the
    # measurements justify enabling it"): off by default; BRAIN_PLANNER_ADAPTIVE=1 turns it on.
    planner_adaptive: bool = False
    # m376 (batch 13): planner experiments, each off unless named (experiments.py): anchor, history, recovery.
    # BRAIN_PLANNER_EXPERIMENTS=anchor,history turns two on. Never set in Render until Abram adopts one.
    planner_experiments: frozenset = frozenset()
    # m400 (Batch 21, the evaluation clock): the date the planning paths take as "today", for evaluation and tests
    # only (BRAIN_EVAL_TODAY=2026-12-04). The gate's travellers are pinned to Fri 4 Dec 2026, and the API refuses a
    # trip that has ended, so from 5 Dec the gate, the benches and five tests could no longer run. Unset (as in
    # Render, always) means the real date. It never touches stored timestamps, flights, stays or the Test B pair.
    today: date | None = None
    # m401 (Batch 21): `det_search`'s budget, for an evaluation run that wants a lighter or deeper search than
    # experiments.DET_SOLUTIONS_PER_S (BRAIN_DET_SOLUTIONS_PER_S). Read only when `det_search` is named.
    det_solutions_per_s: float | None = None
    # m403 (Batch 22): `value_choice`'s free-hour value and `extra_top`'s number, for an evaluation sweep
    # (BRAIN_FREE_HOUR_VALUE="-0.75" for every day feel, or "balanced:-0.75,full:-1.25"; BRAIN_EXTRA_TOP=13). Read only
    # when their experiment is named; unset, experiments.FREE_HOUR_VALUE and EXTRA_TOP.
    free_hour_value: dict | None = None
    extra_top: int | None = None


def driver_url(raw: str) -> str:
    """Render gives `postgresql://…` (older services `postgres://…`); SQLAlchemy needs the psycopg driver."""
    for prefix in ("postgres://", "postgresql://"):
        if raw.startswith(prefix):
            return "postgresql+psycopg://" + raw[len(prefix):]
    return raw


def _first(*names: str) -> str | None:
    """The first of these environment variables that is set: the keys may have been named a little differently in
    Render, and /v1/health says whether each was found (never its value)."""
    for n in names:
        if v := (os.environ.get(n) or "").strip():
            return v
    return None


def _named_like(includes: tuple[str, ...], kinds: tuple[str, ...] = ("KEY", "API", "TOKEN", "SECRET")) -> str | None:
    """The first variable (in name order, so the choice is stable) whose name, without spaces or punctuation, contains
    one of `includes` and one of `kinds`: for a key saved in Render under a name we didn't think of."""
    for n in sorted(os.environ):
        u = "".join(ch for ch in n.upper() if ch.isalnum())
        if any(w in u for w in includes) and any(k in u for k in kinds) and (v := os.environ[n].strip()):
            return v
    return None


def _file(path: Path) -> str | None:
    """A public value kept in the repository (the backup's public key: safe to share by design)."""
    try:
        return path.read_text(encoding="utf-8").strip() or None
    except OSError:
        return None


def _eval_today(raw: str | None) -> date | None:
    return date.fromisoformat(raw.strip()) if raw and raw.strip() else None


def _free_hour_value(raw: str | None) -> dict | None:
    """ "-0.75" (every day feel) or "balanced:-0.75,full:-1.25" (the others keep their default). """
    if not raw or not raw.strip():
        return None
    if ":" not in raw:
        return {k: float(raw) for k in ("relaxed", "balanced", "full")}
    out = {}
    for part in raw.split(","):
        k, v = part.split(":")
        if k.strip() not in ("relaxed", "balanced", "full"):
            raise ValueError(f"BRAIN_FREE_HOUR_VALUE: unknown day feel {k.strip()!r}")
        out[k.strip()] = float(v)
    return out


def _experiments(raw: str | None) -> frozenset:
    from .experiments import parse
    return parse(raw)


def get_settings() -> Settings:
    return Settings(
        database_url=driver_url(os.environ.get("BRAIN_DATABASE_URL", "sqlite:///./brain.db")),
        data_dir=Path(os.environ.get("BRAIN_DATA_DIR", str(DATA_DIR))),
        admin_token=os.environ.get("BRAIN_ADMIN_TOKEN") or None,
        alert_webhook_url=os.environ.get("BRAIN_ALERT_WEBHOOK_URL") or None,
        planner_time_limit_s=float(os.environ.get("BRAIN_PLANNER_TIME_LIMIT_S", "1.0")),
        testflight_url=os.environ.get("BRAIN_TESTFLIGHT_URL") or None,
        duffel_token=os.environ.get("DUFFEL_ACCESS_TOKEN") or None,
        liteapi_key=os.environ.get("LITEAPI_KEY") or None,
        tfl_app_key=_first("TFL_APP_KEY", "TFL_API_KEY", "TFL_KEY", "TFL_PRIMARY_KEY") or _named_like(("TFL",)),
        met_office_key=_first("MET_OFFICE_API_KEY", "MET_OFFICE_KEY", "METOFFICE_API_KEY", "MET_API_KEY",
                              "MET_OFFICE_DATAHUB_KEY") or _named_like(("METOFFICE", "DATAHUB", "WEATHER")),
        backup_key=_first("BRAIN_BACKUP_PUBLIC_KEY") or _file(DATA_DIR / "backup_public_key.txt"),
        backup_token=_first("BRAIN_BACKUP_TOKEN"),
        ops_webhook_url=_first("BRAIN_OPS_WEBHOOK_URL"),
        api_docs=os.environ.get("BRAIN_API_DOCS", "") == "1",
        planner_adaptive=os.environ.get("BRAIN_PLANNER_ADAPTIVE", "0") == "1",
        planner_experiments=_experiments(os.environ.get("BRAIN_PLANNER_EXPERIMENTS")),
        today=_eval_today(os.environ.get("BRAIN_EVAL_TODAY")),
        det_solutions_per_s=float(os.environ["BRAIN_DET_SOLUTIONS_PER_S"])
        if os.environ.get("BRAIN_DET_SOLUTIONS_PER_S") else None,
        free_hour_value=_free_hour_value(os.environ.get("BRAIN_FREE_HOUR_VALUE")),
        extra_top=int(os.environ["BRAIN_EXTRA_TOP"]) if os.environ.get("BRAIN_EXTRA_TOP") else None,
    )
