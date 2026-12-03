# Batch 16: personalisation, planner reliability and evidence-based place discovery (m382, m383)

**The London gate is still NOT PASSED** (§10). ODYS is not ready for public launch.

**Summary:**
- **The remaining failures now have causes.** Each of the 17 failing day-checks was re-planned two ways: with a
  longer search, and choosing places by journey alone (§9; the rules tightened after the independent review).
  - **4 are clearly the 1 s search running out**, all on the friends' long days (11:00–21:00, 4 places, dinner).
  - **4 are intermittent:** they fail in some 1 s runs and not others.
  - **3 are the extra-place bar:** open, reachable places exist, but none is a strong enough match.
  - **2 are the person's own trade-off:** a day within the travel budget exists, but they like the far places more.
  - **1 is structural:** the family's Greenwich Saturday is over budget on any plan of its shape.
  - **1 is inconclusive.**
  - **2 are Relaxed days with no seated break.**
- **History v2** is one flag (`history_v2`), with version 1 kept whole as the rollback (`history_v1`). The full
  definitions and the 28 assignments are in `history-model-v2.md` (§2).
- **Parks are now planned in daylight** (experiment `daylight`): access hours stay the gates', and the walk is
  planned between the date's sunrise and sunset. No park visit fell outside daylight in any run (§5).
- **Green Park with Kensington Gardens:** measured on the person's own value, in 5 matched pairs at 1 s (§8).
  - **For Jonas, they pass your standard:** +1.93 and +2.3 on his two trips in every pair, the same at 4 s, and his
    travel-budget failure goes.
  - **For others, they would do harm:** Priya loses in every pair, and the family's best places are displaced. Both
    happen through the extra-place step, so the parks are **not** promoted.
- **An independent review found two blockers in my first shadow method**, both fixed:
  - the stored plan value carries the popularity offsets;
  - the verdict ignored the places' enjoyment.

  Batch 15's shadow figures are corrected on its report.
- **The sit-down coffee slot is built** (experiment `coffee`), from real venues only.
  - Only one café's own page states seating, the Science Museum's, and it is nowhere near the friends' route.
  - Even with seating assumed at eight cafés, a coffee shortens the 182-minute Friday only by losing more enjoyment
    than D113's tolerance (§4).
- **Nothing is live.**
  - Every new rule is an experiment, off unless named in `BRAIN_PLANNER_EXPERIMENTS`, never set in Render.
  - No record is ready.
  - No merge, deployment, app change or friends'-round change.

## 1. Commit and baseline

- **The Brain code measured:** `0da326f`. Every final run is on it: the gates, the suite, the Jonas pairs and the
  coffee probes. The later commits change only documents.
- **The diagnosis** ran at `07ada82`. Planning with no experiment on is the same as at `0da326f`: every change
  between them is behind an experiment flag, or only reads a stop type no live plan has (`coffee@`). Both give
  today's planner 15 failures in a run.
- **Baselines:**
  - **The frozen Batch 11 baseline:** 13.3 failures a run on the gate's 8 travellers, under the old break measure.
  - **Since your approved correction (m378):** the friends' Relaxed days are counted properly, and today's planner
    has 14–16 a run.

## 2. History: classifications and tests

- **One flag, one rollback** (`brain/src/brain/experiments.py`, `BUNDLES`):
  - `history_v2` switches on the approved model: `history`, `history_heavy`, `history_similar`.
  - `history_v1` switches on the earlier one: `history`, `history_heavy`, `history_kinds`.
  - Naming both is refused, so the two versions never mix silently.
