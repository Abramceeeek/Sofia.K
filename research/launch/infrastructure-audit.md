# Existing infrastructure audit: before any research pipeline is designed (29 Nov 2026)

Read-only audit of `/home/user/Sofia.K`. Nothing was run; counts come from grep and file reads. Paths are under `brain/` unless stated.

## Decision first

- **Do not rebuild the data model.** A source-and-date evidence model already exists, in three overlapping layers: `places.Fact`, `experiences.Claim` and the catalogue's `trust`/`source`. Extend those. Do not add a fourth.
- **The missing piece is the front half of a pipeline:** ingestion, entity matching, a source register, per-fact licence metadata, a review queue and automatic staleness sweeps. Everything after a record exists (expiry rules, validation, the quality ranking, tests) is largely built.
- **Overture was piloted and its verdict is "find candidates, never import"** (`validation/place-knowledge/overture-sample.md`). The pull scripts are one-offs. OSM has an adapter but nothing calls it.
- **Duplicated work to avoid:** three places hold facts: the moment cards, `data/places/*.yaml` (7 reference places) and `data/catalogue/london_checked.yaml`. The planner reads only the cards today. Any pipeline must pick which layer it writes to.

Key: **R** exists and reusable; **O** exists but one-off; **M** missing.

## 1. Place data

