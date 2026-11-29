# The accelerated London launch programme: architecture, research pipeline, quality control, costs and plan (29 Nov 2026; m373)

**Abram's assignment (m373), deliverables 3, 4 and 6–8.** The others are in this folder:
- 1, the infrastructure audit: `infrastructure-audit.md`;
- 2, the source and licence register: `source-register.md`, `sources.yaml`;
- 5, the food strategy: `food-data-strategy.md`.

Hours are Claude's unless marked; Abram's are separate, because his hours are the binding constraint (about 7.5 a week).

## Decision first

1. **Extend, don't rebuild.** The evidence model exists: `experiences.Claim` (status, source type, quote, checked date, expiry), `places.Fact` and the catalogue's checked layer. So does the OSM adapter (`places.from_osm_element`). What's missing is the front half: ingestion, entity matching, the source register in code, per-fact licence metadata, a review queue and staleness sweeps.
2. **One output layer.**
   - The pipeline writes **place records in the `Claim` format** (`data/places/`); today there are 7.
   - **Cards stay the planner's only input.** A record becomes a card proposal, and a card is marked ready only by the D91 review.
   - So nothing the pipeline does changes a plan until a card is reviewed. This keeps Abram's boundary: "stop before any change to live itinerary selection".
3. **AI may only quote, never assert.**
   - Every fact the AI extracts carries a verbatim quote from a page stored by the pipeline.
   - A deterministic check confirms the quote is in that page. A fact without one stays `unknown`.
   - This is the guard against invented hours, closures, prices, accessibility and diets.