- **The model** (`history-model-v2.md`, generated from the data):
  - three near-copy groups (painting galleries, writers' houses, design museums), at most one of each a day;
  - 14 broad kinds, descriptive only;
  - all 28 history cards with their kind, group and version 1 kind.
  - **Your two exceptions hold.** The Millennium Bridge walk and the Somerset House terrace share a broad kind and
    are not near-copies. The Painted Hall and the Queen's House stay possible.
- **Tests** (`brain/tests/test_experiments.py`): every history card has one broad kind; each near-copy group sits
  inside one broad kind; the named pairs are never grouped; v1 and v2 can't be on together.
- **Results:** Batch 15's measurements stand. The bench gives 13.0 failures against today's 14.7, Priya's Day Feel
  failures go (2 → 0), and no near-copy pair is planned in any run. The gate with v2 on is in §10.

## 3. The day-focus design (`design/day-focus.md`)

- **A day-level choice, never a label:** each day has its own control, "A balanced mix" unless changed. "Use for
  every day" is a shortcut, off by default.
- **Phases:**
  1. "Mostly history" now, through the Brain's flag.
  2. Each other lean measured on the gate at 1 s, three matched pairs. A lean that doesn't change the plans it
     should isn't offered.
  3. The control in both apps, with only the leans that passed.
- **What a focus can't override:**
  - an explicit must-go request (it wins);
  - dislikes and exclusions;
  - Day Feel and Pace;
  - opening hours, budget and journeys.

  When nothing of the kind fits, the plan says so.

## 4. The sit-down coffee slot

**What it is** (experiment `coffee`, off by default; `brain/src/brain/coffee.py`):
- **Where it appears:** "A sit-down coffee at <venue>", only on a Relaxed day whose activity runs past 3 h without
  a confirmed break, measured as the gate does on the day as it will be shown.
- **The venue:**
  - one from `brain/data/coffee.yaml`, within 1 km of the day's route;
  - at its own position, at its own opening times that date (its dated closures kept);
  - **only if its own page states seating:** the stop quotes that sentence.
- **Price:** the venue's own, or, where none is stated, said as ODYS's estimate (about £4).
- **Entry:** where the page doesn't say whether a ticket is needed to reach the café, the stop says so.
- **Length:** 30 min (Abram: about 20–40 to start).
- **What it never is:**
  - one of the places asked for (after the review, it is an extra stop);
  - the day's first stop;
  - a meal, for meal spacing, lunch or dinner;
  - a rated experience.
- **It is kept only if all of these hold:**
  - the run then fits;
  - no route defect appears;
  - the day is no more than 45 min worse on what's wrong with it;
  - the places lose at most D113's tolerance (Abram: "Do not insert low-scoring breaks simply to pass the gate").
- **Recovery:** a sit-down coffee counts as a seated café break (`breaks.classify`). The person's own time still
  doesn't.

**The venues: one verified.**
- **The research:** eight cafés inside or beside places ODYS plans, read from their own sites.
- **Seating:** only the Science Museum's Energy Café states it ("There is additional seating on the mezzanine level,
  this can be accessed by lift B next to the café"). The other seven stay out until a page does.
- **Prices:** none states a drink price (the menus are PDFs or images).
- **The City:** no café could be read. St Paul's and the Sky Garden refused the fetcher.

**The friends' Relaxed days** (`coffee-probe.md`, three matched pairs at 1 s):
- **Friday (182 min) and Saturday:** the experiment looked for a venue every time and found none within 1 km, so
  nothing was added and nothing changed.
- **Can a suitable seated break improve the day?** Not today, with verified venues: none is near their route.
- **The what-if** (`coffee-probe-whatif.md`) assumes seating at all eight researched cafés. It is never usable, but
  shows whether one *would* help:

  - **Venues exist near both days**, if seating were confirmed: the crypt café at St Martin-in-the-Fields and the
    National Gallery's Bar Giorgio near the Friday, plus the British Library's café near the Saturday.
  - **Friday (182 min):** a coffee at the crypt café would cut the run to 134 min in one pair. But the day loses
    0.275 of the places' predicted enjoyment (about £11 by their weights), beyond D113's 0.1, so it isn't kept. In the
    other tries, re-planning around the coffee makes a different stretch run 258–259 min.
  - **Saturday (397 min):** every try either keeps a long run (279 min) or adds a route defect (the British Library
    café, 126 min, but a back-and-forth). None is kept.
- **So a seated break can't improve the friends' Relaxed days without a loss**, even with seating assumed.
  - The obstacle isn't the venue. These days are long, loved-place chains (the City, Tower Bridge, the Sky Garden at
    its time), and the 1 s search struggles with them (§9).
  - Whether a Relaxed day may give up about £11 of predicted enjoyment for a sit-down break is your call. The
    experiment keeps the D113 tolerance until you say otherwise.

