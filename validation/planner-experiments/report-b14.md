# Batch 14: personalisation and London coverage (m378)

**Summary:**
- **History personalisation helps the person it is for.** The cap of three with kinds raises predicted enjoyment
  10% across the gate's travellers. All of the gain is the history lovers'. The explicit history-heavy day gives
  Priya four varied history stops a day (her trip 7.20 → 12.52).
- **The corrected break measure finds one more failing day**, the friends' Relaxed Friday.
- **Central gardens:** five researched, **none planner-safe yet**. Their official pages don't state a price (or
  don't give readable hours), and unknown is never free.
- **Nothing is permanent or live:** every planner change is behind `BRAIN_PLANNER_EXPERIMENTS`, which is never set
  in Render. The gate's break measure is the one permanent change, and you approved it. No merge, deployment, app
  change or friends'-round change.

## 1. The baseline, reconciled (`baseline-reconciled.md`)

**Why the two figures differed:**
- **The 15.3 in Batch 13's table** counted a ninth traveller: Priya again, asking for a history-heavy day. Her two
  failures, and her enjoyment, were counted twice.
- **On the gate's eight travellers, today's planner has 13.3 failures**, exactly the frozen Batch 11 baseline,
  with the same checks, travellers, dates, cards and priors.

**Corrected Batch 13 figures:**
- **History cap:** +15% (Batch 13 reported +21%).
- **The fewest-failures combination:** −32% (reported −18%).

`compare-gate8.md` has every Batch 13 configuration on the same eight travellers.

**The comparable baseline from here on (the gate's eight travellers, 3 repeats, corrected break measure):**

| | Commit | Failures | G2b | G11 | G12 | Utility a day |
|---|---|---|---|---|---|---|
| Today's planner, old break measure | `ce4d0ab` | 13.3 | 5.3 | 7.7 | 0.3 | 1.32 |
| **Today's planner, corrected measure** | `173f35d` | **15.0** | 6.7 | 7.7 | 0.7 | **1.32** |
| History cap + kinds | `6d294c2` | 12.7 | 5.0 | 7.0 | 0.7 | 1.45 (+10%) |
| History cap + kinds + history-heavy | `6d294c2` | 12.7 | 4.3 | 7.3 | 1.0 | 1.46 (+10%) |

The full tables are `compare-b14.md` (eight travellers) and `compare-b14-with-request.md` (with the history-heavy
request).

## 2. History classification and the cap of three

- **Classification:** `history-kinds-review.md`, for your review (about 20 min). It holds the 11 kinds, every card,
  why each is grouped, six questions with recommendations, and the venues with several experiences.
- **Results, 3 repeats:**
  - **Priya:** her trip rises from 7.02 to 9.77, three history stops a day, no failures.
  - **Margaret:** 3.65 → 3.72.
  - **Everyone else:** untouched. Their cap stays at two.
- **No repeated kinds:** no history lover's day holds two stops of one kind. Today's planner gave Margaret one such
  day.
- **A bug found and fixed (`6d294c2`):** a day-and-night variant card (the Somerset House terrace) escaped the
  kinds rule, because the rule skipped any card that already had a variant group. Kinds are now a separate group,
  so both rules hold. The fix's first version shifted a positional field and cost Jonas's gentle Friday a stop.
  The existing day-shape test caught it before any run used it.

## 3. The history-heavy day (experiment `history_heavy`)

- **What it does:** only when a day is explicitly requested as history-heavy, it allows up to four history stops,
  with no other kind of stop required between them. Kinds stay on (no repeated subtheme), and every hard rule
  stays (hours, journeys, budget, places asked).
- **Tests:**
  - four in a row are allowed;
  - no repeated kind;
  - a variant card is held to its kind;
  - a place closed at that time is never planned.
- **Results, 3 repeats:** Priya's history-heavy trip has four history stops a day, all of different kinds, and no
  failures. Its predicted enjoyment is **12.52**, against 9.77 with the cap of three and 7.20 today. For example:
  > National Gallery [paintings] → lunch near Covent Garden → British Museum [antiquities] → Soane Museum [houses] →
  > Somerset House terrace [streets] → Waterloo Bridge at sunset
- **The gate's travellers never ask for it,** so it changes nothing for them.
- **The official gate, 3 runs at `6d294c2`** (`gate-history+history_heavy+history_kinds.md`), against the corrected
  baseline (`gate-baseline-b14.md`):
  - **Day Feel:** 5 / 3 / 5, against 7 / 6 / 8.
  - **Travel:** 7 / 6 / 8, against 7 / 7 / 6.
  - **Route defects:** 1 / 0 / 0, against 1 / 2 / 1.
  - **Priya** passes every check in every run.
  - **NOT PASSED:** the remaining failures are travellers the history rules don't touch (the friends' early ends and
    Relaxed runs, travel over budget for the gentle and full-on paces). The one run with 8 travel failures is solver
    variance on Sam, whose cap stays at two.

