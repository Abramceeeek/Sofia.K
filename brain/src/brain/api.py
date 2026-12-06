"""The brain's HTTP API, used by the SwiftUI app (the face) and by Abram's admin tools.

Run locally:  BRAIN_API_DOCS=1 uvicorn brain.api:app --app-dir src --reload     (docs at /docs)
"""

from __future__ import annotations

import csv
import hashlib
import os
import re
import secrets
import time
import uuid
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np
import yaml
from fastapi import Body, Depends, FastAPI, Header, HTTPException, Path, Query, Request, Response
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import (backup, daybudget, dayplan, db, explain, food, fx, notify, ops, preference, preview, reasons, searchtime, experiments, share, stayprices, summary, testb, travelcalendar, traveltiming, triplength,
               trips, tripdays)
from .categories import category_observation, cohort, load_categories
from .aspiration import NONE, load_aspiration
from .config import DATA_DIR, Settings, get_settings
from .features import Conditions, moment_features
from .moments import Moment, Point, load_moments
from .personal import DeltaPosterior, prior_only
from .popularity import load_popularity
from .population import PopulationModel, load_population
from . import match as match_engine
from .catalogue import load_checked
from .experiences import load_places
from .schemas import (AcceptSuggestionIn, GroupJoinIn, GroupTripIn, AlternativesIn, AnswersIn, CategoriesIn, ChoicesIn, ConditionsIn, CorrectionsIn, CuratedPlanIn, DayFeedbackIn,
                      PreviewCodeIn,
                      EventIn, FlightSearchIn, InstallIn, InstallOut, PairFeedbackIn, PairIn, PlanFeedbackIn, PlanRequest,
                      ProfileIn, RatingIn, SafetyIn, SafetyReplyIn, StayCompareIn, StaySearchIn, SurveyIn, SwipesIn,
                      TripDaysIn,
                      TripLengthIn)
from .scoring import conjoint_observation, named_weights, rating_observation, swipe_observation, update_person
from .sun import sunset
from .places import load_destinations
from .travel import LondonEstimate
from .tfl import TflTravel, TravelStore, next_weekday_1pm
from .ghoidc import GithubOIDC
from .weather import Forecast
from . import versions
from . import suggestions

versions.install_plan_stamp(db.Plan)   # m327: every plan row records the Brain commit and the app build

# D107 (GUESS): the most a person spends on a day out, from the "about you" budget band; null means no limit
BUDGET_BAND_GBP = {"under_20": 20.0, "20_40": 40.0, "40_70": 70.0, "70_plus": None}
EXAMPLE_SHOT_CARD = "m_waterloo_bridge_sunset"   # the Test A example (D106), shown on the photos screen
# D112: the example day shown before consent. Not personal (population weights only), and a Sunday, so it overlaps
# little with the Test B pair (a Saturday afternoon). m151: it leaves out the generic plan's places (National Gallery,
# Borough Market, the Royal Festival Hall as its rain swap) and every moment in 15% or more of simulated Test B
# personal plans (m153: 200 people, the short onboarding, the loved-place and end-time rules), so nobody meets a
# Test B stop here first and can tell which plan is which
EXAMPLE_DAY = dict(start_name="Charing Cross station", start=(51.507819, -0.126137), start_time="10:30",
                   end_time="14:30", stops=3, weekday="sun", day_label="An example Sunday",
                   exclude=("m_national_gallery", "m_borough_market_graze", "m_rfh_foyers_rest",
                            "m_bm_great_court", "m_garden_at_120", "m_to_river_somerset", "m_waterloo_bridge_sunset",
                            "m_st_dunstan_garden", "m_national_portrait_gallery", "m_greenwich_wolfe_view",
                            "m_millennium_bridge_dome", "m_alderman_stairs_sunset", "m_park_break_embankment",
                            "m_beigel_bake_late",
                            # D116: the shopping moments, so the first thing people see isn't two shops
                            "m_burlington_arcade", "m_liberty_timber_galleries", "m_leadenhall_market",
                            "a_old_spitalfields_market", "a_portobello_saturday"))


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _tester_code(text: str | None) -> str | None:
    """Build 2: "ucl hiking " → "UCL-HIKING". Letters, digits and hyphens only."""
    code = re.sub(r"[^A-Z0-9-]", "", re.sub(r"\s+", "-", (text or "").strip().upper()))
    return code[:40] or None


# m326 (the London gate, G2): a trip day ending over 45 min early tries up to this many more places, one at a time,
# and stops at the first that fills the day (the place on the way, and days with the person's own plans, don't)
EXTRA_PLACES_MAX = 4
# m346 (Abram, 24 Nov): "Pace determines physical intensity. Day Feel determines itinerary density": the extra places
# beyond the person's own number follow how full they want their days, never their pace ("Do not assume that a gentle
# traveller wants fewer experiences"). Pace still sets journeys, their budget and strenuous stops. No answer: balanced.
EXTRA_BY_FEEL = {"relaxed": 0, "balanced": 2, "full": EXTRA_PLACES_MAX}
SUN_TZ = {"GB": "Europe/London", "ES": "Europe/Madrid"}
BACK_EXCESS_MAX = 45   # m353: minutes of early end, waits or travel over budget a day may gain to avoid a crossing back   # m349: the local clock a destination's sunset is told in
# m346: what an extra place is worth to the solver, in utility units, by day feel: a full day ("make the most of the
# available day") takes a strong match whose journey and wait cost a little more than a balanced day would accept
EXTRA_BONUS_BY_FEEL = {"relaxed": 0.0, "balanced": 0.5, "full": 1.0}
MAX_TRIP_DAYS = 7   # D120: days planned in one request (about a second each on the free server)


def mins_between(a: str, b: str) -> int:
    """D122: the length of the person's day in minutes ("10:00", "18:00" → 480), for the trip_days event."""
    return tripdays.mins(b) - tripdays.mins(a)


def _next_saturday(today: date) -> date:
    """The Test B pair is for "a Saturday" (D105): the coming one, or today if it is Saturday. It sets the sunset."""
    return today + timedelta(days=(5 - today.weekday()) % 7)


def _plain(description: str) -> str:
    """19 Oct review: in London "transfer" means changing lines, so the card says what it means; 20 Oct (round 2):
    "Up to 30 min between stops" reads faster. The design file keeps "longest transfer N min", which features.py reads."""
    return re.sub(r"longest transfer (\d+) min", r"up to \1 min between stops", description)


HERE_NAMES = {"where you are"}   # what the apps call the person's own position (AppModel: "where you are")


def kept_stops(stops: list[dict], *, drop_start_pin: bool = False, hide: str | None = None,
               shown_as: str = "your stay") -> list[dict]:
    """The copy of a plan's stops that is kept in the database (audit SEC-06). What the person is sent is unchanged.

    - `drop_start_pin`: the day started from the person's own position ("Start from where I am"), which the app and
      the privacy notice say is "sent once, rounded to about 100 metres ... and it isn't kept". Lunch near the start
      (and the person's own time placed at the start) carried that point as its map pin, so it was kept. Not now.
    - `hide`: the name of the person's stay, which the notice says is never kept ("its location, never its name").
      The first stop's "from …" and "Lunch near …" carried it. The kept copy says `shown_as` instead."""
    def clean(v):
        if isinstance(v, str):
            return v.replace(hide, shown_as) if hide else v
        if isinstance(v, list):
            return [clean(x) for x in v]
        if isinstance(v, dict):
            return {k: clean(x) for k, x in v.items()}
        return v

    out = []
    for st in stops:
        st = clean(st) if hide else dict(st)
        if drop_start_pin and str(st.get("moment_id", "")).endswith("@start"):
            st["pin"] = None
        out.append(st)
    return out


# m276 (audit, 16 Nov): each stop's prediction before the visit (the model's utility, `predicted`) is kept with the
# stored plan, so ratings can be checked against what was predicted (evaluation.py). The m260 framework assumed it was
# kept; it wasn't. It's the person's own derived score, kept beside the score terms (`why`) the plan already holds,
# and never sent to the app (Abram, m224: no raw model scores).
PRIVATE_STOP_KEYS = ("predicted", "predicted_place", "predicted_level")   # m401: and its place part, their rating level


def public(stops: list[dict]) -> list[dict]:
    """A plan's stops as the app is sent them: without the prediction kept for the evaluation."""
    return [{k: v for k, v in st.items() if k not in PRIVATE_STOP_KEYS} for st in stops]