## 5. Park scheduling: access hours apart from the daylight visit

- **A card can now say its experience is a daylight visit** (`best_time.daylight`). Its `time_of_day` stays the
  place's access hours.
- **With the `daylight` experiment,** the visit is planned between that date's sunrise and sunset, inside those
  hours. A window too short for the visit drops for that day (`dayplan.clip_to_light`).
- **Sunrise is computed with the sunset's own equations** (`brain/src/brain/sun.py`), checked against
  api.sunrise-sunset.org for 4 Dec 2026 (07:48 and 15:54) and 21 Jun 2026.
- **The park is never said to close at sunset:**
  - The stop's hours line stays the access text: Green Park "Some gates daily 05:00-24:00 (not every entrance)";
    Kensington Gardens "Pedestrian gates 6am - 4:30pm".
  - The review sheet shows "Access hours (the gates)" and "Visit window" separately.
- **An evening experience** at the same place is a card of its own, without the flag.
- **Result:** Batch 15's 1 s run planned Green Park for Sam at 17:29 in December. With `daylight` on, no park visit
  fell outside daylight in any of the 3 + 2 matched pairs (§8, the "Outside daylight" column).
- **Reusable:** any card or record can set the flag. Shadow cards set it for every park record.
- **No live card sets it:** a test fails if one does.

## 6. The five records: evidence status

All five stay in individual review; none is ready. Sheets: `validation/pipeline/review-sheets.md`.

| Record | Price, and for whom | Booking | Audience | Closures | Open questions for the reviewer |
|---|---|---|---|---|---|
| British Optical Association Museum | Standard Tour free (donations welcome); Meeting Room Tour £10 per person | all visits by guided tour, appointment in advance | "Children under 16 must be accompanied" | 15 dated days in Dec–Jan | which tour times are free on a date; three contact-hours claims flagged as broader than their quotes |
| Household Cavalry Museum | £11 for an adult (16+) is the price planned; concessions, family and groups apart | none stated | — | 5–6 Dec (Santa in the Stables), 24–26 and 31 Dec, 1 Jan | summer hours not used |
| National Maritime Museum | free; paid exhibitions excluded. "The National Maritime Museum is free, and you do not need to book." No page names a restricted group | suggested, not required | age lines apply only to paid attractions | none recorded: unknown | closures; step-free access |
| Green Park | free admission, all visitors; toilets 20p and kiosks extra | none | — | none dated for 4–6 Dec on the pages read | **tags:** green_nature 2 supported; quiet, walking and memorials supported; no water, views or awe; "no flower beds", so no flowers promised in December |
| Kensington Gardens | free admission, all visitors | none | under-12s named only for the playground | none dated for 4–6 Dec on the pages read | **tags:** green_nature 2 supported; water supported (Italian Gardens, Long Water); awe not supported; "blossoming flower walks" is seasonal, so the title must read as the place, not a promise |

- **Both parks' daylight scheduling is now in the card** (§5). The Royal Parks' closures page was last updated
  23 June, so closures must be re-checked before any date is planned.
- **Westminster's 12 gardens stay unknown on price.** No council page or managing body states entry is free or
  charged. A short enquiry for you to send is drafted in `validation/pipeline/b16-research.md` (§9 decision).

## 7. postcodes.io: licence and attribution

- **Traced** (`research/launch/source-register.md`, `sources.yaml`):
  - **Position:** the latitude and longitude come from the ONS Postcode Directory's grid reference, converted to
    WGS84. It is the mean position of the postcode's addresses, so it is approximate.
  - **Software:** postcodes.io is MIT-licensed, but that covers the software only.
  - **Data:** "Great Britain postcode data may be used under the terms of the OS OpenData licence", which OS
    publishes under the Open Government Licence. ONS: its postcode products "are subject to the Open Government
    Licence".
- **Attribution, applied to every position from it** (`brain/scripts/run4_sources.py`, `run4.yaml`, the 7 records'
  notes):
  - "Contains OS data © Crown copyright and database right";
  - "Contains Royal Mail data © Royal Mail copyright and database right";
  - "Contains National Statistics data © Crown copyright and database right";
  - "Source: Office for National Statistics licensed under the Open Government Licence v.3.0".