## 4. The corrected break measure (approved; permanent in the gate)

**The definition:** `brain/breaks.py` is the one definition the gate, the bench and the recovery experiment read.

| Stop | A break? |
|---|---|
| a museum visit, quiet or not | no |
| walking through a park | no, unless a card schedules a sit |
| a seated rest or café break (`brain/data/breaks.yaml`, each quoted from the card's own text) | yes |
| the plan's lunch or dinner, or a sit-down restaurant card, 20 min or more | yes |
| unplanned waiting | no |
| the person's own time | ends the run (ODYS plans nothing in it) |

- **The limit:** stays three hours of visits, for Relaxed days only. There is no universal two-hour rule.
- **Tests:** `tests/test_breaks.py` covers your four cases and the gate's use of the definition.
- **Results:** the official gate at `173f35d` (`gate-baseline-b14.md`) gives Day Feel **7 / 6 / 8**, against
  6 / 6 / 6 under the old measure.
  - **The new failure:** the friends' Relaxed Friday, 182 min of visits without a scheduled break.
  - **Their Saturday** (397 min) already failed.
  - **Jonas's and Margaret's Relaxed days** pass.
- **For your review:**
  - **Park cards:** the seven "park break" cards are walks by their own words, so they are not breaks. A card that
    schedules a sit would count.
  - **Own time:** I counted the person's own time as ending a run. Say if you'd rather it didn't.
  - **Evensong:** spent seated, but an experience; not counted.

## 5. Central gardens for Jonas (pipeline run 3)

- **Discovery:** this Overture release files every central garden under `park`, and most of those rows are noise:
  "Hydre Park", "Park Regis Hotel, Birmingham" and "Seven Sisters Country Park, Brighton", all with central
  coordinates.
- **Triage** (`brain/data/pipeline/london/triage-run3.yaml`, with a reason for each): 42 candidates.
  - **8 sent to research.**
  - **Not researched:**
    - existing cards (St James's Park three times, Hyde Park, Victoria Embankment Gardens);
    - places outside central London (Brighton, Chatham, Kingston, Stratford);
    - businesses (an architects' practice, a jeweller, a hotel);
    - directory links.
- **Fetch:** only the triaged sites. 5 of 8 had readable official pages; Emma Cons Gardens, Archbishop's Park and the
  Tibetan Peace Garden refused the crawler (HTTP 403).
- **Research:** one Sonnet worker. **5 records, 128 of 128 quotes found.**

| Garden | Stage | Why not planner-safe | For Jonas |
|---|---|---|---|
| Green Park | research-ready | **No price stated** (hours readable: 05:00–24:00) | Nature 2; no seating quoted; kiosks, no café |
| Victoria Tower Gardens | research-ready | Hours disagree (7am–8:30pm against "dusk"); no price stated | Views; sitting on the grass |
| Mount Street Gardens | research-ready | No hours, no price stated | **Benches quoted**; the council calls it a place for "a quiet summer afternoon" |
| Bazalgette Embankment | research-ready | No hours, no price stated | **Seating quoted**; level access, toilets |
| Coram's Fields | research-ready | Hours disagree | **Not for Jonas: adults may enter only with a child** |

**Evidence quality:**
- **Claims that said more than their quote:** a spot check found nine in these records. Examples: a Pankhurst
  statue on a quote naming one sculpture, and granite paving. All were trimmed to their quotes.
- **The same check on the three review records** found three such claims (stairs and a cobbled floor, "anyone may
  visit", a second room). The pages supported each one, so they are now quoted exactly.
- **A new reviewer hint in validation:** it lists every claim using words its quote doesn't. It never blocks,
  because paraphrase shows up too.
- **A data bug:** a claim held two `dates:` keys, so a 12-day closure read as its two end dates. Records now load
  strictly.

**Is the rule over-restrictive?** For these public gardens, the binding gap is that official park pages don't say
"free". It isn't the hours. A person's confirmation would settle Green Park; the others also need hours. Unknown
stays never free.

## 6. Jonas: the shadow comparison

- **A flaw in the shadow method, found and fixed:** every shadow card, Batch 13's included, had no feature tags.
  The live rule reads only reviewed experiences, and pipeline records are drafts. So the planner saw a new place's
  price and position, never its appeal. Batch 13's "the free museum lowered enjoyment" was partly this artefact.
  Shadow cards now take their tags from the draft experience (offline only).
- **Strict shadow (`validation/pipeline/shadow.md`):** only the three planner-safe museum records qualify, and no
  garden does. With tags, the Optical Association Museum is planned for four travellers:
  - Priya 7.20 → 7.56 and the family 4.47 → 4.84;
  - **Jonas 1.00 → −0.30** (his travel failure clears).
- **What-if: Green Park with free entry assumed (`validation/pipeline/shadow-whatif-green-park.md`).** This is not
  planner-safe; its pages don't say free.

| Traveller | Today | Strict shadow | What-if, Green Park assumed free | Green Park planned |
|---|---|---|---|---|
| **Jonas** (gentle, Relaxed, nature) | 1.00, 1 failure (travel) | −0.30, 0 failures | **0.94, 0 failures** | yes |
| **Jonas, Full day** | −0.78, 2 failures | −1.02, 2 failures | **1.85**, 2 failures | yes |
| Family (gentle, nature) | 4.47, 2 failures | 4.84, 2 | 3.72, 3 | yes |
| Sam (food) | 0.86, 1 | 0.59, 1 | 0.34, 1 | yes |
| Priya (history) | 7.20, 2 | 7.56, 1 | 6.91, 1 | yes |
| Friends, Relaxed | 2.67, 3 | 2.67, 3 | 1.70, 2 | yes |

- **Reading it:**
  - **For Jonas, a confirmed Green Park would help:** his Relaxed day passes with the same enjoyment, and his Full
    day gains +2.6.
  - **For others, the planner takes the free central park even where they value it less.** It enters 7 of 8 trips
    and lowers predicted stop enjoyment in 4, the same "central and free beats enjoyable" pattern as the anchor.
  - **The measure counts stops, not journeys:** predicted utility sums each stop's value, while the planner also
    charges journeys by the person's own weights. Part of each drop is travel saved, which the person's model
    values.
  - **Single run:** travellers who got no new card moved by up to ±1 in the same run.
- **Suitability and route quality:** no new card added a route defect (G12 unchanged), and Coram's Fields stays
  out (adults only with a child). Mount Street Gardens and Bazalgette Embankment, the two with quoted seating, can't
  be evaluated until a person writes their hours.

## 7. Records for your review (`validation/pipeline/review-sheets.md`)

Each sheet shows:
- every hard fact, with its exact quote, source and date;
- the reviewer hints;
- the exact card that would enter the planner.

| Record | Price | Hours as planned | Booking | Closed (dated) | Tags | Note |
|---|---|---|---|---|---|---|
| British Optical Association Museum | free (standard tour) | Mon–Fri 10:00–16:00 | **appointment only** | 15 days (3, 8, 16 Dec; 24 Dec–4 Jan) | history 1 | The tour times aren't modelled: a planned visit must say "book ahead" |
| Household Cavalry Museum | £11 adult | daily 10:00–17:00 (Nov–Mar) | none stated | 5–6 Dec, Christmas, 1 Jan | history 2 | Summer hours (to 18:00) not used; no stairs; the first gallery is cobbled |
| National Maritime Museum | free | daily 10:00–17:00 | suggested | **none recorded** (unknown, not confirmed open) | history 1 | Greenwich: no help to Jonas |

Nothing is marked ready (D91). About 15 min to approve, reject or change each.

## 8. Tests and gates

| | Result |
|---|---|
| Brain tests, code at `d9efa3a` | **815 passed**, 0 failed. New: `test_breaks.py` (8); the history-heavy, variant-kind and break-candidate tests in `test_experiments.py`; the claim-stretch, duplicate-key, run 2 and run 3 tests in `test_pipeline.py` |
| London gate, 3 runs, no experiment, corrected break measure (`173f35d`) | **NOT PASSED:** G2b 7/6/8, G11 7/7/6, G12 1/2/1; every other check 0 |
| The same with the history cap, kinds and the history-heavy request (`6d294c2`) | **NOT PASSED:** G2b 5/3/5, G11 7/6/8, G12 1/0/0; every other check 0 |
| Bench, 3 repeats each (`compare-b14.md`) | Today 15.0 failures and 1.32 utility a day; cap + kinds 12.7 and 1.45; + history-heavy 12.7 and 1.46 |
| Apps | Not rebuilt: no app, Android, CI or `render.yaml` file changed |

## 9. Recommended decisions for Batch 15

1. **The history kinds:** approve the classification, with my recommended splits (science and nature into three,
   ships and transport into two). Decide whether a pair at one site, such as Greenwich, counts once (about 20 min).
2. **History personalisation (the cap of three with kinds, and the history-heavy request):** if you approve, make
   both the default for stated history lovers, with tests and three gate runs (about 1 h of engineering).
   - The history-heavy day needs a way to ask for it. Today that is only an API field. A one-line "History-heavy
     day?" in trip setup is an app change for both apps, so it goes on the after-Checkpoint-3 list unless you want
     it sooner.
3. **The three review records:** approve, reject or change each (about 15 min).
4. **Green Park:** confirm its free entry from a source you trust, or let it stay out (about 5 min). The what-if in
   §6 shows what it would do.
5. **Run 4 for Jonas:** central gardens from a better source than Overture's noisy park rows, for example the Royal
   Parks' and Westminster's own park lists (about 2 h). It should go after the shadow method fix is used once more.
6. **Recovery:** still waiting for real ratings. The corrected measure now finds the friends' Relaxed days honestly.