def _finite(v):
    """A value JSON can carry: a number that isn't one (an infinity, a NaN) becomes null, at any depth. One such
    number in one row used to make the whole admin export fail (audit SEC-04)."""
    if isinstance(v, float):
        return v if v == v and v not in (float("inf"), float("-inf")) else None
    if isinstance(v, dict):
        return {k: _finite(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_finite(x) for x in v]
    return v


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = db.make_engine(settings.database_url)
        app.state.engine = engine
        app.state.Session = db.make_sessionmaker(engine)
        app.state.pop = load_population(settings.data_dir / "priors.yaml")
        with open(settings.data_dir / "onboarding.yaml", encoding="utf-8") as f:
            app.state.onboarding = yaml.safe_load(f)
        rows = list(csv.DictReader(open(settings.data_dir / "conjoint_design.csv", encoding="utf-8")))
        tasks: dict[int, dict] = {}
        for r in rows:
            tasks.setdefault(int(r["task"]), {})[r["plan"]] = r
        app.state.tasks = tasks
        # the 16 locked swipe places (D107): their tags for the δ update, and the cards at each place for planning
        app.state.swipe_items = dayplan.load_swipe_items(settings.data_dir / "swipe_items.yaml")
        app.state.swipe_cards = dayplan.load_swipe_cards(settings.data_dir / "swipe_items.yaml")
        # m326 (the London gate, G4): each swipe place's kind, and each card's kind (the catalogue's type), so a place
        # the person didn't enjoy also keeps out places of the same kind (unless they loved or were fine with one)
        app.state.swipe_types = dayplan.load_swipe_types(settings.data_dir / "swipe_items.yaml")
        app.state.card_kinds = dayplan.load_card_kinds(settings.data_dir / "catalogue" / "london.yaml")
        app.state.swipe_phrases = dayplan.load_swipe_phrases(settings.data_dir / "swipe_items.yaml")   # D117
        app.state.app_items = dayplan.load_app_items(settings.data_dir / "swipe_items.yaml")   # before the plan (D112)
        app.state.app_items_later = dayplan.load_app_items(settings.data_dir / "swipe_items.yaml", later=True)
        app.state.example_day = None   # built on first request, then kept (D112)
        app.state.popularity = load_popularity(settings.data_dir / "popularity.yaml")   # the nudge's table (D113)
        app.state.categories = load_categories(settings.data_dir / "categories.yaml")   # visitors' cards (D116)
        asp = settings.data_dir / "aspiration.yaml"
        app.state.amap = load_aspiration(asp) if asp.exists() else None
        app.state.estimate = LondonEstimate()     # the Test B pair keeps the estimate it was designed with (D105)
        app.state.travel = app.state.estimate
        app.state.forecast = Forecast(settings.met_office_key)   # Stage 1: the Met Office forecast (weather.py)
        codes = settings.data_dir / "tester_codes.yaml"
        with open(codes if codes.exists() else DATA_DIR / "tester_codes.yaml", encoding="utf-8") as f:
            app.state.tester_codes = (yaml.safe_load(f) or {}).get("codes") or {}   # Build 2
        places = settings.data_dir / "airports.yaml"
        airports, dests = trips.load_places(places if places.exists() else DATA_DIR / "airports.yaml")
        app.state.destinations = load_destinations(settings.data_dir / "destinations.yaml")   # WS1 registry
        app.state.trips = trips.TripSearch(airports, dests, duffel_token=settings.duffel_token,   # D120
                                           liteapi_key=settings.liteapi_key)
        app.state.rates = fx.EcbRates() if settings.fx_rates_live else None   # m218: off by default
        arr = settings.data_dir / "arrivals.yaml"
        app.state.arrivals = tripdays.load_arrivals(arr if arr.exists() else DATA_DIR / "arrivals.yaml")   # D122
        with app.state.Session() as s:   # D116: sync the card files on every start, so a deploy brings new cards
            _reload_moments(s, settings)
            _purge_contacts(s)           # D118: safety contacts never outlive CONTACT_DAYS
            cards = [m for m in moments_by_id(s).values() if m.plannable()]
            person_model_state(s)        # m401: which cards are one place, and the average card (experiments only)
        if settings.tfl_app_key:         # Stage 1: TfL's journey times, the table filled in the background (tfl.py)
            tr = TflTravel(settings.tfl_app_key, store=TravelStore(app.state.Session))
            start = Point(lat=EXAMPLE_DAY["start"][0], lon=EXAMPLE_DAY["start"][1])
            pairs = tr.pairs([(a.end(), b.start()) for a in cards for b in cards if a is not b]
                             + [(start, b.start()) for b in cards])
            tr.fill_in_background(pairs, next_weekday_1pm(datetime.now(ZoneInfo("Europe/London")).date()))
            app.state.travel = tr
        yield
        if isinstance(app.state.travel, TflTravel):
            app.state.travel.stop()
        engine.dispose()

    # audit SEC-07: /docs, /redoc and /openapi.json listed every route, the admin ones included, to anyone. They are
    # for development: set BRAIN_API_DOCS=1 to have them (never in Render)
    docs = settings.api_docs
    app = FastAPI(title="Brain: moment planner API", version="0.1.0", lifespan=lifespan,
                  docs_url="/docs" if docs else None, redoc_url="/redoc" if docs else None,
                  openapi_url="/openapi.json" if docs else None)
    app.state.settings = settings
    app.state.oidc = GithubOIDC()   # Stage 1: lets the nightly backup job in without a shared secret (ghoidc.py)
    # Stage 1: the request log (no personal data), rate limits and error alerts (ops.py)
    ops.configure_logging()
    app.state.limiter = ops.Limiter()
    app.state.alerts = ops.Alerts(settings.ops_webhook_url or settings.alert_webhook_url)
    ops.install(app)

    # ---- dependencies -------------------------------------------------------------
    def session():
        with app.state.Session() as s:
            yield s

    def pop() -> PopulationModel:
        return app.state.pop

    def current_user(authorization: str = Header(default=""), s: Session = Depends(session)) -> db.User:
        token = authorization.removeprefix("Bearer ").strip()
        user = s.scalar(select(db.User).where(db.User.token_hash == _hash(token))) if token else None
        if user is None:
            raise HTTPException(401, "unknown install token")
        return user

    def admin(authorization: str = Header(default="")) -> None:
        token = authorization.removeprefix("Bearer ").strip()
        if not settings.admin_token or not secrets.compare_digest(token, settings.admin_token):
            raise HTTPException(403, "admin only")

    # ---- helpers ------------------------------------------------------------------
    def moments_by_id(s: Session) -> dict[str, Moment]:
        return {r.id: Moment.model_validate(r.record) for r in s.scalars(select(db.MomentRow))}

    def person_model_state(s: Session) -> None:
        """m401 (experiments `loved_value`, `level_free`): the cards that are one place, and the ready catalogue's
        mean of each tag. Rebuilt whenever the cards are (start-up, the admin reload)."""
        cards = list(moments_by_id(s).values())
        app.state.place_keys = preference.place_keys(app.state.swipe_cards, cards)
        app.state.tag_means = preference.tag_means(app.state.pop, cards)

    def posterior(user: db.User, p: PopulationModel) -> DeltaPosterior:
        if user.delta and user.population_version == p.version:
            return DeltaPosterior.from_json(user.delta)
        return prior_only(p.delta_prior_sd)

    def person_fields(user: db.User) -> frozenset[str]:
        """The inspiring fields the person picked (D77), as aspiration.yaml codes."""
        return frozenset(f for f in (user.profile or {}).get("fields", []) if f != NONE)

    def corrected(user: db.User) -> set[str]:
        """D117: the "So far" items the person marked "not right"; those answers stop counting."""
        return {c.item for c in user.corrections}

    def refit(s: Session, user: db.User, p: PopulationModel) -> DeltaPosterior:
        """Rebuild δ_person from everything this person has told us (swipes, choices, ratings)."""
        post = update_person(p, observations(s, user, p))
        if not (np.all(np.isfinite(post.mean)) and np.all(np.isfinite(post.precision))):
            # audit (Postgres in CI): a non-number can't be stored in a JSON column there, and would fail the person's
            # request. Keep their last good fit and say so in the log (the error kind only, nothing about them).
            ops.errors.warning("a person's fit gave a non-finite result; their previous fit is kept")
            return posterior(user, p)
        user.delta, user.population_version = post.to_json(), p.version
        return post

    def observations(s: Session, user: db.User, p: PopulationModel) -> list:
        return [t.obs for t in observations_tagged(s, user, p)]

    def observations_tagged(s: Session, user: db.User, p: PopulationModel) -> list[preference.Tagged]:
        """Everything this person has told us, as the fit reads it, each answer with the place it is about (m401: the
        person × place experiments need that; `observations` is the same list without it, in the same order)."""
        ms = moments_by_id(s)
        amap, fields = app.state.amap, person_fields(user)
        fixed = corrected(user)
        key_of = app.state.place_keys[0]
        obs: list[preference.Tagged] = []
        for sw in user.swipes:
            if f"place:{sw.item}" in fixed:
                continue
            m = app.state.swipe_items.get(sw.item)
            asp = amap.match(m, fields) if (amap and m is not None) else 0.0
            if m is not None and (o := swipe_observation(p, m, sw.reaction, asp)):
                obs.append(preference.Tagged(o, f"item:{sw.item}", about_place=True))
        for ch in user.choices:
            t = app.state.tasks.get(ch.task)
            if t and ch.choice in ("A", "B"):   # "N", no preference (D110), carries no A/B information
                obs.append(preference.Tagged(conjoint_observation(
                    p, summary.choice_features(t["A"], fixed), summary.choice_features(t["B"], fixed),
                    chose_a=ch.choice == "A")))
        cats = app.state.categories
        for a in user.categories:                              # D116: visitors' category cards, like place swipes
            if f"kind:{a.key}" in fixed:
                continue
            if cats and a.key in cats.items and (o := category_observation(p, cats.items[a.key], a.reaction, a.want)):
                obs.append(preference.Tagged(o, about_place=True))   # a kind of place, not one place
        for f in (user.profile or {}).get("why_travel", []):   # D115: feelings on screen 5, as stated choices
            if (o := reasons.feeling_observation(p, f)):
                obs.append(preference.Tagged(o))
        for key in ("company", "activity"):   # D127: "Improve future plans", used rather than only kept
            if (o := reasons.about_you_observation(p, key, (user.profile or {}).get(key))):
                obs.append(preference.Tagged(o))
        for r in user.ratings:
            if r.moment_id in ms:
                m = ms[r.moment_id]
                obs.append(preference.Tagged(
                    rating_observation(p, m, r.rating, Conditions(r.temp_c, r.rain_prob), r.travel_min,
                                       amap.match(m, fields) if amap else 0.0),
                    key_of.get(m.id, f"card:{m.id}"), about_place=True, rating=True))
        return obs

    def person_fit(s: Session, user: db.User, p: PopulationModel, feelings: list[str] | None, *,
                   places: bool, level: bool) -> preference.PersonFit:
        """m401 (experiments `loved_value`, `level_free`): this person's weights fitted together with a place effect
        for each place they answered about, and/or read against the average card. A request's own feelings count as
        they do for its usual fit. Kept for the request (a trip plans many days from one fit); never stored."""
        mine = set((user.profile or {}).get("why_travel", []))
        extra = tuple(f for f in dict.fromkeys(feelings or ()) if f not in mine and f in reasons.FEELINGS)
        cache = s.info.setdefault("person_fit", {})
        key = (user.id, extra, places, level)
        if key not in cache:
            tagged = observations_tagged(s, user, p) + [
                preference.Tagged(o) for f in extra if (o := reasons.feeling_observation(p, f))]
            cache[key] = preference.fit_person(p, tagged, place_share=preference.PLACE_SHARE if places else None,
                                               centre=app.state.tag_means if level else None)
        return cache[key]

    def card(m: Moment) -> dict:
        start = m.start()
        return {
            "id": m.id, "title": m.title, "status": m.status, "place": m.place.model_dump(),
            "approach": {"from": m.approach.from_, "path": m.approach.path, "step_free": m.approach.step_free,
                         "start_point": start.model_dump() if start else None},
            "what_happens": m.experience.what_happens, "best_time": m.best_time.model_dump(),
            "cost_gbp": m.cost_gbp, "shot_card": m.shot_card.model_dump() if m.shot_card else None,
            "plannable": m.plannable(),
        }

    def plan_out(plan: db.Plan) -> dict:
        return {"id": plan.id, "kind": plan.kind, "label": plan.label, "date": plan.date, "intent": plan.intent,
                "stops": public(plan.stops), "value": plan.value, "status": plan.status,
                "fit_rating": plan.fit_rating, "created_at": plan.created_at.isoformat()}

    # ---- public -------------------------------------------------------------------
    @app.get("/v1/health")
    def health():
        # D120: which flight and stay source is live ("sample", "duffel_test", "liteapi_sandbox"…), so a key put into
        # Render can be checked without anyone seeing it
        ts = app.state.trips
        tr = app.state.travel
        return {"ok": True, "population_version": app.state.pop.version,
                "flights": ts.flight_source, "stays": ts.stay_source,
                # Stage 1: whether the TfL and Met Office keys were found and work (never the keys)
                "travel": tr.status if isinstance(tr, TflTravel) else "estimate",
                "weather": app.state.forecast.status,
                # m196: the commit this server runs (Render sets RENDER_GIT_COMMIT), to record the friends' round's
                # fixed version and check it stays the same; None when run elsewhere
                "version": (os.environ.get("RENDER_GIT_COMMIT") or "")[:7] or None}

    @app.get("/privacy", response_class=HTMLResponse)
    def privacy():
        """The app's privacy notice (D109), linked from the app and from TestFlight."""
        return HTMLResponse((settings.data_dir / "privacy_app.html").read_text(encoding="utf-8"))

    @app.post("/v1/installs", response_model=InstallOut, status_code=201)
    def register(body: InstallIn, s: Session = Depends(session)):
        if not body.consent.research:
            raise HTTPException(400, "consent is needed to take part")
        token = secrets.token_urlsafe(32)
        channel, src = body.channel, body.src
        code = _tester_code(body.code)
        if code:   # Build 2: a known code sets the channel; any code becomes the source unless a share link set it
            channel = app.state.tester_codes.get(code, {}).get("channel", channel)
            if not (src or "").startswith("ref:"):   # the share funnel matches "ref:<code>" exactly (D114)
                src = f"code:{code}"
        user = db.User(id=str(uuid.uuid4()), token_hash=_hash(token), channel=channel, src=src,
                       consent_version=body.consent.version, consent_ai=body.consent.ai_processing, profile={})
        s.add(user)
        if code:
            s.add(db.Event(user_id=user.id, name="tester_code", props={"code": code}))
        if body.platform:   # D125: so Android testers can be told apart in the results
            s.add(db.Event(user_id=user.id, name="install_platform", props={"platform": body.platform}))
        s.commit()
        return InstallOut(user_id=user.id, token=token, channel=channel)

    @app.get("/v1/onboarding")
    def onboarding(user: db.User = Depends(current_user), s: Session = Depends(session)):
        ms = moments_by_id(s)
        tasks = [{"task": k, "A": _plain(v["A"]["description"]), "B": _plain(v["B"]["description"]),
                  "levels": summary.task_levels(v)}   # D117: for "So far you've picked … every time"
                 for k, v in sorted(app.state.tasks.items())]
        amap = app.state.amap
        fields = None if amap is None else {
            "question": amap.question, "note": amap.note,
            "options": [{"key": f.code, "label": f.label} for f in amap.fields.values()]}
        example = ms.get(EXAMPLE_SHOT_CARD)
        conj = app.state.onboarding.get("conjoint") or {}
        upfront = conj.get("upfront") or [t["task"] for t in tasks]
        later = conj.get("later") or []
        by_task = {t["task"]: t for t in tasks}
        place = lambda n: {"item": n, "name": app.state.swipe_cards[n][0],
                           "reactions": summary.place_reactions(app.state.swipe_phrases.get(n)),   # D117
                           # D119: the cards at the same place; the app shows the first one's photo it has
                           "photo_ids": app.state.swipe_cards[n][1]}
        cats = app.state.categories
        kinds = [] if cats is None else [
            {"key": c.key, "title": c.title, "line": c.line, "example_id": c.example,
             "example_title": ms[c.example].display_title() if c.example in ms else None,
             "reactions": {**summary.place_reactions(c.phrase),                                  # D117
                           "want_yes": f"Noted: you'd like to try {c.phrase}."}}
            for c in cats.items.values()]
        mode = app.state.onboarding.get("places_mode", "named")
        return {**app.state.onboarding,
                # m220: "kinds" gives everyone the category cards (after the friends' round); else visitors only
                "places_mode": mode if mode in ("named", "kinds") else "named",
                # D116: visitors from abroad get kinds of place instead of the London places
                "category_cards": kinds,
                "categories": None if cats is None else {"prompt": cats.prompt, "note": cats.note,
                                                          "want_prompt": cats.want_prompt},
                # D112: asked before the first plan, and the rest in "Improve future plans"
                "swipe_places": [place(n) for n in app.state.app_items],
                "swipe_places_later": [place(n) for n in app.state.app_items_later],
                "conjoint_tasks": [by_task[k] for k in upfront if k in by_task],
                "conjoint_words": summary.tendency_words(),   # D117
                "conjoint_tasks_later": [by_task[k] for k in later if k in by_task],
                "fields": fields,
                "example_shot_card": card(example) if example and example.shot_card else None}

    @app.post("/v1/me/swipes", status_code=204)
    def post_swipes(body: SwipesIn, user: db.User = Depends(current_user), s: Session = Depends(session),
                    p: PopulationModel = Depends(pop)):
        # audit SEC-02: the last answer for a place wins inside one request too (the same place sent 50,000 times
        # in one request used to make 50,000 rows)
        for it in {it.item: it for it in body.items}.values():
            if it.item not in app.state.swipe_items:
                raise HTTPException(422, f"unknown swipe place {it.item}")
            # m176: one answer per place; answering again (onboarding's Back) replaces it, so it isn't counted twice
            for old in [sw for sw in user.swipes if sw.item == it.item]:
                s.delete(old)
            s.add(db.Swipe(user_id=user.id, item=it.item, reaction=it.reaction))
        s.flush()
        s.refresh(user)
        refit(s, user, p)
        s.commit()
        return Response(status_code=204)

    @app.post("/v1/me/categories", status_code=204)
    def post_categories(body: CategoriesIn, user: db.User = Depends(current_user), s: Session = Depends(session),
                        p: PopulationModel = Depends(pop)):
        """D116: a visitor's answers to the category cards."""
        cats = app.state.categories
        for it in {it.key: it for it in body.items}.values():   # the last answer for a kind wins (as for swipes)
            if cats is None or it.key not in cats.items:
                raise HTTPException(422, f"unknown category {it.key}")
            for old in [a for a in user.categories if a.key == it.key]:   # m176: one answer per kind of place
                s.delete(old)
            s.add(db.CategoryAnswer(user_id=user.id, key=it.key, reaction=it.reaction,
                                    want=it.want if it.reaction == "never_tried" else None))
        s.flush()
        s.refresh(user)
        refit(s, user, p)
        s.commit()
        return Response(status_code=204)

    @app.post("/v1/me/conjoint", status_code=204)
    def post_choices(body: ChoicesIn, user: db.User = Depends(current_user), s: Session = Depends(session),
                     p: PopulationModel = Depends(pop)):
        for it in {it.task: it for it in body.items}.values():   # the last choice for a task wins (as for swipes)
            if it.task not in app.state.tasks:
                raise HTTPException(422, f"unknown task {it.task}")
            for old in [c for c in user.choices if c.task == it.task]:   # m176: one choice per made-up day
                s.delete(old)
            s.add(db.ConjointChoice(user_id=user.id, task=it.task, choice=it.choice))
        s.flush()
        s.refresh(user)
        refit(s, user, p)
        s.commit()
        return Response(status_code=204)

    @app.post("/v1/me/answers", status_code=204)
    def post_answers(body: AnswersIn, user: db.User = Depends(current_user), s: Session = Depends(session)):
        for it in {it.question: it for it in body.items}.values():
            for old in [a for a in user.answers if a.question == it.question]:   # journey round 2: one per question
                s.delete(old)
            s.add(db.Answer(user_id=user.id, question=it.question, text=it.text, input_mode=it.input_mode))
        s.commit()
        return Response(status_code=204)

    @app.put("/v1/me/profile", status_code=204)
    def put_profile(body: ProfileIn, user: db.User = Depends(current_user), s: Session = Depends(session),
                    p: PopulationModel = Depends(pop)):
        amap = app.state.amap
        if amap is not None and (bad := [f for f in body.fields if f not in amap.fields]):
            raise HTTPException(422, f"unknown fields {bad}")
        new = body.model_dump(exclude_none=True, exclude={"foods_avoided"})   # m223: never stored (schemas.py)
        if body.foods_avoided is not None:   # m251, m257: an old app sent the retired field. Only an aggregate count
            app.state.retired_food_saves = getattr(app.state, "retired_food_saves", 0) + 1   # is kept: no log line,
            # no user, no value (Abram, m252: "Prefer an aggregate counter or privacy-preserving metric")
        for key in ("based", "home_city", "previews"):   # D116: a later save without them keeps them (the Test B
            # cohort); m320: and the previews this install opened with a code
            if key not in new and key in (user.profile or {}):
                new[key] = user.profile[key]
        user.profile = new
        refit(s, user, p)   # the inspiring fields change the swipes' aspiration term (D77)
        s.commit()
        return Response(status_code=204)

    def learned(user: db.User) -> list[dict]:
        """D117: "So far, I've learned…", from the person's own answers only (brain.summary)."""
        latest = {}
        for sw in sorted(user.swipes, key=lambda r: r.id):
            latest[sw.item] = sw.reaction
        kinds = {}
        for a in sorted(user.categories, key=lambda r: r.id):
            kinds[a.key] = (a.key, a.reaction, a.want)
        choices = {}
        for ch in sorted(user.choices, key=lambda r: r.id):
            choices[ch.task] = ch.choice
        cats = app.state.categories.items if app.state.categories else {}
        return summary.items(
            feelings=[f for f in (user.profile or {}).get("why_travel", []) if f in reasons.FEELINGS],
            swipes=list(latest.items()),
            places={n: (name, app.state.swipe_phrases.get(n)) for n, (name, _) in app.state.swipe_cards.items()},
            kinds=list(kinds.values()), phrases={k: c.phrase for k, c in cats.items()},
            choices=choices, tasks=app.state.tasks, corrected=corrected(user))

    @app.get("/v1/me/summary")
    def get_summary(user: db.User = Depends(current_user)):
        """D117: shown before the first plan, with "Looks right" and "Change something". No scores."""
        text = app.state.onboarding.get("summary") or {}
        return {**text, "items": learned(user)}

    # ---- m320: development destinations shown read-only to installs that typed the preview's code ----------------

    def _previews(user: db.User) -> list[preview.Preview]:
        have = set((user.profile or {}).get("previews", []))
        return [pv for k, pv in preview.load_previews().items() if k in have]

    @app.get("/v1/me/previews")
    def get_previews(user: db.User = Depends(current_user)):
        return {"previews": [preview.info(pv) for pv in _previews(user)]}

    @app.post("/v1/me/previews")
    def post_preview(body: PreviewCodeIn, user: db.User = Depends(current_user), s: Session = Depends(session)):
        """The code typed on the You screen. A code that opens nothing says so, and nothing is stored."""
        pv = preview.by_code(_tester_code(body.code))
        if pv is None:
            raise HTTPException(404, "That code doesn't open a preview.")
        prof = dict(user.profile or {})
        if pv.key not in prof.get("previews", []):
            prof["previews"] = [*prof.get("previews", []), pv.key]
            user.profile = prof
            s.add(db.Event(user_id=user.id, name="preview_opened", props={"preview": pv.key}))
            s.commit()
        return {"previews": [preview.info(x) for x in _previews(user)]}

    @app.get("/v1/me/previews/{key}")
    def get_preview(key: str, user: db.User = Depends(current_user)):
        pv = next((x for x in _previews(user) if x.key == key), None)
        if pv is None:
            raise HTTPException(404, "That preview isn't open on this phone.")
        return preview.content(pv)

    @app.post("/v1/me/corrections", status_code=204)
    def post_corrections(body: CorrectionsIn, user: db.User = Depends(current_user), s: Session = Depends(session),
                         p: PopulationModel = Depends(pop)):
        """D117: items marked "not right". Each is stored with the words the person saw, and its answer stops counting:
        a feeling leaves the profile; a place, a kind or a this-or-that attribute is left out of the fit."""
        shown = {it["id"]: it["text"] for it in learned(user)}
        unknown = [i for i in body.items if i not in shown]
        if unknown:
            raise HTTPException(422, f"not on the list: {unknown}")
        for item in dict.fromkeys(body.items):
            s.add(db.Correction(user_id=user.id, item=item, text=shown[item]))
            if item.startswith("feeling:"):
                prof = dict(user.profile or {})
                prof["why_travel"] = [f for f in prof.get("why_travel", []) if f != item.split(":", 1)[1]]
                user.profile = prof
        s.flush()
        s.refresh(user)
        refit(s, user, p)
        s.commit()
        return Response(status_code=204)

    @app.get("/v1/me/weights")
    def weights(user: db.User = Depends(current_user), p: PopulationModel = Depends(pop)):
        post = posterior(user, p)
        return {"n_observations": post.n_obs, "population_version": p.version,
                "weights": [w.__dict__ for w in named_weights(p, post)]}

    @app.get("/v1/moments")
    def list_moments(plannable_only: bool = False, _: db.User = Depends(current_user),
                     s: Session = Depends(session)):
        return [card(m) for m in moments_by_id(s).values() if m.plannable() or not plannable_only]

    @app.get("/v1/moments/{moment_id}")
    def get_moment(moment_id: str, _: db.User = Depends(current_user), s: Session = Depends(session)):
        row = s.get(db.MomentRow, moment_id)
        if row is None:
            raise HTTPException(404, "no such moment")
        return card(Moment.model_validate(row.record))

    def today_is() -> date:
        """m400: "today" for a trip: London's date, or the evaluation clock when one is set (`settings.today`, never
        in production), so a pinned benchmark trip plans the same on any later day. The two places that read the
        server's own date (the place facts' "still current" checks) keep reading it when no clock is set."""
        return settings.today or datetime.now(ZoneInfo("Europe/London")).date()

    def place_knowledge(day_iso: str | None = None) -> match_engine.Knowledge:
        """m369: the place records and kinds both the planner and the engine judge similarity with. A swipe place
        with no card counts by its own kind ("swipe:N")."""
        if getattr(app.state, "place_records", None) is None:   # m366: the place records (brain/data/places)
            app.state.place_records = load_places(settings.data_dir / "places")
        kinds = {**app.state.card_kinds,
                 **{f"swipe:{i}": t[0] for i, t in app.state.swipe_types.items() if t}}
        return match_engine.Knowledge.build(app.state.place_records, kinds,
                                            day_iso or (settings.today or date.today()).isoformat())

    def explicit_kinds(user: db.User) -> list[str]:
        """m369: kinds the person said aren't for them: a visitor's "Not for me" on a kinds-of-places card, or "no"
        to trying a kind they've never tried. The only category-level dislike ODYS has; it keeps the whole kind out."""
        fixed = corrected(user)
        cats = app.state.categories.items if app.state.categories else {}
        return sorted({k for a in user.categories if f"kind:{a.key}" not in fixed and a.key in cats
                       and (a.reaction == "didnt_enjoy" or (a.reaction == "never_tried" and a.want == "no"))
                       for k in cats[a.key].kinds})

    def loved_cards_of(user: db.User) -> set[str]:
        """m387: the cards at the places the person said they loved (answers marked "not right" left out, D117)."""
        fixed = corrected(user)
        return {cid for sw in user.swipes if sw.reaction == "loved" and f"place:{sw.item}" not in fixed
                and sw.item in app.state.swipe_cards for cid in app.state.swipe_cards[sw.item][1]}

    def personal_day(s: Session, user: db.User, p: PopulationModel, brief: dayplan.Brief, ready: list[Moment], *,
                     must_do: str | None = None, familiar: bool = True, keep: list[str] = (), exclude: list[str] = (),
                     blind: bool = False, end_window: tuple[int, int] | None = None,
                     post: DeltaPosterior | None = None, feelings: list[str] | None = None,
                     fallback: bool = True, travel=None,
                     children: tuple[int, ...] | None = None,
                     geo_penalty: dict[str, float] | None = None) -> tuple[dayplan.DayPlan, list[dict], dict]:
        """The person's plan as the app shows it: (the solver's plan, the app's stops, the plan's header fields).
        Used by "plan a day" and by the Test B pair (Build 2). `travel`: the times to plan with (a TfL day view, or
        the estimate for the Test B pair); by default the app's."""
        travel = travel or app.state.travel
        by_id = {m.id: m for m in ready}
        cards_at = app.state.swipe_cards
        fixed = corrected(user)   # D117: answers marked "not right" on "So far" don't count
        swipes = [sw for sw in user.swipes if f"place:{sw.item}" not in fixed]
        kinds = [a for a in user.categories if f"kind:{a.key}" not in fixed]
        loved = [cards_at[sw.item] for sw in swipes if sw.reaction == "loved" and sw.item in cards_at]
        disliked = [cards_at[sw.item] for sw in swipes if sw.reaction == "didnt_enjoy" and sw.item in cards_at]
        disliked += dayplan.kept_out(ready, [(sw.item, sw.reaction) for sw in swipes], app.state.swipe_types,
                                     app.state.card_kinds, (user.profile or {}).get("company"),
                                     (user.profile or {}).get("activity"), children,   # m358: the trip's children
                                     explicit_kinds=explicit_kinds(user))
        # m369: a place like one they didn't enjoy loses a little; the whole kind is never banned for one place
        penalty = dayplan.similar_penalties(ready, [(sw.item, sw.reaction) for sw in swipes], cards_at,
                                            place_knowledge(brief.date))
        if geo_penalty:   # m376 (the anchor_soft experiment): distance from the day's loved anchor costs a little
            penalty = {k: penalty.get(k, 0.0) + geo_penalty.get(k, 0.0) for k in set(penalty) | set(geo_penalty)}
        post = post or posterior(user, p)
        place, level, rating_level = None, 0.0, 0.0
        if not blind and (brief.loved_value or brief.level_free):
            # m396, m401 (experiments): their weights fitted together with each answered place's own effect, and/or
            # read against the average card. Replaces `post` for this plan only; the stored fit is untouched.
            fit = person_fit(s, user, p, feelings, places=brief.loved_value, level=brief.level_free)
            post, place, level = fit.posterior, fit.cards(app.state.place_keys[1]), fit.level
            rating_level = fit.rating_level

        def run(keep: set[str], exclude: set[str]):
            return dayplan.personal_plan(
                p, post, ready, brief, travel, must_do=must_do, amap=app.state.amap,
                fields=person_fields(user), end_window=end_window, loved=loved, disliked=disliked, familiar=familiar,
                keep=keep, exclude=exclude,
                popularity=app.state.popularity.shares if app.state.popularity else None, penalty=penalty,
                place=place, level=level, rating_level=rating_level)

        failed = lambda pl: pl.status != "ok" or not pl.stops

        def solve():
            plan, stops, _, notes = run(set(keep), set(exclude))
            if keep and failed(plan):      # a swap that can't keep the rest: replan the day without the old stop
                plan, stops, _, notes = run(set(), set(exclude))
            if exclude and fallback and failed(plan):   # "Regenerate" with nothing new left (D112): the best day again
                plan, stops, _, notes = run(set(), set())
            return plan, stops, notes

        plan, stops, notes = solve()
        # Stage 1: the chosen Tube and bus legs, asked of TfL for that day; if one is well off, plan once more
        if hasattr(travel, "check") and travel.check():
            plan, stops, notes = solve()
        # m217: the day's money. Fares count towards the budget too, and lunch stays in it unless the person left food
        # out. If the finished day goes over: plan once more with the fares set aside first; if it's still over, step
        # down to a cheaper lunch (usual, cheaper, bring lunch) and plan again. Keep the cheapest day found. Lunch is
        # never dropped to make a day fit, and never for the blind Test B pair.
        money = None
        if not blind and brief.budget_gbp is not None:
            full = brief.budget_gbp
            expected = brief.lunch and dayplan.spans_lunch(dayplan.parse_hhmm(brief.start_time),
                                                           dayplan.parse_hhmm(brief.end_time))
            lunch = daybudget.lunch_of(brief.lunch_gbp) if brief.food_in_budget else daybudget.LUNCHES[0]
            block = lambda sts, ln: daybudget.block(full, sts, ln, food_in_budget=brief.food_in_budget,
                                                    lunch_expected=expected)
            # a day that kept its lunch always beats one that lost it; then one within budget; then the cheaper
            rank = lambda b, sts: (not expected or any(st.get("lunch") for st in sts), b["status"] != "over",
                                   -b["total_gbp"])
            best = (block(stops, lunch), plan, stops, notes, lunch)
            fares_tried = False
            for _ in range(5):   # at most: fares, a cheaper lunch, fares again, bring lunch, fares again
                if best[0]["status"] != "over":
                    break
                fares = dayplan.transport_gbp(best[2])
                keeps_lunch = not expected or not brief.food_in_budget or full - fares >= lunch.gbp
                if fares > 0 and not fares_tried and keeps_lunch:
                    brief, fares_tried = replace(brief, budget_gbp=max(0.0, full - fares)), True
                elif expected and brief.food_in_budget and (cheaper := daybudget.next_lunch(lunch)) is not None:
                    lunch, fares_tried = cheaper, False
                    brief = replace(brief, budget_gbp=full, lunch_gbp=lunch.gbp)
                else:
                    break
                p2, s2, n2 = solve()
                b2 = block(s2, lunch)
                if p2.stops and rank(b2, s2) > rank(best[0], best[2]):
                    best = (b2, p2, s2, n2, lunch)
            _, plan, stops, notes, lunch = best
            brief = replace(brief, budget_gbp=full, lunch_gbp=lunch.gbp if brief.food_in_budget else 0.0)
            money = lambda sts: block(sts, lunch)
        out = [dayplan.app_stop(st, dayplan.stop_point(pst.moment_id, by_id, brief))
               for pst, st in zip(plan.stops, stops)]
        if not blind:
            dayplan.say_no_dinner(out, brief)   # m334: never a missing dinner left unsaid
            dayplan.say_estimates(out)          # m343: estimates said as estimates
        for st, inner in zip(out, stops):   # m276: kept with the stored plan for the evaluation, never sent
            st["predicted"] = inner.get("predicted")
            for k in ("predicted_place", "predicted_level"):   # m401: only when their experiment made one
                if inner.get(k) is not None:
                    st[k] = inner[k]
        # D115: "why we picked this for you", from the person's own answers; never in the blind comparison
        ms = moments_by_id(s)
        if feelings is None:
            feelings = [f for f in (user.profile or {}).get("why_travel", []) if f in reasons.FEELINGS]
        loved_places = [(*cards_at[sw.item], app.state.swipe_items[sw.item]) for sw in swipes
                        if sw.reaction == "loved" and sw.item in cards_at and sw.item in app.state.swipe_items]
        rated = [(ms[r.moment_id], r.rating) for r in user.ratings if r.moment_id in ms]
        cats = app.state.categories.items if app.state.categories else {}
        loved_kinds = [(cats[a.key].phrase, cats[a.key].moment) for a in kinds
                       if a.reaction == "loved" and a.key in cats]
        wanted = [(cats[a.key].phrase, cats[a.key].moment) for a in kinds
                  if a.reaction == "never_tried" and a.want == "yes" and a.key in cats]
        n_choices = sum(ch.choice in ("A", "B") for ch in user.choices)
        amap, fields = app.state.amap, person_fields(user)
        taken: set[str] = set()   # m187: what earlier stops said, so the day's reasons don't repeat
        budget_block = money(stops) if money else None
        # m219: where the travel times come from (TfL's for the day where it has the pair, else the estimate)
        legs_from = "TfL journey times where known, else a distance estimate" if hasattr(travel, "check") else \
            "a distance estimate"
        taste = {n for n in p.names if p.spec(n).group in ("place", "moment", "person")}   # m230: tastes only
        for st, inner in zip(out, stops):
            if not blind and not st.get("mine"):   # m219: why this stop, from the planner's own inputs
                card_m = by_id.get(st["moment_id"].split("#")[0]) if st["rateable"] else None
                u = inner.get("predicted")
                prob = explain.p_good(p.scales["rating"], p.cutpoints["rating"][1], u) if u is not None else None
                # m363 (work package D): "it has what you like" names only features that define this stop (tag 2),
                # and the interest it serves by name, not "one of your interests"
                defining = {n for n in taste if n not in match_engine.TAG_NAMES or
                            (card_m is not None and int(card_m.tag(n) or 0) >= reasons.LINK_MIN)}
                interest = amap.labels(amap.fields_of(card_m) & fields) if (amap and card_m) else []
                labels = {**dayplan.APP_LABELS,
                          **({"aspiration_match": f"your interest in {interest[0].lower()}"} if interest else {})}
                st["explain"] = explain.stop(inner, p=prob, windows=card_m.windows(brief.weekday, brief.date) if card_m else [],
                                             hours_text=inner.get("hours") or "", budget=budget_block,
                                             travel_source=legs_from, labels=labels,
                                             taste=defining)
        for st in out:
            base = st["moment_id"].split("#")[0]
            if st["rateable"] and base in by_id:
                st["card"] = card(by_id[base])
                m = by_id[base]
                mine = amap.labels(amap.fields_of(m) & fields) if amap else []
                st["reasons"] = [] if blind else reasons.stop_reasons(
                    p, post.mean, m, loved=loved_places, feelings=feelings, rated=rated,
                    loved_kinds=loved_kinds, wanted=wanted, interests=mine, n_choices=n_choices, taken=taken)
                # m275 (Abram, 12 Nov): the factors from the person's answers, never a chance of "Good"
                st["match"] = None if blind else reasons.factor_line(
                    p, post.mean, m, loved=loved_places, feelings=feelings, interests=mine, n_choices=n_choices)
            if blind:
                st["chosen_for"], st["why"], st["worth_gbp"], st["match"] = [], [], None, None
        # m349: a reason is said once a day where the stop has another to show; every stop keeps one (D115), and the
        # general one ("We don't know much about you yet…") is said shorter when it comes again
        said: set[str] = set()
        again = iter(("Another that suits most people and fits your route.",
                      "One more that most people enjoy, close to your route.",
                      "Also a good fit for most people, and on your way."))
        for st in out:
            own = st.get("reasons") or []
            fresh = [r for r in own if r.get("you") not in said]
            if not fresh and own:
                r = dict(own[0])
                if str(r.get("you") or "").startswith("We don't know much about you yet"):
                    r["you"] = next(again, r["you"])
                fresh = [r]
            st["reasons"] = fresh
            said.update(r.get("you") for r in fresh)
        head = {"title": brief.day_label, "summary": dayplan.summary_lines(brief, stops),
                "totals": dayplan.plan_totals(stops, travel), "pace": notes.pace,
                "budget": budget_block,   # m217: the day's money, line by line
                "solver_status": plan.status, "blind": blind,
                "feel_line": None if blind else reasons.feel_line(stops, by_id, feelings),   # D118: their words
                "basis": None if blind else reasons.basis(
                    sum(sw.reaction in ("loved", "fine", "didnt_enjoy", "havent_been") for sw in user.swipes),
                    n_choices, len(rated), len(feelings),
                    sum(a.reaction != "skip" for a in user.categories))}
        # m386: the person's own value of the day (PlanNotes), for callers that compare two days
        plan.own_value, plan.own_value_full = notes.value, notes.value_full
        plan.choice_value, plan.choice_places = notes.choice_value, notes.choice_places   # m403 (`value_choice`)
        return plan, out, head

    @app.post("/v1/me/plans", status_code=201)
    def make_plan(body: PlanRequest, user: db.User = Depends(current_user), s: Session = Depends(session),
                  p: PopulationModel = Depends(pop)):
        """The person's plan, from the same engine as the Test B plans (brain.dayplan, D107)."""
        return plan_for(body, user, s, p)

    def traveller_for(s: Session, user: db.User, p: PopulationModel, *, must_go: tuple[str, ...] = (),
                      children: tuple[int, ...] = (), budget_gbp: float | None = None,
                      avoid: tuple[str, ...] = (), avoid_kinds: tuple[str, ...] = ()) -> match_engine.Traveller:
        """m363: the person as the match engine sees them, from the same answers and rules the planner uses.

        m366 (batch 9): with every instruction's time and source, so the newest wins (Abram, m364): swipes and
        ratings when they were given, today's requests (must-go, not this place, no places of a kind) now."""
        post = posterior(user, p)
        fixed = corrected(user)
        swipes = [sw for sw in user.swipes if f"place:{sw.item}" not in fixed]
        cards_at, items = app.state.swipe_cards, app.state.swipe_items
        ready = [m for m in moments_by_id(s).values() if m.status == "ready"]
        loved = {cid: cards_at[sw.item][0] for sw in swipes if sw.reaction == "loved" and sw.item in cards_at
                 for cid in cards_at[sw.item][1]}
        disliked = {cid: cards_at[sw.item][0] for sw in swipes if sw.reaction == "didnt_enjoy" and sw.item in cards_at
                    for cid in cards_at[sw.item][1]}
        prof = user.profile or {}
        out = {}
        for why, ids in dayplan.kept_out(ready, [(sw.item, sw.reaction) for sw in swipes], app.state.swipe_types,
                                         app.state.card_kinds, prof.get("company"), prof.get("activity"),
                                         children or None):   # explicit kinds: as instructions, below
            for cid in ids:
                out.setdefault(cid, why)
        loved_tags = tuple((items[sw.item].place.name if sw.item not in cards_at else cards_at[sw.item][0],
                            {**items[sw.item].features.place, **items[sw.item].features.moment})
                           for sw in swipes if sw.reaction == "loved" and sw.item in items)
        rated = {r.moment_id: r.rating for r in sorted(user.ratings, key=lambda r: r.id)}
        n = sum(sw.reaction in ("loved", "fine", "didnt_enjoy") for sw in swipes) + \
            sum(ch.choice in ("A", "B") for ch in user.choices) + len(user.ratings)
        I = match_engine.Instruction

        def at(v):
            return v if v.tzinfo else v.replace(tzinfo=timezone.utc)
        word = {"loved": "love_place", "fine": "fine_place", "didnt_enjoy": "dislike_place"}
        # m369: a swipe place with no card still counts, by its kind ("swipe:N"), as it does for the planner
        ins = [I(word[sw.reaction], cid, at(sw.created_at), "swipe", cards_at[sw.item][0])
               for sw in swipes if sw.reaction in word and sw.item in cards_at
               for cid in (cards_at[sw.item][1] or [f"swipe:{sw.item}"])]
        # m369: a visitor's "Not for me" on a kinds-of-places card is a category dislike: respected until changed,
        # and, like any request, overtaken by a newer one (a must-go for one museum)
        cats = app.state.categories.items if app.state.categories else {}
        ins += [I("dislike_kind", k, at(a.created_at), "settings", k.replace("_", " "))
                for a in user.categories if f"kind:{a.key}" not in fixed and a.key in cats
                and (a.reaction == "didnt_enjoy" or (a.reaction == "never_tried" and a.want == "no"))
                for k in cats[a.key].kinds]
        ins += [I("rated", r.moment_id, at(r.created_at), "rating", r.moment_id, r.rating,
                  (("window", "weekend" if at(r.created_at).weekday() >= 5 else "weekday"),))
                for r in user.ratings]
        now_ = datetime.now(timezone.utc)
        names = {m.id: m.display_title() for m in ready}
        # asked for and asked not to visit in the same request: kept out, and said (the batch 9 review)
        ins += [I("must_go", c, now_, "request", names.get(c, c)) for c in must_go if c not in avoid]
        ins += [I("avoid", c, now_, "request", names.get(c, c)) for c in avoid]
        ins += [I("dislike_kind", k, now_, "request", k.replace("_", " ")) for k in avoid_kinds]
        return match_engine.Traveller(
            delta=post.mean, delta_sd=post.sd(), loved=loved, disliked=disliked, loved_tags=loved_tags, kept_out=out,
            must_go=must_go, rated=rated, fields=person_fields(user),
            feelings=tuple(f for f in prof.get("why_travel", []) if f in reasons.FEELINGS), activity=prof.get("activity"),
            budget_gbp=budget_gbp if budget_gbp is not None else BUDGET_BAND_GBP.get(prof.get("budget_band")),
            children=children, n_answers=n, n_choices=sum(ch.choice in ("A", "B") for ch in user.choices),
            instructions=tuple(ins), delta_cov=post.covariance(), company=prof.get("company"))

    @app.get("/v1/me/matches")
    def my_matches(day: date | None = Query(default=None, alias="date"), must_go: str = Query(default="", max_length=400),
                   children: str = Query(default="", max_length=60), rain_prob: float | None = Query(default=None, ge=0, le=1),
                   avoid: str = Query(default="", max_length=400), avoid_kinds: str = Query(default="", max_length=200),
                   window: str | None = Query(default=None, max_length=40, pattern=r"^[a-z_]+$"),
                   user: db.User = Depends(current_user), s: Session = Depends(session),
                   p: PopulationModel = Depends(pop)):
        """m363 (Abram, 26 Nov: "the first central person-to-place engine, without changing the live planner's
        decisions yet"): every ready place judged for this person on a day, in shadow mode. Read-only: nothing is
        stored, and no plan uses it. Scores are provisional ranking measures, never chances."""
        ready = [m for m in moments_by_id(s).values() if m.status == "ready"]
        ids = {m.id for m in ready}
        wanted = tuple(x for x in (v.strip() for v in must_go.split(",")) if x in ids)
        kids = tuple(int(v) for v in children.split(",") if v.strip().isdigit() and int(v) <= 17)[:8]
        not_here = tuple(x for x in (v.strip() for v in avoid.split(",")) if x in ids)
        kinds_known = set(app.state.card_kinds.values())
        no_kinds = tuple(k for k in (v.strip() for v in avoid_kinds.split(",")) if k in kinds_known)
        t = traveller_for(s, user, p, must_go=wanted, children=kids, avoid=not_here, avoid_kinds=no_kinds)
        d = match_engine.Day(weekday=day.strftime("%a").lower() if day else None, date=day.isoformat() if day else None,
                             rain_prob=rain_prob, window=window)
        if getattr(app.state, "checked_cards", None) is None:
            app.state.checked_cards = load_checked("london", settings.data_dir).get("cards", {})
        know = place_knowledge((day or settings.today or date.today()).isoformat())   # m369: the planner's own
        out = match_engine.rank([match_engine.match(p, t, m, d, amap=app.state.amap, know=know,
                                                    checked=app.state.checked_cards.get(m.id)) for m in ready])
        counts = {c: sum(r.cls == c for r in out) for c in match_engine.CLASSES}
        return {"date": d.date, "classes": counts, "matches": [r.out() for r in out],
                "note": "Shadow mode: these judgements change no plan. A score is a provisional ranking measure, "
                        "not a chance of enjoying a place."}

    @app.post("/v1/me/plans/alternatives", status_code=201)
    def plan_alternatives(body: AlternativesIn, user: db.User = Depends(current_user), s: Session = Depends(session),
                          p: PopulationModel = Depends(pop)):
        """m336 (Abram, 24 Nov): "show alternative recommendations when something is unavailable", "preserve the rest
        of the itinerary", "explain changes". Up to `count` ways to fill a stop's place: each a whole plan (a swap:
        the other stops kept, the swapped-out ones left out), each new card left out of the next, each with what it
        changes against the plan it replaces (`compare_to`). The app adopts the one chosen; nothing else changes."""
        req, out, seen = body.request, [], set()
        if req.blind:
            raise HTTPException(422, "the blind comparison is rated as it was chosen")
        for _ in range(body.count):
            alt = plan_for(req.model_copy(update={"exclude": sorted(set(req.exclude) | seen)}), user, s, p)
            came = [st["moment_id"].split("#")[0] for st in alt["stops"] if st.get("rateable")
                    and st["moment_id"].split("#")[0] not in {k.split("#")[0] for k in req.keep}]
            if not alt["stops"] or not came or any(set(came) == set(a["came"]) for a in out):
                break
            out.append({**alt, "came": came})
            seen |= set(came)
        for a in out:
            a.pop("came")
        return {"alternatives": out}

    def plan_for(body: PlanRequest, user: db.User, s: Session, p: PopulationModel) -> dict:
        """make_plan's work, for one request (m336: also each alternative)."""
        day = date.fromisoformat(body.date) if body.date else None
        budget = body.budget_gbp if body.budget_gbp is not None else \
            BUDGET_BAND_GBP.get((user.profile or {}).get("budget_band"))
        c = body.conditions
        # Stage 1: without conditions from the app, the Met Office forecast for the plan's hours (weather.py)
        outlook = app.state.forecast.for_window(day, body.start_time, body.end_time) if day and c is None else None
        brief = dayplan.Brief(
            start_name=body.start_name, start=body.start, start_time=body.start_time, end_time=body.end_time,
            stops=body.stops, budget_gbp=budget,
            day_label=f"{day:%A} {day.day} {day:%B}" if day else "A day out in London",
            weekday=day.strftime("%a").lower() if day else None, date=day.isoformat() if day else None,
            pace=(user.profile or {}).get("activity") or "unstated",   # m331: journey costs by the person's pace
            temp_c=c.temp_c if c else (outlook.temp_c if outlook else None),
            rain_prob=c.rain_prob if c else (outlook.rain_prob if outlook else None),
            # m349 (Abram: "Calculate sunset for the actual date and location"): where the day starts, that date
            time_limit_s=settings.planner_time_limit_s,
            sunset=sunset(day, body.start.lat, body.start.lon) if day else None,
            mine=(own := tuple(dayplan.Block(b.kind, tripdays.mins(b.start), tripdays.mins(b.end), b.location,
                                              b.kind == "plans" and b.meal) for b in body.mine
                               if tripdays.mins(b.start) < tripdays.mins(b.end))),   # m200, m201
            lunch=not any(b.meal and dayplan.overlaps_lunch(b) for b in own),
            relaxed=body.relaxed,
            # m217: lunch is chosen to fit the budget (usual, cheaper or brought), and left out of it only if asked
            lunch_gbp=(daybudget.choose_lunch(budget, body.food_in_budget).gbp if body.food_in_budget else 0.0)
            if not body.blind else 15.0,
            food_in_budget=body.food_in_budget,
            fast_search="fast_search" in settings.planner_experiments and not body.blind,   # m385
            # m396, m401 (experiments, never for a blind plan): the person × place model, the evaluation's search
            # budget and the fallback fixes
            loved_value="loved_value" in settings.planner_experiments and not body.blind,
            level_free="level_free" in settings.planner_experiments and not body.blind,
            solutions_per_s=(settings.det_solutions_per_s or experiments.DET_SOLUTIONS_PER_S)
            if "det_search" in settings.planner_experiments and not body.blind else None,
            fill_fix="fill_fix" in settings.planner_experiments and not body.blind,
            rest_not_place="rest_not_place" in settings.planner_experiments and not body.blind,   # m404 (experiment)
            # m387: the person's own travel maximum (hard, always kept); `travel_budget_v2` never for a blind plan
            travel_max_min=body.travel_max_min,
            travel_v2="travel_budget_v2" in settings.planner_experiments and not body.blind,
            travel_steep="travel_steep" in settings.planner_experiments and not body.blind)
        if body.blind:   # m404: a blind plan is planned with no experiment, and its row says so
            versions.planner((), p.version)
        ready = [m for m in moments_by_id(s).values() if m.status == "ready"]   # checked cards only (D72)
        must_do = body.intent.get("must_do") if body.intent.get("must_do") in {m.id for m in ready} else None
        if must_do:   # m387: the place they asked for (D27) is the plan's must-go
            brief = replace(brief, must_go=(must_do,))
        feelings = [f for f in dict.fromkeys(body.feelings) if f in reasons.FEELINGS]
        post = None
        if feelings:   # journey round 2: a trip day's feelings, as the trip planned it (the profile isn't changed)
            mine = set((user.profile or {}).get("why_travel", []))
            post = update_person(p, observations(s, user, p) + [
                o for f in feelings if f not in mine if (o := reasons.feeling_observation(p, f))])
        tr = app.state.travel
        view = tr.for_day(day, body.start_time) if isinstance(tr, TflTravel) else tr
        # m396 `loved_choice` (experiment): no forced favourite; a loved place is planned when its own value earns it
        familiar = body.familiar and not ("loved_choice" in settings.planner_experiments and not body.blind)
        plan, out, head = personal_day(s, user, p, brief, ready, must_do=must_do, familiar=familiar,
                                       keep=body.keep, exclude=body.exclude, blind=body.blind, post=post,
                                       feelings=feelings or None, travel=view)
        if not body.blind:   # m387: the day's travel against its target and their own limit, said and recorded
            by_ready = {m.id: m for m in ready}
            loved = loved_cards_of(user)
            rec = dayplan.travel_record(out, dayplan.PACE_TRAVEL_BUDGET.get(brief.pace), brief.travel_max_min,
                                        loved, brief.must_go)
            gone = [by_ready[c].display_title() for c in sorted({k.split("#")[0] for k in plan.limit_out})
                    if c in by_ready]
            head["travel_budget"] = rec
            head["summary"] = list(head.get("summary") or []) + dayplan.travel_lines(rec, out, loved, brief.must_go,
                                                                                    gone)
            if brief.travel_max_min is not None and not any(st.get("rateable") for st in out):
                # said only when the limit is why: the same day without it travels past it
                _, out2, _ = personal_day(s, user, p, replace(brief, travel_max_min=None), ready, must_do=must_do,
                                          familiar=body.familiar, keep=body.keep, exclude=body.exclude, post=post,
                                          feelings=feelings or None, travel=view)
                if any(st.get("rateable") for st in out2) and \
                        sum(int(st.get("travel_min") or 0) for st in out2) > brief.travel_max_min:
                    head["summary"].append(dayplan.nothing_fits_line(brief.travel_max_min))
        intent = {**body.intent, **({"swapped_out": body.exclude} if body.exclude else {})}
        if outlook:   # kept with the plan, so the results can tell weather-shaped plans apart
            intent["weather"] = outlook.out()
            head["weather"] = outlook.out()
        # audit SEC-06: a day that starts from the person's own position is planned with it, then kept without it
        here = body.start_is_here or body.start_name.strip().lower() in HERE_NAMES
        row = db.Plan(user_id=user.id, kind="personal", date=body.date, intent=intent,
                      stops=kept_stops(out, drop_start_pin=True) if here else out, value=plan.value)
        s.add(row)
        s.commit()
        res = {**plan_out(row), "stops": public(out), **head}
        if body.compare_to:   # m336: what this plan changes against the one it replaces
            old = s.get(db.Plan, body.compare_to)
            if old is not None and old.user_id == user.id and not hidden(old):
                # m341: a plan that starts later than the one it replaces ("re-plan the rest of today") is compared
                # with what was still ahead of it
                first = min((st.get("arrive") or "23:59" for st in old.stops), default="00:00")
                since = body.start_time if body.start_time > first else None
                res["change"] = dayplan.plan_change(public(old.stops), res["stops"], since)
        return res

    @app.get("/v1/example-day")
    def example_day(s: Session = Depends(session), p: PopulationModel = Depends(pop)):
        """A non-personal example day, shown before consent (D112). No install token: nothing about the person is
        used or stored. Built once from the population weights, then kept; the app ships a copy of it."""
        if app.state.example_day is None:
            e = EXAMPLE_DAY
            brief = dayplan.Brief(start_name=e["start_name"], start=Point(lat=e["start"][0], lon=e["start"][1]),
                                  start_time=e["start_time"], end_time=e["end_time"], stops=e["stops"],
                                  budget_gbp=None, day_label=e["day_label"], weekday=e["weekday"],
                                  temp_c=None, rain_prob=None, time_limit_s=settings.planner_time_limit_s)
            ready = [m for m in moments_by_id(s).values() if m.status == "ready"]
            by_id = {m.id: m for m in ready}
            plan, stops, _, _ = dayplan.personal_plan(p, prior_only(p.delta_prior_sd), ready, brief, app.state.travel,
                                                      familiar=False, exclude=frozenset(e["exclude"]))
            out = [dayplan.app_stop(st, dayplan.stop_point(pst.moment_id, by_id, brief))
                   for pst, st in zip(plan.stops, stops)]
            for st in out:
                st["chosen_for"], st["why"], st["worth_gbp"], st["match"] = [], [], None, None   # nothing personal
                if st["rateable"] and st["moment_id"] in by_id:
                    st["card"] = card(by_id[st["moment_id"]])
            app.state.example_day = {"id": 0, "title": brief.day_label, "date": None, "stops": out,
                                     "feel_line": reasons.feel_line(stops, by_id),   # D115: from the cards, not a person
                                     "summary": dayplan.summary_lines(brief, stops),
                                     "totals": dayplan.plan_totals(stops, app.state.travel)}
        return app.state.example_day

    def in_pair(pl: db.Plan) -> bool:
        return bool((pl.intent or {}).get("testb_pair"))

    def hidden(pl: db.Plan) -> bool:
        """Build 2: the pair's plans stay out of the plan list until the person has chosen, so it stays blind."""
        return in_pair(pl) and pl.status == "offered"

    @app.get("/v1/me/plans")
    def my_plans(user: db.User = Depends(current_user)):
        return [plan_out(pl) for pl in sorted(user.plans, key=lambda x: x.id, reverse=True) if not hidden(pl)]

    @app.get("/v1/me/plans/{plan_id}")
    def my_plan(plan_id: int, user: db.User = Depends(current_user), s: Session = Depends(session)):
        pl = s.get(db.Plan, plan_id)
        if pl is None or pl.user_id != user.id or hidden(pl):
            raise HTTPException(404, "no such plan")
        return plan_out(pl)

    @app.post("/v1/me/plans/{plan_id}/feedback", status_code=204)
    def plan_feedback(plan_id: int, body: PlanFeedbackIn, user: db.User = Depends(current_user),
                      s: Session = Depends(session)):
        pl = s.get(db.Plan, plan_id)
        if pl is None or pl.user_id != user.id:
            raise HTTPException(404, "no such plan")
        if in_pair(pl):
            raise HTTPException(409, "the Test B pair takes its answers together: /v1/me/testb/pair/feedback")
        pl.status = "chosen" if body.chosen else "not_chosen"
        pl.fit_rating, pl.reason = body.fit_rating, body.reason
        s.commit()
        return Response(status_code=204)

    # ---- Build 2: the in-app Test B pair (screens 18-19) and the survey (screen 16) -------------------------------

    def pair_rows(user: db.User) -> list[db.Plan]:
        return sorted((pl for pl in user.plans if in_pair(pl)), key=lambda pl: pl.label or "")

    def full_plan(pl: db.Plan) -> dict:
        intent = pl.intent or {}
        return {**plan_out(pl), "intent": {k: v for k, v in intent.items() if k != "view"}, **intent.get("view", {})}

    def pair_view(rows: list[db.Plan]) -> dict:
        """Both plans in the same text format, labelled Plan 1 and Plan 2. Once they've chosen: which was personal,
        and the chosen plan in full (with the reasons, if it was the personal one)."""
        text = app.state.onboarding.get("testb") or {}
        done = rows[0].status != "offered"
        out = {"title": rows[0].intent["view"]["title"], "intro": text.get("intro"), "done": done,
               "plans": [{"id": pl.id, "label": pl.label, "title": f"Plan {pl.label}", "date": None, "blind": True,
                          "summary": pl.intent["view"]["summary"], "totals": pl.intent["view"]["totals"],
                          "feel_line": None, "basis": None, "fit_rating": pl.fit_rating if done else None,
                          "stops": [dayplan.blind_stop(st, pl.label, i) for i, st in enumerate(pl.stops)]}
                         for pl in rows]}
        if done:
            personal = next(pl for pl in rows if pl.kind == "personal")
            chosen = next(pl for pl in rows if pl.status == "chosen")
            other = next(pl for pl in rows if pl is not personal)
            out.update(personal_label=personal.label, chosen_label=chosen.label, chosen=full_plan(chosen),
                       reveal=[text.get("reveal_personal", "").format(personal=personal.label, other=other.label),
                               text.get("reveal_kept", "").format(chosen=chosen.label)])
        return out

    @app.get("/v1/me/testb/pair")
    def get_pair(user: db.User = Depends(current_user)):
        rows = pair_rows(user)
        if not rows:
            raise HTTPException(404, "no pair yet")
        return pair_view(rows)

    @app.post("/v1/me/testb/pair", status_code=201)
    def make_pair(body: PairIn | None = Body(default=None), user: db.User = Depends(current_user),
                  s: Session = Depends(session), p: PopulationModel = Depends(pop)):
        """The blind Test B pair (validation/test-plan.md): the person's plan and the generic plan on the same brief
        (data/testb/, a copy of validation/testb-real/), in a random order stored here (m118). Made once per person;
        asking again returns the same pair. The personal plan uses what they've told us so far, which in the app is
        the short onboarding (m140); the familiar favourite is off, and it ends within 30 min of the generic plan
        (D97). Visitors from abroad don't get it (D116)."""
        if cohort(user.profile) == "visitor":
            raise HTTPException(409, "the Test B pair is for people based in the UK")
        rows = pair_rows(user)
        if rows:
            return pair_view(rows)
        folder = settings.data_dir / "testb"
        folder = folder if (folder / "brief.yaml").exists() else DATA_DIR / "testb"
        day = _next_saturday(datetime.now(ZoneInfo("Europe/London")).date())
        brief = dayplan.load_brief(folder / "brief.yaml")
        brief = replace(brief, sunset=sunset(day) or brief.sunset, time_limit_s=settings.planner_time_limit_s)
        ready = [m for m in moments_by_id(s).values() if m.status == "ready" and m.in_test_b]   # as the CLI (D105)
        gen = testb.generic_stops(folder / "generic.yaml", {m.id: m for m in ready}, dayplan._sunset(brief))
        gen_end = testb.plan_end(gen)
        window = (gen_end - 30, gen_end + 30) if gen_end is not None else None
        plan, mine, head = personal_day(s, user, p, brief, ready, familiar=False, end_window=window,
                                        travel=app.state.estimate)   # Test B as designed: no TfL, no forecast
        generic = [dayplan.generic_app_stop(i, st) for i, st in enumerate(gen)]
        views = {"personal": head,
                 "generic": {"title": brief.day_label, "summary": dayplan.summary_lines(brief, gen),
                             "totals": dayplan.plan_totals(generic, app.state.estimate), "blind": False,
                             "feel_line": None, "basis": None}}
        personal_label = secrets.choice("12")
        trip = body.model_dump(exclude_none=True) if body else {}
        for label in "12":   # rows in label order, so the ids don't hint at which is which
            kind = "personal" if label == personal_label else "generic"
            # dated for the Saturday it was planned for, so the chosen plan's rating reminders can fire (the blind view
            # shows no date)
            s.add(db.Plan(user_id=user.id, kind=kind, label=label, date=day.isoformat(),
                          stops=mine if kind == "personal" else generic,
                          value=plan.value if kind == "personal" else None,
                          intent={"testb_pair": True, "trip": trip, "sunset": brief.sunset, "view": views[kind]}))
        s.commit()
        s.refresh(user)
        return pair_view(pair_rows(user))

    @app.post("/v1/me/testb/pair/feedback")
    def pair_feedback(body: PairFeedbackIn, user: db.User = Depends(current_user), s: Session = Depends(session)):
        rows = pair_rows(user)
        if not rows:
            raise HTTPException(404, "no pair yet")
        if rows[0].status != "offered":
            raise HTTPException(409, "already answered")
        why = (body.why or "").strip() or None
        for pl in rows:
            pl.status = "chosen" if pl.label == body.chosen else "not_chosen"
            pl.fit_rating = body.fit_1 if pl.label == "1" else body.fit_2
            pl.reason = why if pl.label == body.chosen else None
        if body.easier:   # m196: kept as an answer row, since the database has no migrations for a new column
            s.add(db.Answer(user_id=user.id, question="testb:easier", text=body.easier, input_mode="typed"))
        s.add(db.Event(user_id=user.id, name="testb_pair_feedback",
                       props={"input_mode": body.input_mode, "why_given": why is not None}))
        s.commit()
        return pair_view(rows)

    @app.post("/v1/me/survey", status_code=204)
    def survey(body: SurveyIn, user: db.User = Depends(current_user), s: Session = Depends(session)):
        """Screen 16, the Test A survey. Each answer is a row in `answers`, keyed "survey:<question>"."""
        for key, value in body.model_dump(exclude_none=True).items():
            text = str(value).strip()
            if text:
                s.add(db.Answer(user_id=user.id, question=f"survey:{key}", text=text, input_mode="typed"))
        s.commit()
        return Response(status_code=204)

    @app.post("/v1/me/ratings", status_code=201)
    def rate(body: RatingIn, user: db.User = Depends(current_user), s: Session = Depends(session),
             p: PopulationModel = Depends(pop)):
        moment_id = body.moment_id.split("#")[0]   # "m_x#lunch" (a food card as the lunch stop) is card m_x
        generic = moment_id.startswith("generic:")   # Build 2: a stop of the generic Test B plan, if they chose it
        if not generic and s.get(db.MomentRow, moment_id) is None:
            raise HTTPException(404, "no such moment")
        if body.plan_id is not None or generic:
            pl = s.get(db.Plan, body.plan_id) if body.plan_id is not None else None
            if pl is None or pl.user_id != user.id or hidden(pl) or (generic and pl.kind != "generic"):
                raise HTTPException(404, "no such plan")
        c = body.conditions
        if c is None and (now := app.state.forecast.now()):   # Stage 1: the weather when they rated it
            c = ConditionsIn(temp_c=now.temp_c, rain_prob=now.rain_prob)
        if body.plan_id is not None:   # one rating per stop of a plan: rating it again (after a restart) replaces it
            for old in [r for r in user.ratings if r.plan_id == body.plan_id and r.moment_id == moment_id]:
                s.delete(old)
        s.add(db.Rating(user_id=user.id, plan_id=body.plan_id, moment_id=moment_id, rating=body.rating,
                        would_bring=body.would_bring, temp_c=c.temp_c if c else None,
                        rain_prob=c.rain_prob if c else None, travel_min=body.travel_min))
        s.flush()
        s.refresh(user)
        post = refit(s, user, p)
        s.commit()
        return {"n_observations": post.n_obs}

    @app.post("/v1/me/plans/{plan_id}/day", status_code=204)
    def day_feedback(plan_id: int, body: DayFeedbackIn, user: db.User = Depends(current_user),
                     s: Session = Depends(session)):
        """D127: "Was today worth what you spent?" and "Would you do this day again?", once the day is done. Answering
        again (after a restart) replaces the earlier answer."""
        pl = s.get(db.Plan, plan_id)
        if pl is None or pl.user_id != user.id or hidden(pl):
            raise HTTPException(404, "no such plan")
        for old in [f for f in user.day_feedback if f.plan_id == plan_id]:
            s.delete(old)
        if body.worth is not None or body.again is not None:
            s.add(db.DayFeedback(user_id=user.id, plan_id=plan_id, worth=body.worth, again=body.again))
        s.commit()
        return Response(status_code=204)

    @app.post("/v1/me/events", status_code=204)
    def event(body: EventIn, user: db.User = Depends(current_user), s: Session = Depends(session)):
        s.add(db.Event(user_id=user.id, name=body.name, props=body.props))
        s.commit()
        return Response(status_code=204)

    @app.post("/v1/me/safety", status_code=201)
    def safety(body: SafetyIn, user: db.User = Depends(current_user), s: Session = Depends(session)):
        alert = db.SafetyAlert(user_id=user.id, message=body.message)
        s.add(alert)
        s.flush()
        contact = (body.contact or "").strip() or None
        if contact:   # D118: only to reply to this message; deleted when resolved
            s.add(db.SafetyContact(alert_id=alert.id, contact=contact))
        s.commit()
        alert.notified = notify.send_alert(settings.alert_webhook_url, alert.id, alert.created_at)   # SEC-09
        s.commit()
        return {"alert_id": alert.id, "message": notify.USER_MESSAGE}

    @app.get("/v1/me/safety")
    def my_safety(user: db.User = Depends(current_user), s: Session = Depends(session)):
        """D118: the person's Help & safety messages and the replies to them, newest first."""
        alerts = s.scalars(select(db.SafetyAlert).where(db.SafetyAlert.user_id == user.id)
                           .order_by(db.SafetyAlert.created_at.desc()))
        return [{"id": a.id, "message": a.message, "created_at": a.created_at.isoformat(),
                 "contact_kept": a.contact is not None,
                 "replies": [{"text": r.text, "created_at": r.created_at.isoformat()} for r in a.replies]}
                for a in alerts]

    # ---- D120: trips: flights and places to stay, filtered here, booked on the provider's own site ------------------

    def _destination(key: str) -> trips.Destination:
        dest = app.state.trips.destinations.get(key)
        if dest is None:
            raise HTTPException(422, "that destination isn't available yet: London first, then UK cities and Europe")
        return dest

    def _trip_event(s: Session, user: db.User, kind: str, source: str, total: int, shown: int, sort: str,
                    used: list[str]) -> None:
        """For the test: what was searched and which filters were used. Never the origin, dates or names."""
        s.add(db.Event(user_id=user.id, name="trip_search",
                       props={"kind": kind, "source": source, "total": total, "shown": shown, "sort": sort,
                              "filters": ",".join(used)}))
        s.commit()

    @app.get("/v1/trips/places")
    def trip_places(q: str = Query(default="", max_length=40), user: db.User = Depends(current_user)):
        """"Flying from": airports and city codes matching what's typed."""
        return [{"code": a.code, "city": a.city, "name": a.name, "country": a.country}
                for a in trips.suggest(app.state.trips.airports, q)]

    @app.get("/v1/trips/destinations")
    def trip_destinations(user: db.User = Depends(current_user)):
        return [{"key": d.key, "name": d.name, "airport": d.airport, "centre": d.centre_name, "day_plans": d.day_plans}
                for d in app.state.trips.destinations.values()]

    @app.post("/v1/trips/flights")
    def trip_flights(body: FlightSearchIn, user: db.User = Depends(current_user), s: Session = Depends(session)):
        dest = _destination(body.destination)
        today = datetime.now(timezone.utc).date()
        if body.depart_date < today or body.depart_date > today + timedelta(days=330):
            raise HTTPException(422, "pick a departure date from today to about 11 months ahead")
        if body.return_date is not None and body.return_date < body.depart_date:
            raise HTTPException(422, "the return date is before the departure date")
        origin = body.origin.upper()
        if origin == dest.airport:
            raise HTTPException(422, "that's where the trip goes: pick where you're flying from")
        q = trips.FlightQuery(origin=origin, destination=dest.airport, depart=body.depart_date, ret=body.return_date,
                              adults=body.adults, children=tuple(body.children), cabin=body.cabin)
        f = body.filters
        links = trips.flight_links(q)
        ts = app.state.trips
        try:
            found = ts.flights(q, user.id)
            source = ts.flight_source
        except trips.ProviderError as e:
            if str(e) == "too_many":
                raise HTTPException(429, "That's a lot of searches in an hour. Try again in a few minutes.")
            if str(e) == "too_many_today":   # the install's share of the day's searches (audit, 12 Nov)
                raise HTTPException(429, "That's a lot of searches for one day. The booking sites' own links still "
                                         "work; searching here starts again tomorrow.")
            _trip_event(s, user, "flights", "unavailable", 0, 0, f.sort, [])
            return {"source": "unavailable", "note": "Flights couldn't be searched just now. The links below search "
                    "for real.", "total": 0, "shown": 0, "results": [], "facets": trips.flight_facets([]),
                    "tabs": {}, "links": links, "searched_at": datetime.now(timezone.utc).isoformat()}
        ff = trips.FlightFilters(
            max_stops=f.max_stops, stops=f.stops, out_times=f.out_times, in_times=f.in_times, out_depart=f.out_depart,
            in_depart=f.in_depart, max_leg_min=f.max_leg_min, airlines=f.airlines, max_price=f.max_price,
            checked_bag=f.checked_bag, refundable=f.refundable, sort=f.sort)
        px = trips.flight_pricing(found, app.state.rates.get() if app.state.rates else None,   # m218
                                  display=body.display_currency)                         # m238
        shown = trips.filter_flights(found, ff, px)
        tabs, tags = trips.flight_tops(found, ff, px)
        used = [k for k, v in f.model_dump(exclude={"sort"}).items() if v not in (None, False, [])]
        _trip_event(s, user, "flights", source, len(found), len(shown), f.sort, used)
        note = {"sample": trips.SAMPLE_NOTE,
                "duffel_test": "Test results from Duffel's test mode: not real flights or prices. The links below search "
                               "for real.",
                # 7 Oct: Ryanair sells only on its own site and through approved partners, and isn't confirmed on
                # Duffel (research/notes/21-travel-data.md), so say so rather than look complete
                "duffel": "Some low-cost airlines, such as Ryanair, sell only on their own sites and a few partners, so "
                          "they may be missing here. Skyscanner, below, shows them."}.get(source)
        return {"source": source, "note": note, "total": len(found), "shown": len(shown),
                "results": [{**trips.flight_out(x), "tags": tags.get(x.id, []),
                             "estimate": px.estimate(x.price, x.currency)} for x in shown[:60]],
                "facets": trips.flight_facets(found, px), "tabs": tabs, "links": links,
                # m218: how the prices compare (currencies), and whether the fares include the same bags
                "compare_notes": [n for n in (px.note("flights"), trips.bags_note(shown, ff)) if n],
                "searched_at": datetime.now(timezone.utc).isoformat()}

    @app.get("/v1/travel-timing/bank-holidays")
    def bank_holidays_out(division: str = Query(default="england-and-wales", max_length=40),
                          start: date = Query(alias="from"), end: date = Query(alias="to")):
        """m204: official UK bank holidays for a division and a date range, with where they come from. Bank holidays
        only: school holidays are a separate kind of data (traveltiming.py)."""
        meta, _ = traveltiming.load_bank_holidays()
        if division not in meta["names"]:
            raise HTTPException(422, f"division is one of {', '.join(meta['names'])}")
        if (end - start).days > 400 or end < start:
            raise HTTPException(422, "a range of up to about a year")
        span = traveltiming.covered(division)
        return {"kind": "bank_holidays", "division": division, "name": meta["names"][division],
                "source": meta["source"], "fetched": meta["fetched"],
                "covers": {"from": span[0].isoformat(), "to": span[1].isoformat()} if span else None,
                "holidays": [h.out() for h in traveltiming.bank_holidays(division, start, end)]}

    @app.post("/v1/trips/stays/compare")
    def trip_stay_compare(body: StayCompareIn, user: db.User = Depends(current_user), s: Session = Depends(session)):
        """m203: one stay judged against the person's trip (Abram, 7 Nov): how far it is from each planned day, the
        whole cost and cancellation terms, and the same stay on nearby dates, like for like. Sample prices for nearby
        dates until Nuitée confirms its terms (stayprices.py); nothing about the trip is stored."""
        dest = _destination(body.destination)
        today = datetime.now(timezone.utc).date()
        nights = (body.checkout - body.checkin).days
        if not 1 <= nights <= 30 or body.checkin < today:
            raise HTTPException(422, "a stay is 1 to 30 nights, from today")
        st = body.stay
        terms = stayprices.StayTerms(st.id, st.name, st.lat, st.lon, st.price_total, nights, st.currency, st.room,
                                     st.board, st.refundable, st.pay_there, st.sample)
        q = trips.StayQuery(city=dest.name, country_code=dest.country_code, lat=dest.lat, lon=dest.lon,
                            checkin=body.checkin, checkout=body.checkout, adults=body.adults,
                            children=tuple(body.children), rooms=min(body.rooms, body.adults))
        options = stayprices.nearby(body.checkin, nights, today)
        ts = app.state.trips
        live = settings.stay_dates_live and ts.liteapi_key and not st.sample
        if live:   # off until Nuitée replies; every date counts against the person's hourly searches
            try:
                dates = ts._cached(f"dates:{st.id}:{q.key()}", user.id, lambda: stayprices.liteapi_dates(
                    terms, q, options, ts.liteapi_key, ts.fetch))
            except trips.ProviderError:
                dates, live = [], False
        if not live:
            dates = stayprices.sample_dates(terms, (body.checkin, body.checkout), options)
        stayprices.mark_lowest(dates)
        for d in dates:   # m204: the destination's bank holidays, as facts (never "busier" or "dearer")
            d.holidays = traveltiming.stay_holidays(dest.key, d.checkin, d.checkout)
        # m209: day 1 is the check-in day (the morning comes from the journey), the day after the last night the
        # check-out day (the evening goes to the journey home): one stay for the trip, as trips are today
        fit = stayprices.trip_fit(Point(lat=st.lat, lon=st.lon),
                                  [stayprices.DayEnds(d.index, d.first, d.last, arrive=d.index == 0,
                                                      leave=d.index == nights) for d in body.days], app.state.travel) \
            if st.lat is not None and st.lon is not None else {"days": [], "line": None, "to_first": None, "back": None}
        s.add(db.Event(user_id=user.id, name="stay_compare",
                       props={"nights": nights, "days": len(body.days), "live": bool(live)}))   # never the stay or dates
        s.commit()
        cost = stayprices.cost_lines(terms, sample=st.sample)
        yours = next((d for d in dates if d.yours), None)
        return {"source": "liteapi" if live else "sample",
                "note": None if live else "Sample prices: real prices for other dates come later. Your dates' price "
                                          "is the one the search found.",
                # m219: why this stay suits the trip (or doesn't), from the fit and the cost above
                "explain": explain.stay_for_trip(fit, cost, st.currency, st.refundable, yours.holidays if yours else []),
                "fit": fit, "cost": cost,
                "dates": [d.out(nights) for d in dates],
                # m211: when the destination's holidays (or these years) aren't known, say so: never read as "none"
                "holidays_note": travelcalendar.stay_note(app.state.destinations.get(dest.key), dest.key,
                                                          options[0][0], options[-1][1])}

    @app.post("/v1/trips/stays")
    def trip_stays(body: StaySearchIn, user: db.User = Depends(current_user), s: Session = Depends(session)):
        dest = _destination(body.destination)
        today = datetime.now(timezone.utc).date()
        nights = (body.checkout - body.checkin).days
        if body.checkin < today or body.checkin > today + timedelta(days=330):
            raise HTTPException(422, "pick a check-in date from today to about 11 months ahead")
        if not 1 <= nights <= 30:
            raise HTTPException(422, "a stay is 1 to 30 nights")
        q = trips.StayQuery(city=dest.name, country_code=dest.country_code, lat=dest.lat, lon=dest.lon,
                            checkin=body.checkin, checkout=body.checkout, adults=body.adults,
                            children=tuple(body.children), rooms=min(body.rooms, body.adults))
        f = body.filters
        links = trips.stay_links(q, max_night=f.max_night)
        ts = app.state.trips
        try:
            found = ts.stays(q, user.id)
            source = ts.stay_source
        except trips.ProviderError as e:
            if str(e) == "too_many":
                raise HTTPException(429, "That's a lot of searches in an hour. Try again in a few minutes.")
            if str(e) == "too_many_today":   # the install's share of the day's searches (audit, 12 Nov)
                raise HTTPException(429, "That's a lot of searches for one day. The booking sites' own links still "
                                         "work; searching here starts again tomorrow.")
            _trip_event(s, user, "stays", "unavailable", 0, 0, f.sort, [])
            return {"source": "unavailable", "note": "Places to stay couldn't be searched just now. The links below "
                    "search for real.", "total": 0, "shown": 0, "results": [], "facets": trips.stay_facets([]),
                    "tabs": {}, "links": links, "centre": dest.centre_name,
                    "searched_at": datetime.now(timezone.utc).isoformat()}
        sf = trips.StayFilters(
            max_night=f.max_night, min_night=f.min_night, min_stars=f.min_stars, min_rating=f.min_rating,
            kinds=f.kinds, refundable=f.refundable, breakfast=f.breakfast, max_km=f.max_km, sort=f.sort)
        px = trips.stay_pricing(found, app.state.rates.get() if app.state.rates else None,   # m218
                                display=body.display_currency)                         # m238
        shown = trips.filter_stays(found, sf, px)
        tabs, tags = trips.stay_tops(found, sf, px)
        used = [k for k, v in f.model_dump(exclude={"sort"}).items() if v not in (None, False, [])]
        _trip_event(s, user, "stays", source, len(found), len(shown), f.sort, used)
        results = []
        ranked = explain.stay_rank(found, px, dest.centre_name)   # m219: the ranking's own parts
        for x in shown[:60]:
            d = trips.stay_out(x)
            d["explain"] = ranked.get(x.id)
            d["links"] = trips.stay_links(q, stay=x)
            d["tags"] = tags.get(x.id, [])
            d["estimate"] = trips.stay_estimate(px, x)   # m218: beside the price in its own currency, never instead
            results.append(d)
        note = {"sample": trips.SAMPLE_STAY_NOTE, "liteapi_sandbox": trips.SANDBOX_STAY_NOTE}.get(source)
        return {"source": source, "note": note,
                "total": len(found), "shown": len(shown), "results": results, "facets": trips.stay_facets(found, px),
                "tabs": tabs, "links": links, "centre": dest.centre_name,
                "compare_notes": [n for n in (px.note("places to stay"),) if n],   # m218
                "searched_at": datetime.now(timezone.utc).isoformat()}

    @app.post("/v1/me/trips/length")
    def trip_length(body: TripLengthIn, user: db.User = Depends(current_user), s: Session = Depends(session),
                    p: PopulationModel = Depends(pop)):
        """m196: "How long should I stay?" From the person's good matches among the checked cards, at their places a
        day (as many as their hours fit), keeping the day's shape. Each length says what it covers and leaves out;
        days beyond the suggestion are offered as choices (triplength.py). Nothing is planned or stored."""
        dest = _destination(body.destination)
        if not dest.day_plans:
            raise HTTPException(422, "day plans aren't ready for that destination yet")
        span = tripdays.mins(body.day_end) - tripdays.mins(body.day_start)
        if span < 60:
            raise HTTPException(422, "a day needs at least an hour between its start and end")
        feelings = [f for f in dict.fromkeys(body.feelings) if f in reasons.FEELINGS]
        mine = set((user.profile or {}).get("why_travel", []))
        post = update_person(p, observations(s, user, p) + [o for f in feelings if f not in mine
                                                             if (o := reasons.feeling_observation(p, f))])
        ready = [m for m in moments_by_id(s).values() if m.status == "ready"]
        fixed = corrected(user)
        cards_at = app.state.swipe_cards
        disliked = {cid for sw in user.swipes if f"place:{sw.item}" not in fixed and sw.reaction == "didnt_enjoy"
                    and sw.item in cards_at for cid in cards_at[sw.item][1]}
        disliked |= {cid for _, ids in dayplan.kept_out(   # m326 age rules; m369: kinds only when said of the kind
            ready, [(sw.item, sw.reaction) for sw in user.swipes if f"place:{sw.item}" not in fixed],
            app.state.swipe_types, app.state.card_kinds, (user.profile or {}).get("company"),
            (user.profile or {}).get("activity"), explicit_kinds=explicit_kinds(user)) for cid in ids}
        fields = person_fields(user)
        asp = {m.id: (app.state.amap.match(m, fields) if app.state.amap else 0.0) for m in ready}
        per_day = max(1, min(body.stops_per_day, span // tripdays.MIN_PER_STOP))
        out = triplength.suggest(p, post, ready, asp=asp, skip=disliked, per_day=per_day, nights=body.nights,
                                 place=dest.name)
        out["explain"] = explain.trip_length(out)   # m219: the counts the suggestion rests on
        s.add(db.Event(user_id=user.id, name="trip_length",
                       props={"nights": body.nights, "suggested": out["suggested_days"], "good": out["good_matches"],
                              "per_day": per_day}))
        s.commit()
        return out

    @app.post("/v1/me/trips/days", status_code=201)
    def trip_days(body: TripDaysIn, user: db.User = Depends(current_user), s: Session = Depends(session),
                  p: PopulationModel = Depends(pop)):
        """D120: the days of a trip, each planned like "plan a day", with no moment twice in the trip (D121). Each day
        starts near the chosen stay (else the destination's centre). The trip's feelings shape the plans as stated
        choices, for this trip only (the profile isn't changed). Days come back in order; the first MAX_TRIP_DAYS are
        planned now and the rest with `days`, as the person reaches them.
        D122: each day runs at the person's hours with their places a day (lunch extra); the first day starts where
        they land or arrive (`legs`), with one place on the way if they travel light and land early (`before`); the
        last day ends with the way back to the stay and on to the airport, station or car (tripdays.py)."""
        t_request = time.perf_counter()   # m372: a request stops escalating after searchtime.REQUEST_MAX_S
        dest = _destination(body.destination)
        if not dest.day_plans:
            raise HTTPException(422, "day plans aren't ready for that destination yet")
        today = today_is()
        kids = tuple(body.party.children) if body.party and body.party.children else None   # m358: age rules
        if body.start_date + timedelta(days=body.nights) < today:   # a trip under way can still plan its later days
            raise HTTPException(422, "this trip has ended")
        if body.start_date > today + timedelta(days=330):
            raise HTTPException(422, "pick a first day from today to about 11 months ahead")
        total = body.nights + 1
        wanted = sorted(set(body.days)) if body.days else list(range(min(total, MAX_TRIP_DAYS)))
        if any(i >= total for i in wanted) or len(wanted) > MAX_TRIP_DAYS:
            raise HTTPException(422, f"days are 0 to {total - 1}, at most {MAX_TRIP_DAYS} at a time")
        feelings = [f for f in dict.fromkeys(body.feelings) if f in reasons.FEELINGS]
        mine = set((user.profile or {}).get("why_travel", []))
        obs = observations(s, user, p) + [o for f in feelings if f not in mine
                                          if (o := reasons.feeling_observation(p, f))]
        post = update_person(p, obs)
        if tripdays.mins(body.day_end) - tripdays.mins(body.day_start) < 60:
            raise HTTPException(422, "a day needs at least an hour between its start and end")
        start = body.stay or Point(lat=dest.lat, lon=dest.lon)
        start_name = (body.stay_name or "").strip() or dest.centre_name
        stay_named = (body.stay_name or "").strip() or None   # the person's own stay: never kept (audit SEC-06)
        if stay_named and (len(stay_named) < 3 or stay_named == dest.centre_name):
            stay_named = None   # too short to tell apart from ordinary words, or simply the public centre
        # D122: how the trip starts and ends; the older app sends only the flight times
        end_of = lambda e, t: (tripdays.End(e.mode, (e.place or "").upper() or None, e.time) if e
                               else tripdays.End("flight", None, t) if t else None)
        arrive, leave = end_of(body.arrive, body.arrive_time), end_of(body.leave, body.leave_time)
        cfg = app.state.arrivals.get(dest.key)
        est = app.state.travel
        ready = [m for m in moments_by_id(s).values() if m.status == "ready"]
        used = set(body.exclude)
        budget = BUDGET_BAND_GBP.get((user.profile or {}).get("budget_band"))
        # m356: with several adults' own budgets, the day fits the smallest (everyone can afford it)
        if body.party and (own_b := [b for b in body.party.adult_budgets_gbp if b is not None]):
            budget = min(own_b + ([budget] if budget is not None else []))
        out = []

        own_days = {d.day: d for d in body.personal}   # m200: the person's own time, by day
        limit_notes: dict[tuple[int, str], str] = {}   # m387: a stretch with nothing planned because of their limit
        # m346: the trip's own day feel, else the profile's default, else balanced; never inferred from anything else
        day_feel = body.day_feel or (user.profile or {}).get("day_feel") or "balanced"
        by_ready = {m.id: m for m in ready}
        # m331: the cards at places they said they loved: never refused for a long journey
        loved_sets = [tuple(app.state.swipe_cards[sw.item][1]) for sw in user.swipes
                      if sw.reaction == "loved" and sw.item in app.state.swipe_cards]
        loved_cards = {cid for ids in loved_sets for cid in ids}
        # m387 (Abram, Batch 18): the places the traveller explicitly asked for (ready cards only), their own travel
        # maximum (hard), and the experiment's soft-target semantics
        must_go_ids = tuple(c for c in dict.fromkeys(body.must_go) if c in by_ready and c not in body.exclude)
        hard = body.travel_max_min
        v2 = "travel_budget_v2" in settings.planner_experiments
        beyond: set[str] = set()   # m387: a must-do their own travel limit kept out: said once, not tried again

        def variant_used(m: Moment) -> bool:
            """m387: a card whose variant the trip already holds (the park breaks are one group) can't be planned
            (dayplan leaves out a used card's variants), so it is never made a day's must-do: found by the gate's
            must-go probe, where the loved Serpentine was asked for after another park break and silently dropped."""
            return bool(m.variant_of) and any(by_ready[u].variant_of == m.variant_of for u in used if u in by_ready)

        def fits_part(cid: str, part: tripdays.Part, day: date) -> bool:
            wd, ds = day.strftime("%a").lower(), day.isoformat()
            lo, hi = tripdays.mins(part.start_time), tripdays.mins(part.end_time)
            m = by_ready.get(cid)
            return bool(m and cid not in body.exclude and cid not in used and cid not in beyond and not variant_used(m)
                        and m.open_on(wd, ds)
                        and (budget is None or (m.cost_gbp or 0) <= budget)
                        and dayplan.fits_day(dayplan.candidate_for(m, 0.0, wd, ds), lo, hi) and (
                            part.toward is None or ((pt := m.start()) and tripdays.on_the_way(pt, part.start,
                                                                                               part.toward))))

        def must_go_for(part: tripdays.Part, day: date) -> str | None:
            """m387: the first place the traveller asked for that the trip hasn't planned yet and this stretch can
            hold: the day's must-do, ahead of a place they loved (one a day, as loved places are)."""
            return next((cid for cid in must_go_ids if fits_part(cid, part, day)), None)

        def loved_for(part: tripdays.Part, day: date) -> str | None:
            """m331 (Abram: "preserve strong preferences"): a place they loved that the trip hasn't been to yet, open
            and fitting this stretch of the day and its budget, is that day's must-do, one a day, so a trip holds
            each loved place once where it can (the family's and Margaret's Uber Boat, Sam's Borough Market). The
            planner leaves a must-do out if it can't fit the day."""
            wd, ds = day.strftime("%a").lower(), day.isoformat()
            lo, hi = tripdays.mins(part.start_time), tripdays.mins(part.end_time)
            for ids in loved_sets:
                if set(ids) & used:
                    continue
                for cid in ids:
                    if cid in beyond:   # m387: their own travel limit kept it out on an earlier day
                        continue
                    m = by_ready.get(cid)
                    if m and variant_used(m):   # m387: its variant is already in the trip, so it can't be planned
                        continue
                    if m and cid not in body.exclude and m.open_on(wd, ds) and (budget is None or (m.cost_gbp or 0) <= budget) \
                            and dayplan.fits_day(dayplan.candidate_for(m, 0.0, wd, ds), lo, hi) and (
                            part.toward is None or ((pt := m.start()) and tripdays.on_the_way(pt, part.start, part.toward))):
                        return cid
            return None

        def blocks_for(i: int) -> tuple[dayplan.Block, ...]:
            d = own_days.get(i)
            return tuple(dayplan.Block(b.kind, tripdays.mins(b.start), tripdays.mins(b.end), b.location,
                                       b.kind == "plans" and b.meal)
                         for b in (d.mine if d else []) if tripdays.mins(b.start) < tripdays.mins(b.end))

        def xp_note(entry: dict) -> None:   # m376: what each planner experiment did, counts and card ids only
            experiments.log.info("experiment %s: %s", entry.get("rule"), entry, extra={"experiment": entry})

        def over_of(stops: list[dict], brief: dayplan.Brief) -> int:
            """m333: travel past the pace's target; m387 (`travel_budget_v2`): the journeys to the places they asked
            for are the accepted exception, so they aren't counted as wrong."""
            return dayplan.travel_over(stops, brief.pace, brief.must_go if brief.travel_v2 else (),
                                       steep=brief.travel_v2 and brief.travel_steep)

        def excess_of(stops: list[dict], brief: dayplan.Brief, part: tripdays.Part) -> int:
            early = tripdays.mins(part.end_time) - max(tripdays.mins(st["depart"]) for st in stops)
            return max(0, early - dayplan.EARLY_MAX_MIN) + dayplan.avoidable_wait(
                stops, brief.start_time, by_ready, brief.end_time, brief.weekday, brief.date) + \
                over_of(stops, brief)

        def runs_of(stops: list[dict], brief: dayplan.Brief) -> list[int]:
            import copy
            trial = copy.deepcopy(stops)
            dayplan.state_free_time(trial, brief.start_time, by_ready, brief.end_time, brief.weekday, brief.date)
            return experiments.activity_runs(trial, by_ready, dayplan.feel_word)

        def recover(best: tuple, want: str | None, part: tripdays.Part, pool: list[Moment], view, day: date) -> tuple:
            """m376 (the `recovery` experiment): if the plan's longest run of activity passes the person's need, plan
            a restful place into it (the one nearest the middle of the day's route), keeping the loved place. The new
            plan is kept only if it meets the need, adds no route defect and is no more than BACK_EXCESS_MAX minutes
            worse on what's wrong with it."""
            need = experiments.recovery_need(user.profile, day_feel, kids)
            if need is None:
                return best
            plan, stops, head, excess, brief, outlook = best
            runs = runs_of(stops, brief)
            if not runs or max(runs) <= need:
                return best
            planned = {st["moment_id"].split("#")[0] for st in stops}
            mid = stops[len(stops) // 2].get("pin") or {}
            def dist(m):
                q = m.start()
                return experiments._km(Point(**mid), q) if mid and q else 99.0
            rec = {"date": day.isoformat(), "rule": "recovery", "need": need, "longest": max(runs)}
            util = lambda sts: sum(st["predicted"] for st in sts  # noqa: E731
                                   if st.get("rateable") and st.get("predicted") is not None)
            u0, ok, tried = util(stops), [], []
            for brk in sorted(experiments.break_candidates(pool, used | planned, dayplan.feel_word),
                              key=dist)[:experiments.RECOVERY_TRIES]:
                # m380: with RECOVERY_EXTRA_SLOT, the break is an extra stop (a rest isn't one of the places asked)
                b2 = (replace(brief, stops=brief.stops + 1) if experiments.RECOVERY_EXTRA_SLOT else brief)
                plan2, stops2, head2 = personal_day(
                    s, user, p, b2, pool, familiar=False, exclude=sorted(used), keep=[brk.id],
                    must_do=want if want in {m.id for m in pool} else None, post=post, feelings=feelings or None,
                    fallback=False, travel=view, children=kids)
                if brk.id not in {st["moment_id"].split("#")[0] for st in stops2} or \
                        not any(st["rateable"] for st in stops2):
                    tried.append({"break": brk.id, "why": "not planned"})
                    continue
                runs2 = runs_of(stops2, brief)
                ex2 = excess_of(stops2, brief, part)
                defect = bool(dayplan.backtracks(stops2, loved_cards) or dayplan.on_ride_course(
                    stops2, by_ready, loved_cards)) and not bool(dayplan.backtracks(stops, loved_cards) or
                                                                 dayplan.on_ride_course(stops, by_ready, loved_cards))
                loss = round(u0 - util(stops2), 3)
                why = ("run still long" if max(runs2, default=0) > need else "route defect" if defect else
                       "more wrong" if ex2 > excess + BACK_EXCESS_MAX else
                       "enjoyment lost" if loss > experiments.RECOVERY_LOSS_MAX else None)
                tried.append({"break": brk.id, "why": why or "fits", "loss": loss})
                if why is None:
                    ok.append((loss, brk.id, max(runs2, default=0), (plan2, stops2, head2, ex2, brief, outlook)))
            if ok:
                loss, bid, after, chosen = min(ok, key=lambda x: x[0])
                if outlook:
                    chosen[2]["weather"] = outlook.out()
                xp_note({**rec, "break": bid, "kept": True, "longest_after": after, "loss": loss, "tried": tried})
                return chosen
            xp_note({**rec, "kept": False, "tried": tried})
            return best

        def add_coffee(best: tuple, want: str | None, part: tripdays.Part, pool: list[Moment], view, day: date,
                       requested: bool = False) -> tuple:
            """A sit-down coffee at a real venue near the day's route (data/coffee.yaml; the venue's own seating, hours
            and price). m384 (Abram): it is a rest, never an attraction, so it is never judged by an attraction's score.
            - `requested` (experiment `coffee`, the traveller asked for one): tried on any day with a place in it;
            - otherwise (experiment `coffee_auto`, off unless shown sensible): only on a Relaxed day whose activity runs
              past three hours without a confirmed break.
            Either way it is kept only if it adds no artificial travel (at most COFFEE_TRAVEL_MAX minutes more) or
            waiting, no route defect, no more than BACK_EXCESS_MAX minutes of what's wrong with the day, and the other
            places lose at most D113's tolerance (RECOVERY_LOSS_MAX); an automatic one must also bring the run within
            three hours. Otherwise the day stays as it was, and a request says why."""
            from . import breaks, coffee
            plan, stops, head, excess, brief, outlook = best

            def longest_of(sts: list[dict]) -> int:   # the gate's measure, on the day as it is finally shown
                import copy
                trial = copy.deepcopy(sts)
                dayplan.state_free_time(trial, brief.start_time, by_ready, brief.end_time, brief.weekday, brief.date)
                return breaks.longest_run(trial)
            longest = longest_of(stops)
            if not requested and longest <= coffee.RELAXED_LIMIT:
                return best
            if any(st["moment_id"].startswith("coffee@") for st in stops):
                return best
            pins = [Point(**st["pin"]) for st in stops if st.get("pin")]
            if not pins:
                return best
            # m399 (Abram, Batch 20): the coffee goes inside the day's longest stretch of activity, so it is the stretch
            # that is searched (its places' neighbourhood, its middle), and a plan that puts it anywhere else is refused
            import copy
            trial0 = copy.deepcopy(stops)
            dayplan.state_free_time(trial0, brief.start_time, by_ready, brief.end_time, brief.weekday, brief.date)
            stretch = coffee.longest_stretch(trial0)
            if stretch is None or len(stretch["keys"]) < 2:
                if requested:   # nothing to break: the lunch already splits the day's places
                    head.setdefault("summary", []).append(
                        "No sit-down coffee today: the day has no stretch of two or more places without a break to "
                        "put one in.")
                return best
            in_run = [Point(**st["pin"]) for st in stops if st.get("pin") and
                      (st.get("key") or st["moment_id"]) in stretch["keys"]] or pins
            mid = in_run[len(in_run) // 2]
            at = lambda v: Point(lat=v.lat, lon=v.lon)  # noqa: E731
            lo_, hi_ = tripdays.mins(stretch["start"]), tripdays.mins(stretch["end"])
            open_in = lambda v: any(a < hi_ and lo_ < b - coffee.COFFEE_MIN   # noqa: E731
                                    for a, b in coffee.windows(v, brief.weekday, brief.date))
            near = sorted((v for v in coffee.venues() if open_in(v)
                           and min(experiments._km(q, at(v)) for q in in_run) <= coffee.NEAR_KM),
                          key=lambda v: experiments._km(mid, at(v)))[:coffee.TRIES_REQUESTED]
            rec = {"date": day.isoformat(), "rule": "coffee", "requested": requested, "longest": longest,
                   "stretch": [stretch["start"], stretch["end"]], "venues_near": len(near)}
            travel0 = sum(int(st.get("travel_min") or 0) for st in stops)
            wait0 = dayplan.avoidable_wait(stops, brief.start_time, by_ready, brief.end_time, brief.weekday, brief.date)
            util = lambda sts: sum(st["predicted"] for st in sts  # noqa: E731
                                   if st.get("rateable") and st.get("predicted") is not None)
            u0, ok, tried = util(stops), [], []
            for v in near:
                plan2, stops2, head2 = personal_day(
                    # worker C's review: the coffee is a stop of its own, never one of the places the person asked for
                    s, user, p, replace(brief, coffee=(v.id,), stops=brief.stops + 1), pool, familiar=False,
                    exclude=sorted(used),
                    keep=[f"coffee@{v.id}"], must_do=want if want in {m.id for m in pool} else None, post=post,
                    feelings=feelings or None, fallback=False, travel=view, children=kids)
                if f"coffee@{v.id}" not in {st["moment_id"] for st in stops2} or not any(st["rateable"] for st in stops2):
                    tried.append({"venue": v.id, "why": "not planned", "status": plan2.status})
                    continue
                after = longest_of(stops2)
                ex2 = excess_of(stops2, brief, part)
                defect = bool(dayplan.backtracks(stops2, loved_cards) or dayplan.on_ride_course(
                    stops2, by_ready, loved_cards)) and not bool(dayplan.backtracks(stops, loved_cards) or
                                                                 dayplan.on_ride_course(stops, by_ready, loved_cards))
                loss = round(u0 - util(stops2), 3)
                more_travel = sum(int(st.get("travel_min") or 0) for st in stops2) - travel0
                more_wait = dayplan.avoidable_wait(stops2, brief.start_time, by_ready, brief.end_time, brief.weekday,
                                                   brief.date) - wait0
                why = ("outside the longest stretch" if not coffee.splits_stretch(stretch, stops2) else
                       "run still long" if not requested and after > coffee.RELAXED_LIMIT else
                       "run no shorter" if after > longest else
                       "route defect" if defect else
                       "artificial travel" if more_travel > coffee.COFFEE_TRAVEL_MAX else
                       "artificial waiting" if more_wait > 0 else
                       "more wrong" if ex2 > excess + BACK_EXCESS_MAX else
                       "the other places lose" if loss > experiments.RECOVERY_LOSS_MAX else None)
                tried.append({"venue": v.id, "why": why or "fits", "loss": loss, "longest_after": after,
                              "more_travel": more_travel, "more_wait": more_wait})
                if why is None:
                    ok.append((loss, v.id, after, (plan2, stops2, head2, ex2, brief, outlook)))
            if ok:
                loss, vid, after, chosen = min(ok, key=lambda x: x[0])
                if outlook:
                    chosen[2]["weather"] = outlook.out()
                for st in chosen[1]:   # said on the stop: where it sits, and that no food preference is known (D123)
                    if st["moment_id"] == f"coffee@{vid}":
                        st.setdefault("notes", []).append(
                            f"Placed inside your longest stretch without a break ({stretch['start']}-{stretch['end']}). "
                            + coffee.DIET_LINE)
                xp_note({**rec, "venue": vid, "kept": True, "longest_after": after, "loss": loss, "tried": tried})
                return chosen
            xp_note({**rec, "kept": False, "tried": tried})
            if requested:   # m384: the traveller asked: the plan says why there's no coffee, never silently
                span = f"{stretch['start']}-{stretch['end']}"
                head.setdefault("summary", []).append(
                    f"No sit-down coffee today: none of the cafés with checked seating fits inside your longest "
                    f"stretch without a break ({span}) without adding travel or waiting. A coffee elsewhere in the "
                    "day wouldn't break that stretch, so none is added." if near else
                    f"No sit-down coffee today: we don't yet have a café with checked seating that is open and near "
                    f"your longest stretch without a break ({span}).")
            return best

        def discover(stops: list[dict], pool: list[Moment], brief: dayplan.Brief, view, part: tripdays.Part, day: date,
                     i: int) -> list[dict]:
            """m399: the day's optional discoveries (suggestions.py), from places not in the plan. Reads the finished
            stops, changes nothing: the plan is as it would be without `discovery_offer`."""
            t_ = traveller_for(s, user, p, children=tuple(kids or ()), budget_gbp=budget)
            d_ = match_engine.Day(weekday=brief.weekday, date=brief.date,
                                  temp_c=brief.temp_c, rain_prob=brief.rain_prob)
            know_ = place_knowledge(brief.date)
            if getattr(app.state, "checked_cards", None) is None:
                app.state.checked_cards = load_checked("london", settings.data_dir).get("cards", {})
            seen: dict[str, object] = {}

            def judge(m: Moment):
                if m.id not in seen:
                    seen[m.id] = match_engine.match(p, t_, m, d_, amap=app.state.amap, know=know_,
                                                    checked=app.state.checked_cards.get(m.id))
                return seen[m.id]
            b_ = p.b_person(post.mean)
            fields_, cond_ = person_fields(user), Conditions(brief.temp_c, brief.rain_prob)
            swipes_ = [(sw.item, sw.reaction) for sw in user.swipes if f"place:{sw.item}" not in corrected(user)]
            pen_ = dayplan.similar_penalties(ready, swipes_, app.state.swipe_cards, know_)

            def utility(m: Moment) -> float:
                asp = app.state.amap.match(m, fields_) if app.state.amap else 0.0
                return float(p.vector(moment_features(m, cond_, aspiration_match=asp)) @ b_) - pen_.get(m.id, 0.0)
            floor_ = p.cutpoints["rating"][1]
            found = suggestions.suggest(
                stops, pool=pool, planned={st["moment_id"].split("#")[0] for st in stops}, used=set(used),
                exclude=set(body.exclude), cards=by_ready, kinds=app.state.card_kinds, classify=judge,
                utility=utility, p_good=lambda u: explain.p_good(p.scales["rating"], floor_, u), view=view,
                start=part.start, start_time=part.start_time, end_time=part.end_time, weekday=brief.weekday,
                date=brief.date, budget_gbp=budget, variant_taken=variant_used)
            for d in found:   # how the traveller takes one up: the trip day, and the card
                d["accept"] = {"day": i, "moment_id": d["moment_id"], "endpoint": "/v1/me/trips/days/accept"}
            return found

        def more_time(best: tuple, want: str | None, tag: str, part: tripdays.Part, extra_max: int, own: int,
                      want0: str | None, pool: list[Moment], tries) -> tuple[tuple, str | None]:
            """m372 (searchtime.py): a stretch whose plan still has searchtime.MIN_EXCESS minutes wrong after the usual
            search, and whose problem is complex, is searched again at 2× and then 3× the usual time (at most
            MAX_SEARCH_S a search). A step's plan is kept only if it lowers what's wrong, the next step runs only if
            this one did, and the request stops escalating after REQUEST_MAX_S. Logged, counts only."""
            _, stops, _, excess, brief, _ = best
            end = tripdays.mins(part.end_time)
            left = [m for m in pool if m.id not in used]
            sig = searchtime.Signals(
                excess=int(excess),
                early=max(0, end - max(tripdays.mins(st["depart"]) for st in stops) - dayplan.EARLY_MAX_MIN),
                wait=dayplan.avoidable_wait(stops, brief.start_time, by_ready, brief.end_time, brief.weekday,
                                            brief.date),
                travel_over=over_of(stops, brief), stops=part.stops,
                tries_max=part.stops + (0 if tag == "before" or own else extra_max), candidates=len(left),
                timed=sum(1 for m in left if any(e - s - (m.duration_min() or 0) <= searchtime.FIXED_SLACK_MIN
                                                 for s, e in m.windows(brief.weekday, brief.date))),
                must_do=want0 is not None, own_blocks=own,
                travel_budget=bool(brief.pace and dayplan.PACE_TRAVEL_BUDGET.get(brief.pace)),
                minutes=end - tripdays.mins(part.start_time))
            rec = searchtime.Record(part=tag, base_s=settings.planner_time_limit_s, signals=sig)
            rec.escalate, rec.reason = searchtime.complex_enough(sig)
            def defects(st: list[dict]) -> bool:
                """The route checks applied after the search (m353, m360), and a stop on a ride's own course the
                same day judged by its pin, as the London gate's G12 does (the solver's own rule reads the end
                point; measured: the family's longer search found a day the two disagree on)."""
                return bool(dayplan.backtracks(st, loved_cards) or dayplan.meals_close(st, app.state.card_kinds)
                            or dayplan.on_ride_course(st, by_ready, loved_cards))
            def enjoyment(st: list[dict]) -> float:   # the person's own predicted utility over the stretch's places
                return sum(float(x.get("predicted") or 0.0) for x in st if x.get("rateable"))
            # m374 (Abram: "Never make days longer simply by adding weaker recommendations"): a longer search's plan
            # is also not kept if it lowers the stretch's total predicted enjoyment
            best, want = searchtime.escalate(rec, best, want, tries, t_request,
                                             worse=lambda c, b: (defects(c[1]) and not defects(b[1]))
                                             or enjoyment(c[1]) < enjoyment(b[1]) - 1e-9)
            rec.emit()
            return best, want

        def fill(part: tripdays.Part, day: date, i: int, label: str, tag: str,
                 mine: tuple[dayplan.Block, ...] = (), relaxed: bool = False,
                 earlier: int = 0) -> tuple[dict, list[dict]] | None:
            """Plan one stretch of the day, trying one stop fewer if the planner can't fit them all. m200: `mine` is
            the person's own time, planned around. m326 (the London gate, G2): a stretch that would end more than
            EARLY_MAX_MIN before its end time tries up to EXTRA_PLACES_MAX more places, so the person's places a day are a pace,
            not where the day stops; the first that fills the stretch is kept, else the one that ends latest."""
            # m346: the extra places follow the day feel: none for relaxed, up to 2 for balanced, up to 4 for full,
            # strong matches only (m335) and within the pace's journeys (m333)
            extra_max = EXTRA_BY_FEEL[day_feel]
            more = () if tag == "before" or mine else tuple(part.stops + k for k in range(1, extra_max + 1))
            # m387: a place they asked for comes first; else a place they loved, as before
            # m396 `loved_choice` (experiment, "Don't convert Loved into Must-go"): only a place they asked for is the
            # day's must-do; a loved place competes on its own value (`loved_value` gives it one)
            want0 = None if tag == "before" or mine else (
                must_go_for(part, day)
                or (None if "loved_choice" in settings.planner_experiments else loved_for(part, day)))
            # m387: their own maximum for the day, less what an earlier stretch of the day already travelled
            cap = None if hard is None else max(0, hard - earlier)
            limit_hit: list[str] = []   # the day's must-do their limit kept out

            view = est.for_day(day, part.start_time) if isinstance(est, TflTravel) else est
            pool = ready if part.toward is None else [   # D122: the place on the way really is on the way
                m for m in ready if (pt := m.start()) and tripdays.on_the_way(pt, part.start, part.toward)]
            xp = settings.planner_experiments
            # m378 `history_heavy`: an explicit history-heavy day (body.history_day) keeps the kinds rule on
            hist_heavy = {"history", "history_heavy"} <= xp and body.history_day
            # m384 (`full_discovery`, Abram: "Full days may use Good Discovery as the lowest automatically eligible
            # recommendation class"): the match engine's class for each place this day; only a must-go, strong match
            # or good discovery may be an extra place on a Full day. Balanced and Relaxed days are unchanged
            extra_ok, cls_ = None, {}
            if "full_discovery" in xp and day_feel == "full" and not mine:
                t_ = traveller_for(s, user, p, children=tuple(kids or ()), budget_gbp=budget)
                d_ = match_engine.Day(weekday=day.strftime("%a").lower(), date=day.isoformat())
                know_ = place_knowledge(day.isoformat())
                if getattr(app.state, "checked_cards", None) is None:
                    app.state.checked_cards = load_checked("london", settings.data_dir).get("cards", {})
                cls_ = {m.id: match_engine.match(p, t_, m, d_, amap=app.state.amap, know=know_,
                                                 checked=app.state.checked_cards.get(m.id)).cls for m in pool}
                extra_ok = frozenset(k for k, c in cls_.items() if c in ("must_go", "strong_match", "good_discovery"))
                xp_note({"date": day.isoformat(), "rule": "full_discovery",
                         "classes": {c: sum(v == c for v in cls_.values()) for c in match_engine.CLASSES}})
            # m380 `history_similar`: near-copies only (it takes the place of `history_kinds` when both are named)
            hist_groups = (tuple(sorted(experiments.history_similar_groups().items()))
                           if "history" in xp and "history_similar" in xp else
                           tuple(sorted(experiments.history_groups().items()))
                           if "history" in xp and ("history_kinds" in xp or hist_heavy) else ())
            if "anchor" in xp and want0 and want0 in by_ready:   # m376: build the stretch around the loved place
                pool, info = experiments.anchor_pool(pool, by_ready[want0], part.start, view)
                xp_note({"date": day.isoformat(), "part": tag, "rule": "anchor", "card": want0, **info})
            geo = None
            if "anchor_soft" in xp and want0 and want0 in by_ready:   # m376: or keep every place, nearer ones favoured
                geo, info = experiments.anchor_penalty(pool, by_ready[want0], part.start, view)
                xp_note({"date": day.isoformat(), "part": tag, "rule": "anchor_soft", "card": want0, **info})

            def travel_of(sts: list[dict]) -> int:
                return sum(int(st.get("travel_min") or 0) for st in sts)

            # m403 `value_choice` (experiment): the tries are compared by what the day is worth to the person, not by
            # the fewest minutes wrong: each place's appeal over the bar an extra place must clear, less every
            # journey in full (dayplan.PlanNotes.choice_value). The bar follows the day feel (experiments.EXTRA_BAR_P)
            by_value = "value_choice" in xp and tag != "before" and not mine
            bar_p = {**experiments.EXTRA_BAR_P, **(settings.extra_bar_p or {})}[day_feel] if by_value else None
            extra_top = (settings.extra_top or experiments.EXTRA_TOP) if "extra_top" in xp else None
            # m403: the seated rests a try may be planned without (never one they asked for by name, nor the
            # day's loved place), and those some try of this stretch planned
            rest_out = {m.id for m in pool if (m.feel_word or "") == "Resting"} - set(must_go_ids) - {want0} \
                if by_value else set()
            rest_seen: set[str] = set()

            def tries(base_s: float) -> tuple[tuple | None, str | None]:
                """The stretch's stop counts, each searched for base_s (the extra tries for half): the best plan, and
                the loved place still asked for."""
                best, want = None, want0
                rest_seen.clear()
                for n in dict.fromkeys((part.stops, *more, part.stops - 1)):
                    if n < 1 or (best is not None and n < part.stops):
                        continue
                    # m331: no excess left: keep it. m403 (`value_choice`): every try is looked at, because the
                    # fullest day isn't the aim
                    if best is not None and n > part.stops and best[3] <= 0 and not by_value:
                        break
                    # m326: an extra place never takes what the trip's later days need (their places a day, each)
                    if n > part.stops and len(ready) - len(used) - n < (total - i - 1) * body.stops_per_day:
                        break
                    best, want = one(n, base_s, best, want)
                # m403 (`value_choice`): a seated rest never takes one of the places they asked for. Where a try
                # of this stretch spent a stop on a rest and no try holds the places asked for (the tries with
                # more stops, which nothing obliges to fill, came back no fuller), the day as asked is planned
                # once more with the rests left out. It is kept only if it holds more of the places asked for
                # (`better_day`); not kept, it says nothing about the day they get, so the loved place still
                # asked for and the note that their limit kept it out stay as the kept tries left them
                if by_value and best is not None and rest_seen and \
                        best[0].choice_places < (best[4].base_stops or part.stops):
                    hit = list(limit_hit)
                    again, want2 = one(part.stops, base_s, best, want, no_rest=True)
                    if again is best:
                        limit_hit[:] = hit
                    else:
                        best, want = again, want2
                return best, want

            def one(n: int, base_s: float, best: tuple | None, want: str | None,
                    cap: int | None = cap, probe: bool = False, no_rest: bool = False) -> tuple[tuple | None, str | None]:
                """One stop count's search: the better of `best` and this plan, by what's still wrong with it."""
                outlook = app.state.forecast.for_window(day, part.start_time, part.end_time)   # Stage 1
                # m326: the extra tries search for half as long, so a trip still plans in seconds
                limit = base_s if n <= part.stops else base_s / 2
                brief = dayplan.Brief(start_name=part.start_name, start=part.start, start_time=part.start_time,
                                      end_time=part.end_time, stops=n, budget_gbp=budget, day_label=label,
                                      weekday=day.strftime("%a").lower(), date=day.isoformat(), time_limit_s=limit,
                                      extra=n > part.stops,   # m329: an extra place is a genuine match only
                                      extra_bonus=EXTRA_BONUS_BY_FEEL[day_feel], extra_ok=extra_ok,
                                      # m333: and beyond the places they asked for (a stretch's stops count
                                      # lunch too), a strong one
                                      base_stops=part.stops - (1 if part.lunch and dayplan.spans_lunch(
                                          tripdays.mins(part.start_time), tripdays.mins(part.end_time)) else 0),
                                      pace=(user.profile or {}).get("activity") or "unstated",   # m331: journey costs by pace
                                      # m349: the sunset for that date where the trip is
                                      sunset=sunset(day, dest.lat, dest.lon, SUN_TZ.get(dest.country_code,
                                                                                        "Europe/London")),
                                      mine=mine, relaxed=relaxed,
                                      # m376: the `history` experiment's personal cap (else D127's two)
                                      max_theme=experiments.history_cap(user.profile, body.history_day)
                                      if "history" in settings.planner_experiments else 2,
                                      history_groups=hist_groups if hist_groups and experiments.history_cap(
                                          user.profile, body.history_day) > 2 else (),
                                      history_adjacent=hist_heavy, daylight="daylight" in xp,
                                      fast_search="fast_search" in xp,   # m385
                                      loved_value="loved_value" in xp,   # m396 (experiment)
                                      level_free="level_free" in xp,     # m401 (experiment)
                                      solutions_per_s=(settings.det_solutions_per_s or experiments.DET_SOLUTIONS_PER_S) if "det_search" in xp else None,
                                      fill_fix="fill_fix" in xp,         # m401 (experiment)
                                      rest_not_place="rest_not_place" in xp,   # m404 (experiment)
                                      extra_bar_p=bar_p, extra_top=extra_top,   # m403 (experiments)
                                      travel_max_min=cap, must_go=must_go_ids, travel_v2=v2,   # m387
                                      travel_steep="travel_steep" in xp,
                                      # m201: plans they'll eat during take lunch's place, when they fall in this stretch
                                      lunch=part.lunch and not any(b.meal and dayplan.overlaps_lunch(b) for b in mine),
                                      temp_c=outlook.temp_c if outlook else None,
                                      rain_prob=outlook.rain_prob if outlook else None,
                                      lunch_gbp=daybudget.choose_lunch(budget).gbp)   # m217: lunch fits the budget
                plan, stops, head = personal_day(s, user, p, brief, pool, familiar=False,
                                                 exclude=sorted(used | rest_out) if no_rest else sorted(used),
                                                 must_do=want if want in {m.id for m in pool} else None,
                                                 post=post, feelings=feelings or None, fallback=False, travel=view,
                                                 children=kids, geo_penalty=geo)
                if not probe:
                    rest_seen.update(st["moment_id"] for st in stops if st["moment_id"] in rest_out)
                if want and want not in {st["moment_id"].split("#")[0] for st in stops}:
                    if want in {k.split("#")[0] for k in plan.limit_out} and want not in limit_hit:
                        limit_hit.append(want)   # m387: their own travel limit is why: said on the day
                    want = None   # it didn't fit: the day's other tries go without it
                if outlook:
                    head["weather"] = outlook.out()
                if not any(st["rateable"] for st in stops):   # journey round 2: lunch alone isn't a planned day
                    return best, want
                early = tripdays.mins(part.end_time) - max(tripdays.mins(st["depart"]) for st in stops)
                # m331: what's still wrong with this plan: an early end past EARLY_MAX_MIN, and avoidable waiting
                # mid-day (each wait past FREE_TIME_MIN), minute for minute; m333: and travel past the pace's
                # budget. The extra places are tried while it isn't zero, and the plan with the least is kept.
                excess = max(0, early - dayplan.EARLY_MAX_MIN) + dayplan.avoidable_wait(
                    stops, brief.start_time, by_ready, brief.end_time, brief.weekday, brief.date) + \
                    over_of(stops, brief)   # m333: and travel past the pace's budget
                # m329 (Abram: "near his existing route, without a disproportionate transfer"): a plan with extra
                # places is kept only if no journey in it is longer than the visit it leads to (30 min always allowed)
                if n > part.stops and dayplan.disproportionate(stops, loved_cards):
                    return best, want
                if by_value:
                    # m403: the number of places they asked for is theirs. Of the stretch's tries, the one that
                    # holds the most of that number is kept, and among those that hold it the one worth the most
                    # to the person (experiments.better_day): so the order of the tries doesn't matter, and the
                    # fullest day wins only when it is also the most valuable one. The number is the one they
                    # asked for, not what the first try managed: where that try spends one of its stops on a
                    # seated rest, a try with a stop more that holds every place asked for is kept instead, when
                    # there is one (a Relaxed day has no such tries, and a try can be refused for its journeys)
                    need = brief.base_stops or part.stops
                    took = best is None or experiments.better_day(
                        plan.choice_places, plan.choice_value, best[0].choice_places, best[0].choice_value, need)
                    if not probe:   # a travel-limit probe plans nothing: it isn't one of the stretch's tries
                        # `wrong_min` is what the choice without the experiment goes by: the evaluation counts the
                        # stretches where the two disagree
                        xp_note({"date": day.isoformat(), "part": tag, "rule": "value_choice", "step": "try", "n": n,
                                 "asked": part.stops, "extra": n > part.stops, "places": plan.choice_places,
                                 "need": need, "worth": plan.choice_value, "wrong_min": excess, "took": took,
                                 "no_rest": no_rest})
                    if took:
                        best = (plan, stops, head, excess, brief, outlook)
                    return best, want
                if best is None or excess < best[3]:
                    best = (plan, stops, head, excess, brief, outlook)
                return best, want

            best, want = tries(settings.planner_time_limit_s)
            if settings.planner_adaptive and best is not None:   # m372: more search time, only where it helps
                best, want = more_time(best, want, tag, part, extra_max, len(mine), want0, pool, tries)
            beyond.update(limit_hit)
            if best is None:
                if cap is not None:   # m387: nothing planned: said only when their limit is why (asked once)
                    probe, _ = one(part.stops, settings.planner_time_limit_s / 2, None, want0, cap=None, probe=True)
                    if probe is not None and sum(int(st.get("travel_min") or 0) for st in probe[1]) > cap:
                        limit_notes[(i, tag)] = dayplan.nothing_fits_line(hard)
                return None
            if "recovery" in xp and not mine:   # m376: a real break where activity runs past the person's need
                best = recover(best, want, part, pool, view, day)
            # m353 (G12): a day that crosses London and comes back to where it was loses the place it comes back to,
            # when a day without it is nearly as full (no more than BACK_EXCESS_MAX minutes more of what's still wrong)
            # m353, m360: and a named substantial meal within three hours of another one goes too (dayplan.meals_close)
            # m384 (`meal_route`): the whole sequence is checked, lunch, dinner and coffee included; a slot that comes
            # back is ruled out and the day re-planned around that, so the route is rebuilt, not just the meal moved
            meal_route = True   # m387: approved in Batch 18, always on (the experiment's name is a no-op now)
            if (back := dayplan.backtracks(best[1], loved_cards, meals=meal_route)
                    + dayplan.meals_close(best[1], app.state.card_kinds)) and not mine:
                slots = tuple(b for b in back if "@" in b or "#" in b)
                cards = [b for b in back if b not in slots]
                plan2, stops2, head2 = personal_day(
                    s, user, p, replace(best[4], avoid_slots=slots) if slots else best[4], pool, familiar=False,
                    exclude=sorted(used | set(cards)),
                    must_do=want if want in {m.id for m in pool} and want not in back else None,
                    post=post, feelings=feelings or None, fallback=False, travel=view, children=kids)
                if meal_route:
                    xp_note({"date": day.isoformat(), "rule": "meal_route", "back": list(back),
                             "after": dayplan.backtracks(stops2, loved_cards, meals=True)})
                if any(st["rateable"] for st in stops2) and \
                        not dayplan.backtracks(stops2, loved_cards, meals=meal_route) and \
                        not dayplan.meals_close(stops2, app.state.card_kinds):
                    early2 = tripdays.mins(part.end_time) - max(tripdays.mins(st["depart"]) for st in stops2)
                    excess2 = max(0, early2 - dayplan.EARLY_MAX_MIN) + dayplan.avoidable_wait(
                        stops2, best[4].start_time, by_ready, best[4].end_time, best[4].weekday, best[4].date) + \
                        over_of(stops2, best[4])
                    keep2 = excess2 <= best[3] + BACK_EXCESS_MAX
                    if by_value:
                        # m403 (`value_choice`): the re-plan is still judged by minutes (it removes a route defect),
                        # but it never leaves fewer than the places they asked for (a try with extra places has no
                        # minimum, so its re-plan could). It may still drop an extra place: the place a day crosses
                        # back to is what the fix removes. What it did to the day's places and worth is logged, so
                        # the evaluation can count it
                        fewer2 = not experiments.holds_the_places(
                            plan2.choice_places, best[0].choice_places, best[4].base_stops or part.stops)
                        keep2 = keep2 and not fewer2
                        xp_note({"date": day.isoformat(), "part": tag, "rule": "value_choice", "step": "back_replan",
                                 "kept": keep2, "fewer_places": fewer2,
                                 "places_before": best[0].choice_places, "places_after": plan2.choice_places,
                                 "worth_before": best[0].choice_value, "worth_after": plan2.choice_value})
                    if keep2:
                        if best[5]:
                            head2["weather"] = best[5].out()
                        best = (plan2, stops2, head2, excess2, best[4], best[5])
            # m382: after the back-and-forth fix, which can re-plan the day: the coffee is tried on the day as it stands
            if "coffee" in xp and not mine and body.coffee_break:   # m384: the traveller asked for a coffee break
                best = add_coffee(best, want, part, pool, view, day, requested=True)
            elif "coffee_auto" in xp and not mine and day_feel == "relaxed":   # automatic, only on a long Relaxed run
                best = add_coffee(best, want, part, pool, view, day)
            plan, stops, head, _, brief, outlook = best
            if "discovery_offer" in xp and day_feel == "full" and not mine:
                # m399 (Abram, Batch 20): the plan is final here. The suggestions are worked out from a copy of it,
                # added to the day's header only, and never change a stop (tests/test_discovery_offer.py)
                found = discover(stops, pool, brief, view, part, day, i)
                head["discoveries"] = found
                if found:
                    xp_note({"date": day.isoformat(), "rule": "discovery_offer",
                             "suggested": [d["moment_id"] for d in found]})
                # a Full day that ends early says why; the optional sentence only when a suggestion exists
                if stops and tripdays.mins(part.end_time) - max(tripdays.mins(st["depart"]) for st in stops) \
                        > dayplan.EARLY_MAX_MIN:
                    head.setdefault("summary", []).append(suggestions.EARLY_END_LINE)
                if found:   # said only when a suggestion exists
                    head.setdefault("summary", []).append(suggestions.OFFER_LINE)
            # m384 (`full_discovery`): an extra place that is a good discovery, not a strong match, says so (Abram:
            # "the traveller understands when ODYS suggests a discovery rather than a strong personal match")
            if extra_ok is not None and brief.extra and brief.base_stops:
                places = [st for st in stops if st.get("rateable") and "#" not in str(st.get("key") or "")]
                n_extra = len(places) - brief.base_stops
                for st in sorted((st for st in places if cls_.get(st["moment_id"]) == "good_discovery"
                                  ),
                                 key=lambda st: st.get("predicted") or 0)[:max(0, n_extra)]:
                    st["discovery"] = True
                    st.setdefault("notes", []).append(
                        "Something to discover: added because you chose a Full day. It fits your answers less "
                        "closely than your other stops.")
            # m384 `travel_said`, approved in Batch 18 (m387) and always on (Abram: "A loved place does not make its
            # journey free… the itinerary must explain the consequence"): every journey counts against the pace's
            # travel target, loved or not. m387: the day keeps its travel as structured data (`travel_budget`), and
            # says, apart, a day over its target (and why), the exception of a place they asked for, and a place
            # their own maximum kept out
            rec = dayplan.travel_record(stops, dayplan.PACE_TRAVEL_BUDGET.get(brief.pace) if brief.pace else None,
                                        hard, loved_cards, must_go_ids, earlier_min=earlier)
            head["travel_budget"] = rec
            lines = dayplan.travel_lines(rec, stops, loved_cards, must_go_ids,
                                         [by_ready[c].display_title() for c in limit_hit if c in by_ready])
            if cap is not None and dayplan.counted_stops(stops) < part.stops:
                # m387: a day shorter than asked, said to be the limit's doing only when it is: the same stretch
                # without the limit holds more stops and travels past it (asked once, only on this path)
                probe, _ = one(part.stops, settings.planner_time_limit_s / 2, None, want0, cap=None, probe=True)
                if probe is not None and dayplan.counted_stops(probe[1]) > dayplan.counted_stops(stops) and \
                        sum(int(st.get("travel_min") or 0) for st in probe[1]) > cap:
                    lines.append(dayplan.fewer_line(hard))
            if lines:
                head.setdefault("summary", []).extend(lines)
            if rec["over_target_min"] or limit_hit:
                xp_note({"date": day.isoformat(), "rule": "travel_said", "travel": rec["minutes"],
                         "target": rec["target"], "to_loved": rec["to_loved_min"], "to_must_go": rec["to_must_go_min"],
                         "exception": rec["exception"], "limit_out": limit_hit})
            # m326: the chosen plan, as before
            dayplan.state_free_time(stops, brief.start_time, by_ready,   # G1: no silent wait
                                    brief.end_time, brief.weekday, brief.date)
            head["totals"] = dayplan.plan_totals(stops, app.state.travel)   # m345: the finish after longer stays
            if body.party and (body.party.adults > 1 or body.party.children):   # m356: each traveller and the party
                head["party"] = dayplan.party_breakdown(stops, by_ready, body.party.adults, body.party.children,
                                                        body.party.adult_budgets_gbp, body.party.group_budget_gbp)
            # m346 (G2c): the time left at the end of the day is said as the person's own, with what they can do with it
            if free := dayplan.free_after(stops, brief.end_time, by_ready, brief.weekday, brief.date, day_feel):
                head["free_after"] = free
            used.update(st["moment_id"].split("#")[0] for st in stops if st["rateable"])
            # audit SEC-06: the stay's name is used in the day's wording, and never kept (privacy notice: "its
            # location, never its name")
            row = db.Plan(user_id=user.id, kind="personal", date=day.isoformat(), value=plan.value,
                          stops=kept_stops(stops, hide=stay_named) if stay_named else stops,
                          intent={"trip": True, "day": i, "part": tag, "feelings": feelings,
                                  **({"weather": outlook.out()} if outlook else {})})
            s.add(row)
            s.flush()
            return {**plan_out(row), "stops": public(stops), **head}, stops

        for i in wanted:
            day = body.start_date + timedelta(days=i)
            label = f"{day:%A} {day.day} {day:%B}"
            own = own_days.get(i)
            blocks = blocks_for(i)
            # m200: a day the person marked relaxed has one place fewer (never none), so each stays longer. m346 (Abram:
            # "two places and choose Relaxed. Two excellent experiences finishing at 15:00 can be a successful day"): a
            # relaxed day feel keeps the places they asked for, with longer stays and nothing added
            calm = bool(own and own.relaxed) or day_feel == "relaxed"
            places = max(1, body.stops_per_day - (1 if own and own.relaxed else 0))
            fr = tripdays.frame_day(i, total, cfg, est, stay=start, stay_name=start_name, stay_chosen=body.stay is not None,
                                    day_start=body.day_start, day_end=body.day_end, stops=places,
                                    arrive=arrive, leave=leave, travel_light=body.travel_light)
            legs = list(fr.legs)
            entry = {"index": i, "date": day.isoformat(), "kind": fr.kind, "plan": None, "before": None,
                     "window": None, "title": fr.title, "free_day": bool(own and own.free_day), "day_feel": day_feel,
                     "relaxed": bool(own and own.relaxed),
                     "mine": [{"kind": b.kind, "start": tripdays.hhmm(b.start_min), "end": tripdays.hhmm(b.end_min),
                               "planned": False} for b in blocks]}
            if own and own.free_day:   # m200: nothing planned; the journeys at the ends of the trip still apply
                fr.before, fr.main = None, None
                entry["title"] = "A day that's yours"
            earlier = 0   # m387: the day's travel before the main stretch, against their own maximum
            if fr.before and (got := fill(fr.before, day, i, label, "before")):
                entry["before"] = got[0]
                earlier = sum(int(st.get("travel_min") or 0) for st in got[1])
                leg = tripdays.to_stay_leg(est, got[1][-1], start, start_name, cfg.check_in_min if cfg else 20)
                legs.append(leg)
                ready_at = tripdays.up5(tripdays.mins(leg.arrive) + (cfg.check_in_min if cfg else 20))
                end = tripdays.mins(fr.main.end_time) if fr.main else tripdays.mins(body.day_end)
                n = tripdays.stops_for(ready_at, end, places - 1)
                fr.main = tripdays.Part(start, start_name, tripdays.hhmm(ready_at), tripdays.hhmm(end), n) if n else None
            elif fr.before:   # nothing fitted on the way: go to the stay first, as with bags
                fr = tripdays.frame_day(i, total, cfg, est, stay=start, stay_name=start_name,
                                        stay_chosen=body.stay is not None, day_start=body.day_start,
                                        day_end=body.day_end, stops=places, arrive=arrive, leave=leave,
                                        travel_light=False)
                legs = list(fr.legs)
                entry["title"] = fr.title
            if fr.main:
                entry["window"] = {"start": fr.main.start_time, "end": fr.main.end_time, "stops": fr.main.stops}
                if got := fill(fr.main, day, i, label, "main", blocks, relaxed=calm, earlier=earlier):
                    entry["plan"] = got[0]
                    # m353: what changed against this day's plan before, when the app sends it (one of their own)
                    if (old_id := body.compare_to.get(i)) is not None and (
                            old := s.get(db.Plan, old_id)) is not None and old.user_id == user.id:
                        entry["plan"]["change"] = dayplan.plan_change(old.stops, got[1])
                    # m337: the day's title names its own places; the feel line stays "how the day moves"
                    entry["title"] = reasons.day_title(got[1], {m.id: m for m in ready}, feelings or []) or label
                    planned = {int(st["moment_id"][4:st["moment_id"].index("@")])
                               for st in got[1] if st["moment_id"].startswith("mine")}
                    for k, b in enumerate(entry["mine"]):
                        b["planned"] = k in planned
                    if fr.leave_leg and not fr.day_trip:   # the last day: back for the bags, then away
                        legs.append(tripdays.back_leg(est, got[1][-1], start, start_name))
            if note := limit_notes.get((i, "main")) or limit_notes.get((i, "before")):
                entry["travel_note"] = note   # m387: said on the day, never a silent empty day
            if not entry["title"]:
                entry["title"] = (entry["before"] or {}).get("feel_line") or "A free day: nothing new fits it yet"
            if fr.leave_leg:
                legs.append(fr.leave_leg)
            entry["legs"] = [leg.out() for leg in legs]
            out.append(entry)
        s.add(db.Event(user_id=user.id, name="trip_days",
                       props={"nights": body.nights, "planned": sum(e["plan"] is not None for e in out),
                              "stay": body.stay is not None, "feelings": ",".join(feelings),
                              # D122: how the person shapes their days (never where or when they travel)
                              "by": arrive.mode if arrive else "none", "light": body.travel_light,
                              "places": body.stops_per_day, "hours": mins_between(body.day_start, body.day_end),
                              # m200: how many days keep time for the person (never what for, or when)
                              "own_time": sum(bool(d.mine) for d in body.personal),
                              "free_days": sum(d.free_day for d in body.personal),
                              "relaxed": sum(d.relaxed for d in body.personal), "day_feel": day_feel}))
        s.commit()
        return {"total_days": total, "days": out, "start": start_name, "day_feel": day_feel,
                "used": sorted(used)}   # sent back as `exclude` when planning the later days

    @app.post("/v1/me/trips/days/accept", status_code=201)
    def accept_suggestion(body: AcceptSuggestionIn, user: db.User = Depends(current_user),
                          s: Session = Depends(session), p: PopulationModel = Depends(pop)):
        """m399 (Abram, Batch 20): the traveller takes up an optional discovery from a day (experiment
        `discovery_offer`, Brain only: no app shows suggestions yet). The day is calculated again from the trip's own
        request, with the card as a place they asked for, so the new day is a real itinerary (opening hours, journeys,
        budget, the same rules) and not the old one with a stop pushed in. It says whether the card made it, and
        against the plan the day had (`plan_id`): what left, what moved by 10 minutes or more, when the day now ends,
        and the cost and travel. Nothing about the other days changes."""
        if "discovery_offer" not in settings.planner_experiments:
            raise HTTPException(404, "not found")
        old = s.get(db.Plan, body.plan_id) if body.plan_id is not None else None
        if body.plan_id is not None and (old is None or old.user_id != user.id):
            raise HTTPException(404, "no such plan")
        trip = body.trip.model_copy(update={
            "days": [body.day], "must_go": list(dict.fromkeys([*body.trip.must_go, body.moment_id])),
            "compare_to": {body.day: body.plan_id} if old is not None else {}})
        got = trip_days(trip, user, s, p)
        entry = next((d for d in got["days"] if d["index"] == body.day), None)
        if entry is None:
            raise HTTPException(422, "that day can't be planned")
        new = s.get(db.Plan, entry["plan"]["id"]) if entry.get("plan") else None
        included = bool(new) and any(st.get("rateable") and st["moment_id"].split("#")[0] == body.moment_id
                                     for st in new.stops)
        out = {"accepted": body.moment_id, "included": included, "day": entry}
        if not included:
            out["note"] = ("It no longer fits once the day is calculated again with it (opening hours, journeys or "
                           "your limits), so the day is planned without it.")
        if old is not None and new is not None:
            base = lambda st: st["moment_id"].split("#")[0]   # noqa: E731
            now = {base(st): st for st in new.stops if st.get("rateable")}
            was = [st for st in old.stops if st.get("rateable")]
            end = lambda sts: max((dayplan.parse_hhmm(st["depart"]) for st in sts), default=0)   # noqa: E731
            out["changes"] = {
                **dayplan.plan_change(old.stops, new.stops),
                "dropped": [base(st) for st in was if base(st) not in now],
                "moved": [base(st) for st in was if base(st) in now and dayplan.parse_hhmm(now[base(st)]["arrive"])
                          - dayplan.parse_hhmm(st["arrive"]) >= suggestions.MOVED_MIN],
                "ends_later_min": max(0, end(new.stops) - end(old.stops))}
        return out

    # ---- group trips (m358) ---------------------------------------------------------------
    GROUP_MAX = 6
    LABELS = [f"Member {c}" for c in "ABCDEF"]

    def _group_for(s: Session, gid: int, user: db.User) -> tuple[db.GroupTrip, db.GroupMember]:
        """The trip and the caller's own membership; a trip they're not in is "not found", never "forbidden"."""
        g = s.get(db.GroupTrip, gid)
        me = next((m for m in (g.members if g else []) if m.user_id == user.id), None)
        if g is None or me is None:
            raise HTTPException(404, "no such group trip")
        return g, me

    def _group_view(g: db.GroupTrip, me: db.GroupMember) -> dict:
        """What a member sees: the days, and the members by label (whether each agreed to be named), never anyone's
        answers. The invite code only for the organiser, who shares it."""
        return {"id": g.id, "settings": g.settings, "you": me.label,
                "code": g.code if g.owner_id == me.user_id else None,
                "members": [{"label": m.label, "you": m.user_id == me.user_id, "named": m.shares_preferences}
                            for m in sorted(g.members, key=lambda m: m.label)]}

    @app.post("/v1/me/groups", status_code=201)
    def create_group(body: GroupTripIn, user: db.User = Depends(current_user), s: Session = Depends(session)):
        """m358 (Abram, 25 Nov: "Include actual collaborative trip creation with separate adult accounts"): an organiser
        starts a shared trip and gets a code to send to friends. Friends only: no strangers, no matching."""
        code = secrets.token_hex(4).upper()
        g = db.GroupTrip(owner_id=user.id, code=code, settings={"start_date": body.start_date.isoformat(),
                                                                "nights": body.nights, "per_day": body.per_day})
        s.add(g)
        s.flush()
        me = db.GroupMember(trip_id=g.id, user_id=user.id, label=LABELS[0], shares_preferences=body.share_preferences)
        s.add(me)
        s.commit()
        s.refresh(g)
        return _group_view(g, me)

    @app.get("/v1/me/groups")
    def my_groups(user: db.User = Depends(current_user), s: Session = Depends(session)):
        """m358: the shared trips this person is in, newest first, so the app can show them again after a restart."""
        mine = sorted((m.trip_id for m in user.group_memberships), reverse=True)
        out = []
        for gid in mine:
            g, me = _group_for(s, gid, user)
            out.append(_group_view(g, me))
        return {"groups": out}

    @app.post("/v1/me/groups/join", status_code=201)
    def join_group(body: GroupJoinIn, user: db.User = Depends(current_user), s: Session = Depends(session)):
        """m358: a friend joins with the code, from their own account, agreeing that their own answers help plan this
        trip; they choose whether the plan may name them. Joining twice changes nothing."""
        g = s.scalar(select(db.GroupTrip).where(db.GroupTrip.code == body.code))
        if g is None:
            raise HTTPException(404, "no group trip has that code")
        me = next((m for m in g.members if m.user_id == user.id), None)
        if me is None:
            if len(g.members) >= GROUP_MAX:
                raise HTTPException(409, f"a group trip holds {GROUP_MAX} people")
            used = {m.label for m in g.members}
            me = db.GroupMember(trip_id=g.id, user_id=user.id, label=next(x for x in LABELS if x not in used),
                                shares_preferences=body.share_preferences)
            s.add(me)
            s.commit()
            s.refresh(g)
        return _group_view(g, me)

    @app.get("/v1/me/groups/{gid}")
    def get_group(gid: int, user: db.User = Depends(current_user), s: Session = Depends(session)):
        g, me = _group_for(s, gid, user)
        return _group_view(g, me)

    @app.post("/v1/me/groups/{gid}/plan")
    def plan_group(gid: int, user: db.User = Depends(current_user), s: Session = Depends(session),
                   p: PopulationModel = Depends(pop)):
        """m358: the shared days from every member's own answers (group.py: fair by the product of everyone's chances,
        nobody's no overruled, the smallest budget, the slowest stated pace). Each stop says who it suits by label
        only for members who agreed, else counted (m354); each member sees only their own share of favourites."""
        from . import group as grp
        from .catalogue import load_catalogue
        from .discovery import Scorer
        g, me = _group_for(s, gid, user)
        if len(g.members) < 2:
            raise HTTPException(422, "a group trip plans once a friend has joined")
        if getattr(app.state, "group_catalogue", None) is None:   # read once; a moments reload clears it
            app.state.group_catalogue = [x for x in load_catalogue()
                                         if x.status == "ready" and x.id.startswith("xp:gb:london:")]
        cands = app.state.group_catalogue
        xp_of = {c: x.id for x in cands for c in x.legacy_ids}       # a moment card's id → its catalogue record
        cards_at = app.state.swipe_cards

        def said(u: db.User, reaction: str) -> list[str]:
            """The ready places at the swipe places a member gave this answer to, in their order (D117: an answer
            they marked "not right" doesn't count)."""
            fixed = corrected(u)
            return list(dict.fromkeys(xp_of[c] for sw in u.swipes if sw.reaction == reaction
                                      and f"place:{sw.item}" not in fixed and sw.item in cards_at
                                      for c in cards_at[sw.item][1] if c in xp_of))

        people = []
        for m in sorted(g.members, key=lambda m: m.label):
            u = s.get(db.User, m.user_id)
            # each member's own stored fit, read only: one member planning never rewrites another's record. m358: their
            # own "Didn't enjoy it" places are a veto ("a place one of you said no to is left out", as the apps say),
            # and the first place they loved that has a ready card is their must-see, so each brings something of theirs
            people.append(grp.Member(m.label, Scorer(p, posterior(u, p).mean),
                                     budget_per_day=BUDGET_BAND_GBP.get((u.profile or {}).get("budget_band")),
                                     musts=tuple(said(u, "loved")[:1]), rejects=tuple(said(u, "didnt_enjoy")),
                                     pace=(u.profile or {}).get("activity"), shares_preferences=m.shares_preferences))
        st = g.settings
        out = grp.plan(people, cands, days=int(st.get("nights", 0)) + 1, per_day=int(st.get("per_day", 3)),
                       must_phrase="A place {who} loved")   # m358: their must-see is the first place they loved
        s.add(db.Event(user_id=user.id, name="group_plan", props={"members": len(g.members), "days": len(out.days)}))
        s.commit()
        return {"group": _group_view(g, me), "method": out.method,
                "days": [[{"id": x.id, "title": x.title, "why": out.why.get(x.id)} for x in day] for day in out.days],
                "notes": out.notes,
                # said to the person reading it ("…among your favourites"), not about them
                "your_share": (out.shares.get(me.label) or "").replace("they're", "you're").replace(
                    "their favourites", "your favourites") or None}

    @app.post("/v1/me/groups/{gid}/leave", status_code=204)
    def leave_group(gid: int, user: db.User = Depends(current_user), s: Session = Depends(session)):
        """m358: anyone can leave; the organiser leaving ends the trip for everyone (it was theirs)."""
        g, me = _group_for(s, gid, user)
        s.delete(g if g.owner_id == user.id else me)
        s.commit()

    # ---- sharing a rated moment (D114) -----------------------------------------------------
    @app.get("/v1/me/referral")
    def my_referral(user: db.User = Depends(current_user), s: Session = Depends(session)):
        """The person's share code (made on first use); the app builds the link as <base>/r/<code>?m=<moment>."""
        return {"code": share.code_for(s, user), "text": share.SHARE_TEXT}

    @app.get("/r/{code}", response_class=HTMLResponse)
    def share_page(code: str = Path(pattern=share.CODE_PATTERN), m: str | None = Query(default=None, max_length=64),
                   s: Session = Depends(session)):
        """The page a share link opens. Opening it here counts nothing (link previews fetch it too); its script does."""
        known = s.scalar(select(db.Referral).where(db.Referral.code == code)) is not None
        row = s.get(db.MomentRow, m) if m else None
        moment = Moment.model_validate(row.record) if row else None
        ok = moment is not None and moment.status == "ready"
        return HTMLResponse(share.page(code, known, moment.display_title() if ok else None, m if ok else None,
                                       settings.testflight_url))

    @app.post("/r/{code}/open", status_code=204)
    def share_opened(code: str = Path(pattern=share.CODE_PATTERN), body: dict | None = Body(default=None),
                     s: Session = Depends(session)):
        m = (body or {}).get("m")
        m = m if isinstance(m, str) and s.get(db.MomentRow, m) is not None else None
        share.record_open(s, code, m)
        return Response(status_code=204)

    @app.delete("/v1/me", status_code=204)
    def delete_me(user: db.User = Depends(current_user), s: Session = Depends(session)):
        """Delete everything about this install (App Review 5.1.1(v); UK GDPR erasure). SEC-10: one row is kept, a
        one-way code made from the install's id, so restoring an older backup can't bring the person back."""
        s.add(db.Deletion(user_hash=backup.deleted_key(user.id)))
        s.delete(user)
        s.commit()
        return Response(status_code=204)

    # ---- admin (Abram) ------------------------------------------------------------
    @app.post("/v1/admin/moments/reload", dependencies=[Depends(admin)])
    def reload_moments(s: Session = Depends(session)):
        app.state.group_catalogue = None                         # m358: group plans read the cards again too
        out = _reload_moments(s, settings)
        person_model_state(s)                                    # m401: the places and the average card follow the cards
        return out

    @app.get("/v1/admin/safety", dependencies=[Depends(admin)])
    def open_alerts(s: Session = Depends(session), include_replied: bool = Query(default=False, alias="all")):
        """Alerts with no reply yet (`?all=true`: every alert, with its replies). D118: with the contact, if one is
        still kept."""
        _purge_contacts(s)
        q = select(db.SafetyAlert).order_by(db.SafetyAlert.created_at)
        rows = s.scalars(q if include_replied else q.where(db.SafetyAlert.first_reply_at.is_(None)))
        return [{"id": a.id, "user_id": a.user_id, "message": a.message, "created_at": a.created_at.isoformat(),
                 "notified": a.notified, "contact": a.contact.contact if a.contact else None,
                 "replies": [{"text": r.text, "by": r.replied_by, "created_at": r.created_at.isoformat()}
                             for r in a.replies]} for a in rows]

    @app.post("/v1/admin/safety/{alert_id}/reply", dependencies=[Depends(admin)])
    def mark_replied(alert_id: int, body: SafetyReplyIn, s: Session = Depends(session)):
        a = s.get(db.SafetyAlert, alert_id)
        if a is None:
            raise HTTPException(404, "no such alert")
        if a.first_reply_at is None:
            a.first_reply_at, a.replied_by = datetime.now(timezone.utc), body.replied_by
        if body.text:   # D118: shown to the person under Help & safety
            s.add(db.SafetyReply(alert_id=a.id, text=body.text, replied_by=body.replied_by))
        if body.resolved and a.contact is not None:   # D118: the contact goes as soon as it's sorted
            s.delete(a.contact)
        s.commit()
        created = a.created_at if a.created_at.tzinfo else a.created_at.replace(tzinfo=timezone.utc)
        first = a.first_reply_at if a.first_reply_at.tzinfo else a.first_reply_at.replace(tzinfo=timezone.utc)
        return {"id": a.id, "minutes_to_first_reply": round((first - created).total_seconds() / 60, 1),
                "resolved": body.resolved}

    @app.post("/v1/admin/users/{user_id}/plans", status_code=201, dependencies=[Depends(admin)])
    def push_curated_plan(user_id: str, body: CuratedPlanIn, s: Session = Depends(session)):
        """Phase 3 Wizard of Oz: Abram writes the plan, the app shows it like any other."""
        if s.get(db.User, user_id) is None:
            raise HTTPException(404, "no such user")
        ms = moments_by_id(s)
        missing = [st.moment_id for st in body.stops if st.moment_id not in ms]
        if missing:
            raise HTTPException(422, f"unknown moments: {missing}")
        stops = [{**card(ms[st.moment_id]), "moment_id": st.moment_id, "arrive": st.arrive} for st in body.stops]
        plan = db.Plan(user_id=user_id, kind=body.kind, label=body.label, date=body.date, intent=body.intent,
                       stops=stops)
        s.add(plan)
        s.commit()
        return plan_out(plan)

    @app.get("/v1/admin/client-address", dependencies=[Depends(admin)])
    def client_address(request: Request):
        """SEC-05: what the server sees of the caller's own address, header by header, and which one the limits use.
        For checking once on a staging service: call it, then call it again with a made-up `X-Forwarded-For` and a
        made-up `CF-Connecting-IP`. If `cf_connecting_ip` stays your real address, the edge overwrites it and it can
        be trusted. It shows only the caller's own address, to the admin, and keeps nothing."""
        h = request.headers
        fwd = [x.strip() for x in h.get("x-forwarded-for", "").split(",") if x.strip()]
        return {"cf_connecting_ip": h.get("cf-connecting-ip"), "true_client_ip": h.get("true-client-ip"),
                "x_forwarded_for": fwd, "peer": request.client.host if request.client else None,
                "cf_ray_present": "cf-ray" in h, "counted_as": ops._address(request)}

    @app.get("/v1/admin/referrals", dependencies=[Depends(admin)])
    def referrals(s: Session = Depends(session)):
        """D114: the share funnel for Test C's K: shared → opened → installed → onboarded → first plan."""
        return share.funnel(s)

    @app.get("/v1/admin/export", dependencies=[Depends(admin)])
    def export(s: Session = Depends(session)):
        """Everything needed for the Phase 3 read-out, keyed by user id (no names are stored)."""
        def rows(model):
            return [{c.name: (v.isoformat() if isinstance(v := getattr(r, c.name), datetime) else _finite(v))
                     for c in model.__table__.columns if c.name != "token_hash"}
                    for r in s.scalars(select(model))]
        return {name: rows(model) for name, model in [
            ("users", db.User), ("swipes", db.Swipe), ("conjoint_choices", db.ConjointChoice),
            ("answers", db.Answer), ("plans", db.Plan), ("ratings", db.Rating), ("events", db.Event),
            ("safety_alerts", db.SafetyAlert), ("referrals", db.Referral), ("link_opens", db.LinkOpen),
            ("category_answers", db.CategoryAnswer), ("corrections", db.Correction),
            ("safety_replies", db.SafetyReply), ("day_feedback", db.DayFeedback)]} | {   # D118: never the contacts people left
            # D116: visitors from abroad are their own group, left out of the Test B analysis
            "cohorts": {u.id: cohort(u.profile) for u in s.scalars(select(db.User))}}

    @app.get("/v1/admin/audit/foods-avoided", dependencies=[Depends(admin)])
    def audit_foods_avoided(s: Session = Depends(session)):
        """m233 (Abram, m224): how many profiles still hold the old free-text food field. Counts only, never a value."""
        counts = food.audit_profiles(u.profile for u in s.scalars(select(db.User)))
        ops.log.info("foods_avoided audit: %d of %d profiles hold the key, %d non-empty",
                     counts["with_key"], counts["profiles"], counts["non_empty"])
        # m257: profile saves from old apps that carried the field (dropped), since this server last started
        return {**counts, "old_app_saves_dropped_since_start": getattr(app.state, "retired_food_saves", 0)}

    @app.post("/v1/admin/audit/foods-avoided/delete", dependencies=[Depends(admin)])
    def delete_foods_avoided(body: dict = Body(...), s: Session = Depends(session)):
        """m233: removes the old field from every profile. Destructive, so it needs {"confirm": "delete"}; Abram runs
        it (m224 approves deleting any that exist). Answers with counts before and after, never a value."""
        if body.get("confirm") != "delete":
            raise HTTPException(400, 'send {"confirm": "delete"} to remove the field from every profile')
        users = list(s.scalars(select(db.User)))
        before = food.audit_profiles(u.profile for u in users)
        for u in users:
            if u.profile and any(k in u.profile for k in food.RETIRED_PROFILE_KEYS):
                u.profile = food.scrub_profile(u.profile)
        s.commit()
        after = food.audit_profiles(u.profile for u in s.scalars(select(db.User)))
        ops.log.info("foods_avoided deleted: %d profiles held the key; %d now", before["with_key"], after["with_key"])
        return {"before": before, "after": after}

    @app.get("/v1/admin/backup")
    def backup_now(authorization: str = Header(default="")):
        """Stage 1: the nightly backup, sealed to Abram's public key before it leaves (backup.py). Opened by the backup
        token (the nightly GitHub job's only key) or the admin token."""
        st = app.state.settings
        token = authorization.removeprefix("Bearer ").strip()
        if not token or not (any(t and secrets.compare_digest(token, t) for t in (st.backup_token, st.admin_token))
                             or app.state.oidc.verify(token)):   # the ops workflow, by GitHub's signed identity
            raise HTTPException(403, "backup or admin token, or the ops workflow, only")
        if (wait := app.state.limiter.hit("backups-all", 6, 3600)) is not None:   # each one reads every table
            return ops.too_many(wait)
        if not st.backup_key:
            raise HTTPException(503, "BRAIN_BACKUP_PUBLIC_KEY isn't set in Render")
        try:
            blob, counts = backup.sealed_backup(app.state.engine, st.backup_key)
        except backup.BackupError as e:
            raise HTTPException(503, str(e))
        ops.log.info("backup sealed: %d rows, %d bytes", sum(counts.values()), len(blob))
        size = backup.database_bytes(app.state.engine)   # A4: read by the nightly job's storage warning
        return Response(blob, media_type="application/octet-stream",
                        headers={"Content-Disposition": "attachment; filename=odys-brain.odysbk",
                                 "Cache-Control": "no-store",
                                 **({"X-Database-Bytes": str(size)} if size is not None else {})})

    return app


CONTACT_DAYS = 30   # D118: a contact left with a safety message is deleted when resolved, and at the latest after this


def _purge_contacts(s: Session) -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(days=CONTACT_DAYS)
    old = [c for c in s.scalars(select(db.SafetyContact))
           if (c.created_at if c.created_at.tzinfo else c.created_at.replace(tzinfo=timezone.utc)) < cutoff]
    for c in old:
        s.delete(c)
    s.commit()
    return len(old)


def _reload_moments(s: Session, settings: Settings) -> dict:
    moments = load_moments(settings.data_dir / "moments")
    for m in moments:
        row = s.get(db.MomentRow, m.id)
        record = m.model_dump(by_alias=True)
        if row is None:
            s.add(db.MomentRow(id=m.id, record=record))
        else:
            row.record = record
    s.commit()
    return {"loaded": len(moments), "plannable": sum(m.plannable() for m in moments),
            "drafts": {m.id: m.missing_for_planning() for m in moments if not m.plannable()}}


app = create_app()