- **Northern Ireland:** "Commercial use requires a licence from NI Land & Property Services". The script now refuses
  any "BT" postcode.
- **Still UNVERIFIED:**
  - the OS OpenData licence document itself (its pages returned 404);
  - the year to print in the acknowledgements;
  - the public API's rate limit.

## 8. The matched shadow evaluations (Jonas's nature records)

**The method, after the independent review** (`validation/pipeline/b16-method-review.md`, worker C):
- **The review found two blockers in my first version:**
  - **The measure:** the stored plan value is the solver's, with the D113 popularity offsets in it, so it isn't the
    person's own value. For the friends' Relaxed trip, "+0.76" was −0.06 by their own utilities.
  - **The verdict:** it ignored the places' own enjoyment, so the family were called a "stable gain" while their
    places were less enjoyed.
- **Both are fixed** (`brain/scripts/pipeline_shadow.py`):
  - the measure is the person's own value for each day (their utilities, less each journey by their own weights and
    pace), captured as the planner makes it;
  - the places' own enjoyment sits beside it;
  - a pair counts only where a record was planned;
  - pairs alternate which arm runs first;
  - new cards get the median popularity share, so the nudge doesn't favour them;
  - nothing else ran on the machine;
  - a sign test is reported.
- **The verdict is now four-way:**
  - a *stable gain* needs every credited pair to gain more than D113's tolerance (0.1 a day), without the places'
    enjoyment falling by more than that;
  - a gain that comes only from travelling less while the places are less enjoyed is a *trade-off*;
  - a mean loss beyond the tolerance is *harm*;
  - anything else is *no clear change*.
- **Batch 15's shadow figures used the stored value.** They are superseded; a note says so on its report.

**Green Park with Kensington Gardens, the `daylight` experiment on in both arms, the person's own value:**

| Traveller | 1 s, 5 matched pairs | 4 s, 2 pairs (diagnostic) | Places' enjoyment (1 s) | Gate (1 s) | Verdict |
|---|---|---|---|---|---|
| **Jonas** (the trip they were researched for) | +1.93 in every pair (p = 0.031) | +1.93, +1.93 | 1.00 → 2.17 | G11 1 → 0; travel 87 → 61 min | **stable gain** at 1 s, the same at 4 s |
| **Jonas, Full** (his second trip) | +2.28 to +2.37 in every pair (p = 0.031) | +2.28, +2.28 | −0.78 → 1.50 | G2b 1 → 0; G11 stays (101 → 119 min) | **stable gain**, the same at 4 s |
| Priya | −1.19 in every pair | −1.41 | 7.20 → 6.48 | G11 0 → 1 | **harm**, at both limits |
| Family | +0.26 (p = 0.031) | +0.03, +1.87 | 4.47 → 3.80 | G11 2 → 2 | **trade-off**: their two best places displaced |
| Sam, the friends, Margaret, the friends' Relaxed trip | no record planned at 1 s | Green Park once for the friends (+0.32) and both pairs for the Relaxed trip (+0.51) | — | — | nothing to credit at 1 s; the 4 s gains stay experimental (your rule) |

**What this shows:**
- **For Jonas, both parks pass your standard.**
  - The gain is stable at production's 1 s on both of his trips, and unchanged at 4 s.
  - His places are enjoyed more and his travel-budget failure goes.
  - No visit falls outside daylight.
  - Cost rises from £12 to £18 over the trip. The parks are free, so the difference is in the day's other costs,
    which aren't itemised here; it stays within his under-£20 band.
- **For others, they would do harm.**
  - Priya loses in every pair at both limits.
  - The family's best places are displaced.
  - In both, the parks enter as **an extra place** (Priya 13 → 14 places; the family 8 → 9): on a Balanced day that
    ends early, the extra-place step adds one. So the harm comes through the same extra-place mechanism behind 3 of
    the G2b failures (§9), not through the parks' own scores.
- **So they can't be promoted as ordinary cards for everyone** (you: "Do not promote the places globally").
  Promotion for Jonas's kind of trip depends on the extra-place decision (§11, decision 2), then a re-run of this
  table.