| Item | Status | Where and what |
|---|---|---|
| Moment cards | R | `data/moments/*.yaml`: 78 files, **74 `status: ready`, 4 draft** (`m_golden_hinde`, `m_mildreds_kings_cross`, `m_southken_nhm_reveal`, `m_winter_wonderland`). Pydantic schema `src/brain/moments.py` (`Moment`, status at line 111, `source`/`last_checked` at lines 141-142). Template: `data/moment_template.yaml` |
| Ready rule | R | `Moment.missing_for_planning()` (`moments.py:215`) lists empty required fields: start point, durations, time windows, `cost_gbp`, all 15 tags. Drafts are never planned (CLAUDE.md, D72) |
| Place and experience records | R, thin data | `src/brain/experiences.py` (498 lines): vocabulary, 0-2 scores, `Claim`, `Place`, `problems()` validator, `unverified_hard()`, `closed_by_record()`. Data in `data/places/`: **only 7 files** (Borough Market, British Museum, Hyde Park, Liberty, NHM, Sky Garden, Tate Modern), all built 28 Nov. The planner doesn't read them yet (`experiences.py:8-9`) |
| Catalogue | R | `src/brain/catalogue.py`: a core `Experience` plus facets (culture, outdoor, food, shopping, beach, and so on) and a taxonomy. `from_card()` (line 452) derives it from cards. `data/catalogue/london.yaml` assigns category, type and area for 76 entries. Not used by the planner for plans (docstring, lines 22-23) |
| "Checked" layer | R | `catalogue.load_checked` (line 538), `apply_checked` (520). `data/catalogue/london_checked.yaml`: 35 cards with step-free, hours, price and dated notices from official pages (11 Nov), each with quote and URL. It also has `not_read` (pages that 403'd) and `card_differs` flags |
| Locations check | R, one run | `data/catalogue/london_locations.yaml`: 47 of 49 cards matched to Wikidata within 400 m. Produced by `scripts/verify_locations.py` (re-runnable, 1 s/query) |
| Price proposals | O | `data/catalogue/london_price_proposals.yaml`: a hold list for Abram. Frozen by `tests/test_price_proposals.py` |
| Categories | R | `data/categories.yaml` (visitor kinds of place, 8 cards) and `categories_global.yaml`. These are onboarding cards, **not** a place-category map from OSM or Overture |
| Destinations | R | `src/brain/places.py:50` `Destination`, `data/destinations.yaml` (timezone, currency, bank holidays, travel and weather provider, `coverage: checked/none`) |
| Seville and Paris | R, dev only | `data/dev/seville.yaml` (6 ready, 3 draft) and `data/dev/paris.yaml` (20 ready of 23). Hand-read from official pages with `source`, `quote` and a `not_read` list. Loaded by `catalogue.load_dev` (line 623). Seville coordinates come from Nominatim with the OSM id kept (`decisions/food-and-seville-pilot-2026-11-20.md:77`) |

## 2. Evidence and provenance

- **`places.Fact`** (`places.py:34`): `value`, `trust` (`checked`/`claimed`/`estimated`/`unknown`), `source`, `checked` date. **R.**
- **`experiences.Claim`** (`experiences.py:90`): `status` (verified/researched/inferred/unknown), `kind` (fact/interpretation), `fact_type`, `source_type` (official/reference/map_data/crowd_label/founder/odys), `confidence`, `quote`, `checked`, `expires`, closure `dates`. **R.**
  - `EXPIRY_DAYS` (line 67): hours 90, price 180, access 365, and so on.
  - `current_confidence()` downgrades an expired claim.
  - `_claim_problems()` (line 264) rejects bad combinations.
  - Rules are written up in `decisions/evidence-rules.md` §1-5. A crowd label or map data can be inferred at most.
- **Card level:** the card has `source`, `last_checked` and free-text `opening_hours`, so it is much coarser than a Claim. The catalogue layer adds a dated, quoted official source per fact.
- **Prices:** `priceestimate.py` separates confirmed from estimated, with a max age per item. `cost_gbp` is mandatory on a ready card.
- **Availability and trust:** `quality.py` (393 lines) judges four perspectives (relevance, practicality, money, trust). `trust()` is at line 324, `availability_parts()` at 194, and thresholds `STALE_DAYS`/`OLD_DAYS` = 180/365 (GUESS, line 27). A `synthetic` source is never recommended. **R.**
- **Gap inside the model:** `Claim.source_type` is a category, not a link to a register entry, and there is no licence field on a claim (see §7).

## 3. Open-data work already done

| Source | Produced | Status |
|---|---|---|
| Overture | `validation/place-knowledge/overture/pull.py` (DuckDB on Azure, release 2026-11-18.0, central London box), `sample.py`, `coords.py`, `sample.json`, `coords.json`; report `overture-sample.md` (50 records). Verdict: coordinates good (median 34 m), but of 45 records in nine visitor categories only 15 right, 12 wrong; 4 of 10 existence checks failed. The 363k-row parquet is not committed. `place.overture_id` exists on cards and is unused | **O** (reusable pull pattern; nothing imported) |
| OpenStreetMap | `places.from_osm_element()` (`places.py:158`): maps tags (category, hours, fee, wheelchair, `diet:*`, wikidata) to `PlaceRecord`, all as `claimed`, with ODbL licence and attribution strings. "Not called from anywhere yet" | **R** adapter, no fetcher |
| OSM diet tags | Policy and two tests only: `decisions/food-preferences-and-privacy.md:66,87` (`diet:halal` never shown as certified) | design, no data pull |
| Wikidata | `scripts/verify_locations.py` and `london_locations.yaml` (see §1) | **R** script, used on cards only |
| Nominatim | Used by hand for Seville and Paris coordinates | O |
| FSA / hygiene ratings | **Nothing found** in code, research or decisions. Only the FSA allergen guidance is cited (`food.py:19-21`) | **M** |
| Historic England | **No work found** | **M** |
| TfL | Live in the Brain (§4) | R |
| Design docs | `decisions/global-place-data.md` (OSM + Wikidata + optional Overture base layer; Google Places for live lookups only), `map-tiles-and-place-data.md`, `place-knowledge-model.md`, `place-records-plan.md`, `evidence-rules.md` | design is done |
| Source list | `research/sources.csv`: one row per source with URL, date accessed and `use/adapt/skip`; it has licence notes for Overture and OSM | R as a log, not a machine-readable register |

## 4. External data in the running Brain

All keys come from `config.Settings` (`config.py:21-90`); every integration degrades without a key.

- **TfL** (`tfl.py`): a background-filled table of about 2,000 card-pair journeys, stored in the DB and refreshed every `REFRESH_DAYS`. The chosen day is re-checked live (`DAY_TTL_S` 6 h, parallel, with a timeout). No key means the straight-line estimate (`travel.LondonEstimate`). Key found under four possible env names, or one containing "TFL" (`config.py:87`). Credit string "Powered by TfL Open Data" is required. **R.**
- **Met Office** (`weather.py`): DataHub spot API, hourly cache 1 h, daily 3 h, retry no sooner than 10 min. No key means no weather. Daily field names are marked UNVERIFIED. London-centre only. **R.**
- **Duffel and LiteAPI** (`trips.py`, `stayprices.py`): with no key they return labelled sample results (`trips.py:45-46`). **R.**
- **ECB FX** (`fx.py`): the daily XML. **Off by default** (`fx_rates_live`, `config.py:33`). Without a fresh rate prices group by currency and nothing is called cheapest. **R.**
- **Sunset** (`sun.py`): NOAA equations computed locally, no network. **R.**
- **Bank holidays:** `scripts/update_bank_holidays.py` refreshes `data/calendar/bank_holidays.json` from GOV.UK. This is the only existing "scheduled source refresh" pattern. **R.**
- CI: `.github/workflows/` has `brain-tests.yml` and `ops.yml`. I did not read them.

## 5. Food

- `food.py` (217 lines): needs (halal, kosher, vegetarian, vegan, no_alcohol), `Consent`, `PurposeError` (food needs used only for the person's own suggestions), and `VenueFood` with status (certified, whole_menu, some_dishes, not_suitable, unknown). Evidence is `certifier_directory`, `venue_own`, `community_tag` or `our_visit`. `certified` is rejected without a certifier, source and date, and a community tag can never be certified. `from_place()` (line 178) bridges `PlaceRecord.diet` into `VenueFood`. **R, but not wired to any plan or endpoint.**
- Allergies are never modelled; the app says "ask the venue".
- **Cannot represent today:** cuisine, hygiene rating and price band as structured fields. `catalogue.FoodFacet` (line 175) has a `service` type but no cuisine or dietary field, and a test fails the build if a dietary claim appears as data (`decisions/food-and-seville-pilot-2026-11-20.md:31`). Food prices are `cost_gbp` on cards (`cost_kind: food`).
- **Gate (CLAUDE.md):** "Food preferences (halal included) come after consent, a DPIA and a checked data source." `decisions/dpia-food-needs.md` is a **DRAFT** awaiting a UK data-protection solicitor. Food collection stays off. Venue-side data (cuisine, hygiene) is not personal data, but anything keyed to a person's need is gated.

## 6. Existing checks

| Check | Catches |
|---|---|
| `moments.missing_for_planning()` | An incomplete card |
| `experiences.problems()` and `tests/test_experiences.py` | Bad evidence combinations, expired hard facts, unverified hours or closures driving rules |
| `tests/test_photo_credits.py` | Uncredited or unlicensed card photos (both apps) |
| `tests/test_currency_audit.py` | A missing or unknown currency turning a paid place free |
| `tests/test_price_proposals.py` | Card prices drifting from the held values |
| `tests/test_catalogue.py`, `test_paris_dev.py`, `test_seville.py`, `test_readiness.py` | Facts with a source, unknowns left unknown, no London assumptions, readiness levels (`readiness.py`) |
| `tests/test_kept_out.py` | Minimum age and disliked kinds kept out of plans |
| `scripts/london_gate.py` | Plan-level gate. G9 opening-date correctness, G10 sunset timing, G12 routing defects, G13 false explanations, G14 cost changes, and more. It checks plans, **not source data freshness** |
| `scripts/catalogue_coverage.py`, `material_gaps.py` | Coverage counts (hours, step-free, price, area), written to `benchmarks/coverage/*.md` |
| `scripts/verify_locations.py` | Card coordinates against Wikidata |
| `scripts/place_knowledge_report.py` | The 7 reference places against today's card tags |

## 7. Gaps for an automated pipeline

| Needed | Status |
|---|---|
| Ingestion (scheduled fetch of OSM, Overture, Wikidata, an official page) | **M.** Only one-off pulls and the OSM element adapter exist |
| Dedup and entity matching | **O.** `coords.py` (name words plus 75 m) and `verify_locations.py` (label words within 400 m). No persistent cross-source ID map. `same_as` exists on `PlaceRecord` but nothing fills it |
| Source register (a machine-readable list: publisher, licence, terms, refresh, attribution) | **M.** `sources.csv` is prose. `Claim.source_type` is a coarse enum |
| Licence metadata per fact | **M.** `PlaceRecord` has one `licence` and one `attribution` per record, not per fact. `Fact` and `Claim` carry none. Overture needs per-source notices; joining it to OSM may bring ODbL (`overture-sample.md` §1) |
| Review queue | **M.** Today review is "Claude marks ready, then gives Abram one list" (CLAUDE.md, D91) in markdown. No queue file, state machine or diff |
| Staleness sweep | **Partial.** The logic exists (`EXPIRY_DAYS`, `Claim.expiry`, `quality.trust`, coverage scripts), but no job re-reads sources or lists what is due. `catalogue_coverage.py` counts "fresh" from a fixed date |
| Official-page reading | **O.** The `london_checked.yaml` layer was filled by Claude web-fetching, with no scraper, and a record of 403/503 failures |
| Category map OSM/Overture to ODYS taxonomy | **M** (named "the next step" in `global-place-data.md`) |
| Opening-hours parser | **Partial.** `catalogue.parse_hours` (line 325) reads simple text only; seasonal, conflicting and past-midnight hours stay text |
| Hygiene, cuisine and diet structured fields | **M** (food gate above) |

## Surprising findings

- The 7 `data/places/*.yaml` records are already in the stronger `Claim` format with quotes and dates, but the planner and the 74 cards don't use them. The cards remain the source of truth.
- The cards carry only `last_checked` and a `source` string. The rich evidence sits in the side files.
- Card count differs by document: CLAUDE.md and `global-place-data.md` say 49 London cards, but the directory has 78 files (74 ready). The coverage report and `destinations.yaml` ("49 ready") are stale.