4. **Licences shape the storage** (`source-register.md`). OSM-derived data (OSM, and Overture's OSM-derived themes) is kept in its own tables, apart from the permissive, OGL and CC0 ones (Overture places, the FSA, Historic England, Wikidata). They're joined at query time. Whether ODYS's merged place table is an ODbL "derivative database" is **a solicitor's question before the public launch**.
5. **The catalogue grows where plans run out, not where data is easy.**
   - The search-time measurement (`validation/solver-time/report.md`) found the gate's remaining failures are days with too few fitting places, not search time:
     - Margaret and Alan (art and the river, unhurried) end 60–130 min early;
     - Jonas (a quiet, cheap day) 115;
     - Priya and Dan (history and museums) 62–72.
   - The first enrichment targets those travellers, then the coverage area.

## 3. The ingestion architecture

```
discover ──► match ──► research ──► verify ──► review ──► card proposal ──► (D91) ready card
 OSM, Overture   entity map   official pages   validators   queue file      planner input
 Historic England              + AI quotes      + QC          (Abram/Claude)
 FSA, Wikidata
```

| Stage | What it does | Built on | New code (Claude hours) |
|---|---|---|---|
| **Discover** | A scheduled pull of London candidates inside the coverage area: OSM (a Geofabrik extract), Overture places (DuckDB, as in the pilot), Historic England's list entries and the FSA's establishments. Each source is stored raw with its licence id, release and fetch date | `overture/pull.py`, `from_osm_element`, `update_bank_holidays.py`'s refresh pattern | 6–8 |
| **Match** | A persistent entity map (`data/entities/london.yaml`): one ODYS id with each source's id, by name words, distance and Wikidata id, with ambiguous matches queued. **Never a merged row:** references only | `coords.py`, `verify_locations.py`, `PlaceRecord.same_as` | 5–7 |
| **Research** | For a chosen candidate: find the official site (Wikidata `P856`, OSM `website`); fetch its pages and store them; extract facts with quotes (§4) | `london_checked.yaml`'s method, which was manual | 8–12 |
| **Verify** | Deterministic checks: the quote is in the page; schema; conflicts between sources; expiry (`EXPIRY_DAYS`); licence present; then the catalogue QC (§6) | `experiences.problems()`, `catalogue_qc.py` (built this batch) | 4–6 |
| **Review** | A queue file (`data/review/queue.yaml`): proposed, accepted or rejected, with who and when. One list for Abram per D91. A rejection is kept, so a fact isn't proposed again | — | 3–4 |
| **Refresh** | A weekly sweep lists facts past expiry and re-runs research for them. Closures are refreshed before every bank-holiday season | `Claim.expiry`, `quality.trust` | 3–4 |

**Total: about 29–41 h.** It runs locally, or as a scheduled GitHub Action **on the development branch only**: no deploy, and `render.yaml` unchanged.

## 4. The AI-assisted research pipeline

For each candidate, in order. A step that can't be done leaves its fields **unknown**:
1. **Official source.** The website from Wikidata or OSM, checked against the place's own name on the page. If none, the record waits: it is never researched from review sites.
2. **Fetch.** The visit, prices, opening-hours and accessibility pages, at most 4, are stored with a hash and date. Pages that refuse are recorded as `not_read`, as now, and never filled from elsewhere.
3. **Extract.** One structured-output call per place returns a list of facts, each with:
   - `fact_type`, value, the **verbatim quote** and the page;
   - `kind` (fact or interpretation);
   - the model's own confidence.

   The prompt requires `unknown` where the page doesn't say.
4. **Experiences within the venue.** The same call proposes distinct moments: an experience, when, how you arrive, and its primary and secondary appeals in the existing vocabulary (`experiences.py`). Each appeal is an `interpretation`, status `researched`, never `verified`.
5. **Check.**
   - The quote is found in the stored page: if not, the fact is dropped and counted.
   - Hours are parsed (`catalogue.parse_hours`); conflicting or seasonal hours stay text.
   - A closure becomes structured dates only with a quote naming the dates or days, plus GOV.UK's bank-holiday file.
   - A price must be a number in the quote, with its currency.
   - **Diets and allergens are never extracted as suitability** (§5).
6. **Conflicts.** The official page beats OSM and Overture. When the official page disagrees with a card, both go in the queue, and the card stays as it is (the checked layer's `card_differs` rule).
7. **Queue.** Any `fact` with a quote is `researched`. It becomes `verified` only by the D91 review, or by a second official source that agrees.

**Model routing** (the efficiency policy):
- Haiku for triage: is this candidate a visitor experience in the coverage area?
- Sonnet for extraction.
- Opus only to review a sample of extractions for errors, about 1 in 20.

## 5. Food (from `food-data-strategy.md`)

- **Hygiene, cuisine and location:**
  - the FSA's ratings under the Open Government Licence (show the rating with its date; the rating images unaltered);
  - cuisine from OSM as a labelled claim;
  - candidates from Overture.
- **Halal, kosher, vegan, allergens, menus and prices stay unknown** unless a named, dated source says so.
  - The halal and kosher certifiers' directories are "All Rights Reserved", so **ask permission, never scrape**.
  - Allergens: only "ask the venue; its allergen information is at…".
- **A traveller's own food needs stay behind the existing gate:** consent, the DPIA (still a draft for a solicitor) and a checked source.
- **Build:** about 19–26 h of Claude's time and 1 h of Abram's, for a beta layer of venue facts only.

## 6. Quality control

**Built this batch: `brain/scripts/catalogue_qc.py`.** Deterministic, with no AI or network. It reports and never edits a card. Its checks:

| Check | Level |
|---|---|
| A point outside Greater London | error |
| A start far from its own place | review |
| A bank-holiday closure in the text with no structured dates | error |
| A festive closure in the text and no dated hours | review |
| A diet or allergen word in a card's text | review: needs a named, dated source |
| No checked date | review |
| A date that isn't one | error |
| Checked over 180 or 365 days ago | stale |
| A founder-only source with no official page | review |
| No price on a ready card | error |
| The official price differs from the card | review |
| Two cards 40 m apart with the same name words | review: a duplicate, or two moments? |

**Still to add, with the pipeline:**
- the quote-in-page check;
- each fact's licence and attribution present;
- category against the OSM and Overture category map;
- conflicting hours between sources;
- every expired claim listed.

**The London gate and the test suite are unchanged.** None of these checks block a build yet; making one blocking is Abram's decision. The first run's findings are in `validation/catalogue-qc/report.md`.

## 7. Time and operating costs

**Build: about 60–80 h of Claude's time:**
- the pipeline, about 29–41 h;
- food, 19–26 h;
- the QC additions, 4–6 h;
- a planner scenario tester, 6–8 h: it reuses `london_gate.py` and `solver_budget_bench.py` to generate varied travellers and list weak days.

**Abram:** about 1–2 h a week reviewing the queue, plus the gates in §8.

**AI operating cost, if the research runs on the API.** Prices are from Claude Code's API reference (cached 3 Nov 2026, **UNVERIFIED against the live pricing page**):
- Sonnet 5.5: $2 input and $10 output per million tokens.
- Haiku 5.5: $0.10 and $0.50 (prompts up to 100K tokens).
- Batch processing: half price.

| Job | Tokens per place (GUESS) | Cost per place | For 1,000 places |
|---|---|---|---|
| Triage (Haiku) | 3k in, 0.3k out | about $0.0005 | about $0.50 |
| Extraction (Sonnet, batch) | 20k in, 2k out | about $0.03 | about $30 |
| Opus check, 1 in 20 | 25k in, 2k out at $4 and $20 | about $0.007 averaged | about $7 |

So **a first London catalogue of about 1,000 researched candidates costs about $40 of API time** (GUESS, ±50%), and a quarterly refresh less.

**The alternative:** run the same steps as Claude Code workers on the subscription. That adds no API bill, but it uses the shared allowance and can't run unattended in CI.

**Other running costs:**
- open data: OSM, Overture, the FSA, Historic England and Wikidata are free, under their licences;
- Open-Meteo's free tier and TravelTime's Basic plan are **non-commercial**, so they're not for launch (`source-register.md`);
- hosting: the paid server is already Abram's decision (`decisions/roadmap.md`).

## 8. The prioritised plan, against Abram's eight weeks

| Week | Claude | Abram | Gate or risk |
|---|---|---|---|
| 1 (30 Nov) | Batch 11 done (adaptive search measured; the pilot revised). The source register, audit and food strategy (done). QC v1 (done). **Next:** the entity map and the OSM and Overture discovery for the coverage area (11–15 h) | Decide the coverage area; read the licence register's questions | ODbL: a solicitor's question, by week 6 |
| 2 | Research, verify and the queue (15–22 h); the category map | Decide what QC blocks; the review routine | — |
| 3 | The first 150–300 researched candidates, aimed at the thin travellers (§1.5); FSA hygiene and OSM cuisine (12–15 h) | Review queue batch 1 (2 h) | Claims stay `researched` until reviewed |
| 4 (21 Dec) | Bank-holiday and Christmas closures through the pipeline; the scenario tester; G2b and G11 on real gaps | Review batch 2 | Christmas: closures, and a hard time to recruit |
| 5 | Support the invite-only beta: new cards in a build **on the branch**, simulator screenshots | **Invite testers**, after the Apple outside-activities check and the ICO fee | Main is frozen for the round (m198). A beta build from new data needs Abram's release decision |
| 6–7 | Fix what testers find; release checks: privacy, deletion, licence attributions shown in the apps, monitoring | The paid server and live keys; the trademark search for "ODYS" | The company developer account (incorporation and a D-U-N-S number) takes about 3 weeks: **start by about 4 Jan** (D61) |
| 8 (18–25 Jan) | Final London gate and release candidate | Go / no-go | **All of CLAUDE.md's public-release gates** (D53, D60, D61, D119), plus the solicitor's ODbL answer |

**What could move the date:**
- the Apple checks;
- the company account's lead time;
- recruiting over Christmas;
- the ODbL answer;
- Abram's review hours.

None of them is engineering work.