- **Limits of the evidence:**
  - one date with no forecast, so the parks are valued as if dry;
  - the parks' unknown tags (crowds, walking, outdoors) read as 0. The review's typical-park fill still gives Jonas
    about +1.6;
  - Jonas's day becomes three green walks, two in adjoining parks, and parks have no near-copy rule.

## 9. Root causes of G2b, G11 and G12 (`gate-diagnosis.md`)

**The method** (`brain/scripts/gate_diagnose.py`; nothing in the planner changes):
- **Production:** every gate traveller planned through the real API at 1 s, three runs: 15, 15 and 15 failures
  (G2b 7, G11 7, G12 1), the same each time.
- **Two counterfactuals,** each isolating one cause:
  - **a 4 s search** (two runs, a diagnostic only): a day that passes there but fails at 1 s is the search running
    out. Today's planner has 10 failures at 4 s.
  - **utility-blind** (one run): every place scores the same, so the solver keeps the day's shape (its places,
    meals, must-dos, hours and start) and chooses only by journey and time. A day over budget even then is
    structural; one that fits shows the person's own trade-off.

| Cause | Days | What it means | The isolated fix |
|---|---|---|---|
| **The 1 s search runs out** (fails in every 1 s run, passes in every 4 s run) | 4: the friends' Full Friday (G11, G12), their Full Saturday (G2b), the friends' Relaxed Saturday (G11) | The friends' days are the hardest problem in the gate (11:00–21:00, 4 places, extra places, dinner) | **Not more global search** (your rule). Solver work for long days: a better first solution or warm start for long Full days, measured at 1 s (§11) |
| **Intermittent** (fails in only some 1 s runs) | 4: the friends' Full Friday (G2b, 2 of 3) and Saturday (G11, 1 of 3), Sam's Saturday (G11 2 of 3, G2b 1 of 3) | The 1 s search lands either side of the line | The same solver work; until it's stable, these can't be pinned on a rule |
| **The extra-place bar (m333)** | 3: Priya's Friday and Sunday, Jonas's Full Friday | Balanced and Full days end early because no open, reachable place is a strong enough match to add. Utility-blind fills them | **Priya's two:** history v2 (her history cap was the bar), 2 → 0. **Jonas's Full Friday:** a rule conflict between "Full days fill the day" (G2b) and "extra places are strong matches only" (m333), so it needs your decision (§11). The same extra-place step is how the parks harm Priya (§8) |
| **The person's own trade-off** | 2: the family's Friday, Jonas's Friday | A day within budget exists (utility-blind 61 and 48 min), but the loved Serpentine is far from the rest | **For Jonas:** the missing central quiet places. With Green Park and Kensington Gardens his Friday is 61 min, within budget (§8). **For the family:** the planner keeps loved places by design (m331) |
| **Structural** | 1: the family's Saturday (106 min even utility-blind; the loved Greenwich hill and river boat, a 52 min first journey) | No plan of that shape fits a gentle 60 min budget | A decision, not a fix: can a day built around a far loved place stay within 80 min? (§11) |
| **Inconclusive** | 1: Jonas's Full Friday (G11) | The utility-blind day has 5 places against 4, so it isn't the least-travel day of the same shape (the review's finding) | Re-measure with the place count held |
| **No seated break** | 2: the friends' Relaxed Friday (182 min) and Saturday (397 min) | No verified seated place near their route | The coffee slot, once a City or South Bank café's seating is verified (§4) |

**G12, the exact repeated defect:** the friends' Full Friday.
- **The route:**
  - lunch is on the South Bank (Wahaca);
  - the afternoon is in the City (St Dunstan's, Alderman Stairs, the loved Sky Garden at 16:30);
  - the evening comes back to the Strand and South Bank, within 600 m of lunch, after the day went over 3 km away.
- **The stop that comes back varies by run:** dinner near Waterloo Bridge, dinner near the Courtauld, or the Royal
  Festival Hall rest.
- **Why the planner's own back-and-forth rule (m353) misses it:** it deliberately skips meal slots, so a dinner placed
  back near lunch is never caught there. The gate counts it.
- **Search time:** it disappears at 4 s and when utility-blind, so it is the 1 s search plus the evening places the
  friends like (the Villiers Street walk).
- **Fix proposed, not built:** when the evening would return near an earlier stop after a far excursion, offer the
  dinner near the far stops first. One hour as an experiment; it needs the long-day search work first, or it will
  be measured on noise.

## 10. Tests and the London gate

| | Result |
|---|---|
| Brain tests, code at `0da326f` | **835 passed**, 0 failed, 1 skipped. The skipped test checks the café's quote against its stored page, which isn't kept in git; it passed in the main checkout, where the page is stored (821 at Batch 15; new: history v2 bundles, daylight, coffee) |
| London gate, 3 runs, no experiment (`0da326f`; `gate-baseline-b16.md`) | **NOT PASSED:** 15 / 14 / 14 (G2b 7/6/6, G11 7/8/8, G12 1/0/0); every other check 0 |
| The same with `history_v2`, `daylight` and `coffee` on (`gate-coffee+daylight+history+history_heavy+history_similar.md`) | **NOT PASSED:** 12 / 13 / 13 (G2b 4/5/5, G11 8/7/7, G12 0/1/1). The gain is history v2's (Priya's two days). `daylight` changes nothing live, because no ready card uses it, and `coffee` found no verified venue near a long Relaxed run |
| Against the frozen Batch 11 baseline (13.3, the old break measure) | today 14.3 a run, the experiments 12.7 |
| Near the 3 h limit | the friends' Relaxed Friday, 182 min, fails, in both configurations; no Relaxed day relies only on own time |
| Apps | Not rebuilt: no app, Android, CI or `render.yaml` file changed |

**Still failing:**
- **G11, travel over budget:** 7–8 a run. Now the largest group; §9 has its causes.
- **G2b:** the friends' days and the extra-place bar.
- **G12:** the friends' Friday, in some runs.

## 11. Recommended Batch 17 priorities

1. **Long-day search at 1 s** (about 4 h, then measured):
   - **The problem:** 4 failing day-checks are clearly the 1 s search running out, all on the friends' long days:
     their Friday's G11 and G12, their Saturday's G2b, and the Relaxed Saturday's G11. Another 4 are intermittent at
     1 s, failing in some runs and not others.
   - **The fix to try:** solver work that stays within production's limit, for example a better first solution or
     warm start for long Full days. Not more time.
   - **Measure:** matched pairs at 1 s, with 4 s as the diagnostic.
   - **This comes first:** until the search is stable, every other fix on the friends' days is measured on noise.
2. **Your decision on the extra-place bar against Full and Balanced days:**
   - **The conflict:** "Full days fill the day" (G2b) and "extra places are strong matches only" (m333) conflict for
     Jonas's Full Friday and Sam's Saturday. Priya's two days are fixed by history v2.
   - **The choice:** let a Full day add a weaker match when the person chose Full, or let a Full day end early when
     the plan says why.
   - About 1 h either way.
3. **Your decision on far loved places and the travel budget:**
   - **The problem:** the family's Greenwich Saturday is over budget even on the least-travel day of its shape (a 52
     min first journey).
   - **The choice:** count the journey to a loved, far place outside the pace's budget, or plan such days from a
     nearer start (the boat is one of their loved places).
   - About 1 h.
4. **Verified seated cafés near the routes:** St Paul's, the Sky Garden, the Southbank Centre and the British Museum
   refused the fetcher. Two ways forward:
   - **You:** check two or three of their café pages in a browser (about 15 min);
   - **Claude:** the slot's what-if (§4) shows which venues would matter, so research those first.
5. **The parks for Jonas:** approve or change the two park sheets (about 10 min each). Then the `daylight` rule can
   go to a review for adoption, with both parks shown only where the person's own weights choose them.
6. **Westminster:** send the drafted enquiry, or leave the 12 gardens unknown.
7. **Method follow-ups from the review** (about 3 h; `validation/pipeline/b16-method-review.md`):
   - a second date and the forecast in the shadow runs;
   - seasonal access hours (Kensington Gardens' "as currently shown");
   - typical tags in place of unknowns for parks;
   - a near-copy rule for adjoining parks.
