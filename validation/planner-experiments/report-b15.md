# Batch 15: consolidation and evidence-based personalisation (m380, m381)

> **Correction (m383, from Batch 16's independent review):**
> - **What was wrong:** §6's "planner's full value" is the solver's stored value (`db.Plan.value`). That includes the
>   D113 popularity offsets, so it is not the person's own value.
> - **The effect:** some changes were overstated, for example the friends' Relaxed trip (+0.76 by the stored value,
>   −0.06 by their own utilities).
> - **The re-measure:** Batch 16 measures the person's own value, in matched pairs:
>   `validation/pipeline/shadow-jonas-parks.md` and `report-b16.md` §8. Batch 15's conclusions about Jonas are
>   superseded there.

**The London gate is still NOT PASSED.**
- Today's planner, three runs at Brain commit b4bb545: 15, 16 and 15 failures (G2b 7/8/7, G11 7/7/7, G12 1/1/1).
- Every other check is 0 in every run.
- ODYS is not ready for public launch.

**Summary:**
- **History, version 2:**
  - Only near-copies (two painting galleries, two writers' houses, two design museums) are held to one a day.
    Experiences that merely share a broad kind may share a day.
  - The gate result is the same as version 1 (13.0 failures against today's 14.7).
  - It allows the coherent pairs. The Painted Hall and the Queen's House were planned together once.
  - No near-copy pair was planned in any run.
  - All of the gain is Priya's, the history lover's. It is predicted, synthetic enjoyment, not measured satisfaction.
- **Recovery:**
  - Own time is never counted as recovery.
  - The day's time is split into the seven categories you named.
  - Runs within 15 minutes of the 3 h limit are listed apart.
  - **The 182-minute Friday can't take a realistic seated break today.** The catalogue's only seated rest scores
    below zero for the friends, and the only café is lunch-only. A new café card or a "sit-down coffee" slot would
    fix it; either needs your approval.
- **Green Park:**
  - Free admission is recorded as you verified it, with the some-gates hours and temporary closures kept.
  - The record is planner-safe, not ready.
  - **A new finding:** its planned hours are the gates' (05:00 to midnight). In one run it was planned for 17:29 in
    December, after dark. Ready park cards use daylight hours.
- **Run 4:**
  - 13 gardens from the Royal Parks' and Westminster Council's own directories, with 214 quotes found on their pages.
  - **Kensington Gardens is planner-safe.**
  - The 12 Westminster gardens wait only for a stated price (Cavendish Square also for a position).
- **The shadow evaluation now compares the planner's full value** (enjoyment less journey costs), over three runs.
  - **Repeats at production's 1 s search hide one kind of noise:** a bigger catalogue searched for the same 1 s.
    Sam's value fell by 1.90 with Green Park at 1 s, the same in every run. At 4 s it rose by 2.11, without Green
    Park.
  - **Only one effect holds at both 1 s and 4 s:** Green Park with Kensington Gardens for Jonas (+1.56 and +3.03 on
    his two trips, fewer failures). Nothing else is a reliable gain (§6).
  - **Most of the records' apparent gate benefit at 1 s was the search's time budget.** At 4 s, today's planner has
    10.5 failures against 15.3 at 1 s, and the records cut that only to 8.5.
- **Nothing is permanent or live.**
  - Every planner change is behind `BRAIN_PLANNER_EXPERIMENTS`, never set in Render.
  - No merge, deployment, app change, live matching-engine change or friends'-round change.
  - No record is marked ready.

## 1. History classification review (`history-review-v2.md`)

**Two levels, as you asked** ("discourage repetition, not automatically prohibit every same-category pairing"):

| Level | What it is | What it does |
|---|---|---|
| **Broad kinds** | 14, after the two splits (science and nature into natural history, science and technology, and medicine; ships and transport into ships and the river, and transport) | Reported, never enforced |
| **Near-copy groups** | Painting galleries (National Gallery, Courtauld, National Portrait Gallery, Wallace Collection) · writers' houses (Dickens, Dr Johnson's) · design museums (V&A, Young V&A) | At most one of each group a day (experiment `history_similar`) |

- **All 28 history cards** are listed with their kind, and the six questions from version 1 are answered there.
- **The Painted Hall and the Queen's House: allowed together.**
  - Looking up at a painted ceiling is a different experience from climbing the Tulip Stairs to a house of
    paintings.
  - They are neighbours in Greenwich.
  - The same holds for the Cutty Sark and the Maritime Museum, the Natural History and Science Museums, the Soane
    and the Hunterian, and St Paul's bridge walk and evensong.
- **Deliberately not grouped:** Tate Modern (modern art, so it may share a day with the National Gallery), the Soane,
  and the Foundling Museum.

## 2. History experiment results

All runs at b4bb545, 1 s a search, 3 repeats each (`compare-b15.md`, `compare-b15-with-request.md`).

| | A (today) | v1: one of each broad kind | v2: near-copies only |
|---|---|---|---|
| Gate failures per repeat (8 travellers) | 14.7 | 13.0 | 13.0 |
| G2b / G11 / G12 | 6.7 / 7.3 / 0.7 | 5.0 / 7.3 / 0.7 | 5.0 / 7.0 / 1.0 |
| Predicted utility a day | 1.30 | 1.47 | 1.44 |
| Priya: failures · utility | 2.0 · 7.20 | 0.0 · 9.77 | 0.0 · 9.77 |
| Priya asking for a history day | 2.0 · 7.20 | 0.0 · 12.52 | 0.0 · 12.20 |
| Official gate, 3 runs | 15 / 16 / 15 | — | 12 / 13 / 12 |

**On the three history travellers' 27 days:**
- **Near-copy pairs:** none in any version.
- **Repeated broad kinds:** 1 day (A), 0 (v1), 7 (v2). The 7 are:
  - **Margaret, once:** the National Gallery with Tate Modern. Today's planner does this too.
  - **Priya's history Friday, every run:** the Millennium Bridge walk and the Somerset House terrace.
  - **Priya's history Sunday:** the Soane with the Dickens Museum (2 of 3), and the Greenwich pair (1 of 3).

**What this does and doesn't show:**
- The planner does what the rules say.
- **It doesn't show that real people enjoy a history day more.** The utilities are the model's predictions for
  synthetic travellers. The human pilot's ratings would test that, once you approve the pilot.

## 3. Recovery-gate results

**The categories** (`brain/src/brain/breaks.py`, `breakdown`):

| Category | Recovery? | Ends a run of activity? |
|---|---|---|
| Confirmed seated rest (a card in `data/breaks.yaml`) | yes | yes |
| Seated meal or café | yes | yes |
| The person's own time | **no** | yes, because ODYS plans nothing in it |
| Walking or outdoor exploration | no | no |
| Visiting an attraction | no | no |
| Unplanned waiting | no | no (neither adds nor ends) |
| Travel | no | adds, once a run has started |

**Own time:**
- It ends the gate's run because ODYS doesn't know what the person does in it.
- **But it is never counted as recovery.** The gate lists any Relaxed day whose only pause is own time.
- **There are none today.**
- If you'd rather a run carried on through own time, it is a one-line change. It changes no result today.

**Results:**
- **Gate, three runs:** G2b 7, 8 and 7 failures.
- **Relaxed is still 3 h:** Relaxed days with a run over 3 h fail, as before.
- **Near the limit (listed apart):** one day, the friends' Relaxed Friday, at 182 minutes. It fails, and is shown,
  not excluded.

**The 182-minute Friday** (`break-probe.md`, `break-probe-extra-slot.md`):
- **The test:** re-planned three times, with the recovery experiment set to the gate's own 3 h limit, any loss of
  enjoyment allowed, and ten tries.
- **No seated break was ever kept:**
  - **The foyer rest** (`m_rfh_foyers_rest`), the only seated rest card, scores below zero for the friends (−0.27).
    The solver can't fit it with their loved Sky Garden at its evening time. An extra slot doesn't change this.
  - **The café** (`m_st_martin_crypt_lunch`) is a lunch-only card. The day's lunch is already Wahaca.
  - **Neither is near the Friday's City stretch** (St Dunstan's garden, Alderman Stairs, the Sky Garden).
- **So the Friday can't take a realistic break without a new card or a planner change.** Itinerary quality couldn't
  be compared, because no break fitted at all.
- **Two ways forward (§9, decision 4).** The Saturday's 397 minutes needs the same fix.

## 4. Green Park: evidence and status

| Fact | As recorded | Quote | Source |
|---|---|---|---|
| Admission | Free (any Royal Park); toilets 20p and refreshments extra, kept apart | "You can explore any Royal Park for free" | royalparks.org.uk/visit/parks, **verified by you** (m380) |
| Hours | **Some** gates 05:00–24:00, not every entrance | "Some pedestrian and vehicle gates open from 5am and close at midnight each day throughout the year." | the park's FAQ page |
| Temporary closures | Announced in public notices; none dated on the pages | "Any public notices relating to temporary closures (due to park events or maintenance, for example)" | the park's FAQ page |

**Status:**
- Planner-safe as a record. **Not ready**, and not in any real plan.

**Three things before it could be a card:**
1. **Its planned hours.**
   - The gates' hours put it after dark: Sam's Saturday at 17:29 in December, in a 1 s run.
   - Ready park cards plan daylight hours (Regent's Park: 10:00–16:00).
   - A person sets the card's hours, or the shadow card takes daylight from the date's sunset (§9).
2. **Not for everyone:**
   - The shadow plans it for seven of eight travellers (all but Margaret), because it is free, central and green.
   - Its value to each person is mixed (§6).
   - As a card it would rank by each person's own weights, like every other card, with no extra push.
3. **Temporary closures:** unknown on any date, so a plan can't claim it is open.

## 5. New garden candidates (Run 4) and their evidence

**Sources:**
- The Royal Parks' directory and Westminster Council's park lists (`brain/scripts/run4_sources.py`), as you asked.
- **Positions:**
  - Overture by name for five (Golden Square, the Covent Garden churchyard, Millbank, Grosvenor and Kensington
    Gardens).
  - Otherwise the centre of the council's postcode, from postcodes.io: approximate, and its licence is not yet
    confirmed (UNVERIFIED).

| Garden | Stage | Missing | Fit for Jonas (quiet, central) | Doubts |
|---|---|---|---|---|
| Kensington Gardens | **planner-safe** | closures undated | good: flower walks, lawns | gates 06:00–16:30 "as currently shown"; closes at dusk |
| Millbank Gardens | research-ready | price | good: "a quiet and predominantly residential pocket of Pimlico" | — |
| Covent Garden (Inigo Jones) churchyard | research-ready | price | good | — |
| Golden Square Gardens | research-ready | price | good | — |
| Grosvenor Gardens | research-ready | price | good | may be the Upper, not the Lower, garden |
| Berkeley Square Gardens | research-ready | price | fair | two postcodes (listing W1J 5AS, own page W1J 5FJ) |
| Drury Lane Gardens | research-ready | price | fair | — |
| St Anne's Churchyard | research-ready | price | fair | — |
| Cavendish Square Gardens | research-ready | price, **position** | fair | postcode W1G 0DB not found; the other page says W1G 0PR |
| Soho Square · Leicester Square · Christchurch · Hanover Square | research-ready | price | weak: busy squares or small | — |

**What the evidence covers:**
- **Hours:** every Westminster garden has winter hours quoted from the council's page ("Daily 08:00-16:30, end of
  British Summer Time to 15 February"; Lower Grosvenor from 10:00).
- **Price:** **no Westminster page states that entry is free.** Unknown is never free, so none is planner-safe.
  - One sentence from the council confirming free entry to its gardens would make 11 of them planner-safe (§9).
  - The what-if (`validation/pipeline/shadow-whatif-westminster.md`) shows what they would do if confirmed. It is not
    evidence.

## 6. The corrected shadow evaluation (`validation/pipeline/shadow.md`)

**The method:**
- Every gate traveller's trip, through the real API.
- With today's cards, then with the five planner-safe records (BOA, Household Cavalry, Maritime Museum, Green Park and
  Kensington Gardens) as temporary cards.
- **The measure is the planner's full value:** each stop's predicted enjoyment above the person's floor, less every
  journey's cost by their own weights and pace.
- Three runs each. Stop enjoyment and gate failures are shown beside it, so a place isn't promoted for one gate
  failure.

**At production's 1 s search, three runs:**

| Traveller | Value today | With the records | Change | Gate failures | Planned |
|---|---|---|---|---|---|
| Sam | 8.48 (7.53–8.96) | 6.58 | **−1.90** | 1.3 → 1.0 | Green Park |
| Priya | 16.28 | 16.00 | −0.28 | 2.0 → 0.0 | BOA, Green Park |
| Family | 5.47 | 9.90 | +4.43 | 2.0 → 2.0 | Green Park, Kensington Gardens |
| Jonas | 2.55 | 4.11 | +1.56 | 1.0 → 0.0 | Green Park, Kensington Gardens |
| Friends | 13.21 (12.88–13.37) | 12.61 (12.21–12.91) | −0.60, within noise | 4.0 → 2.3 | Green Park |
| Margaret | 5.82 | 5.82 | 0 | 0 → 0 | none |
| Jonas, Full | 1.13 | 4.16 | +3.03 | 2.0 → 1.0 | Green Park, Kensington Gardens |
| Friends, Relaxed | 11.08 | 11.94 | +0.86 | 3.0 → 2.0 | Green Park |

**Two cautions the repeats exposed:**
1. **Fewer gate failures isn't a better trip.**
   - Sam and Priya lose value while their failures fall.
   - In the Westminster what-if, Sam's failure goes (1 → 0) while his value falls by 0.83.
   - By your rule, neither counts in the records' favour.
2. **Identical repeats aren't proof of a real effect.**
   - At 1 s, the search is repeatable but limited, and a bigger catalogue gets the same second.
   - Sam's value fell 1.90 in all three runs. Part of the fall was on his Friday, where no new card was planned:
     the search simply ended somewhere worse.
   - At 4 s, Sam's value rose instead (+2.11 over two runs), and Green Park wasn't planned at all (BOA was).
   - **A record's effect is only trusted when it holds at a longer search too.**

**At a 4 s search, two runs** (`validation/pipeline/shadow-4s.md`, `pipeline_shadow.py --time-limit 4`):

| Traveller | Change at 1 s (3 runs) | Change at 4 s (2 runs) | Gate failures at 4 s | Planned at 4 s | Holds at both? |
|---|---|---|---|---|---|
| Sam | −1.90 | +2.11 | 1.0 → 0.0 | BOA | **no** (the sign flips) |
| Priya | −0.28 | +0.20 | 2.0 → 1.0 | BOA, Green Park | **no** (both small; stop enjoyment falls 7.20 → 6.63) |
| Family | +4.43 | +0.49, within noise | 2.5 → 2.0 | Green Park, Kensington Gardens | **no** |
| Jonas | +1.56 | +1.56 | 1.0 → 0.0 | Green Park, Kensington Gardens | **yes**, the same plan every run |
| Friends | −0.60, within noise | +1.14 | **0.0 → 2.0** | Green Park | **no**, and more failures |
| Margaret | 0 | +0.22 | 0 → 0 | none | — (no record planned: the search alone) |
| Jonas, Full | +3.03 | +3.03 | 2.0 → 1.0 | Green Park, Kensington Gardens | **yes** |
| Friends, Relaxed | +0.86 | +1.14 | 2.0 → 2.5 | Green Park | value yes; failures rise |

**What holds:**
- **Green Park with Kensington Gardens, for Jonas** (quiet and central, the gap they were researched for), on both of
  his days:
  - the same value gain at both search limits, in every run;
  - fewer gate failures;
  - his stop enjoyment up (1.00 → 2.17).
- **Nothing else holds.** For everyone else the change is small, flips sign, or comes with more failures.
- **Margaret's +0.22** (with no record planned) is a yardstick for the search alone at 4 s.

**What this means for promotion:**
- These two are the only records whose benefit survives your standard. Even so, they enter only once:
  - a person approves each sheet (§7);
  - Green Park's hours are set to daylight (§4).
- And they enter as ordinary cards, ranked by each person's own weights. They would not be pushed to everyone: the
  family and the friends gain nothing reliable from them.

**A side finding: the search's time budget and the gate.**
- At 4 s, today's planner has **10.5 gate failures** on these runs (G2b 6.0, G11 4.5, G12 0), against **15.3** at
  1 s (G2b 6.7, G11 7.0, G12 1.7).
- So some G11 and G12 failures are the 1 s search stopping early, not the rules.
- The cost is time: Sam's trip took 58 s to plan at 4 s, against 18 to 28 s at 1 s. A 4 s limit isn't something
  production could use.
- It matters for G11 next (§9, decision 11).
- At 1 s, the records cut failures from 15.3 to 8.3; at 4 s, only from 10.5 to 8.5. **Most of the records' apparent
  gate benefit at 1 s was the search budget.**

## 7. Existing record review sheets (`validation/pipeline/review-sheets.md`)

**What each sheet shows:**
- every hard fact, with its exact quote, source and date;
- the reviewer's hints;
- the exact card that would enter the planner.
- **The new checks against your four rules:**
  - booking scope: a claim's words the quote doesn't have;
  - the audience: rules on the page the record leaves out;
  - which visitor a price applies to;
  - what is unknown rather than verified.

| Record | Price, and for whom | Booking | Audience | Closed (dated) | Unknown |
|---|---|---|---|---|---|
| **British Optical Association Museum** | Standard Tour free (donations welcome); the Meeting Room Tour £10 per person | **all visits by guided tour, appointment in advance**; three claims about contact hours are flagged as broader than their quotes | "Children under 16 must be accompanied" (added) | 15 days: 3, 8 and 16 Dec (16th afternoon only); 24 Dec–4 Jan | which tour times are free on a date |
| **Household Cavalry Museum** | £11 for an adult (16+) is the price planned; children 5–15 and students £8, over-60s £9.50, family £29, groups and military recorded apart | none stated | — | 5–6 Dec (Santa in the Stables), 24–26 and 31 Dec, 1 Jan | none flagged; summer hours (to 18:00) not used |
| **National Maritime Museum** | free entry to the galleries, paid exhibitions excluded. **The record doesn't say for whom** (the quote gives no limit, so "all visitors" is the reviewer's call) | "we still suggest booking online in advance": suggested, not required | the pages' age lines are for paid attractions ("age restrictions may apply for specific attractions"; under-4s free) | **none recorded** | closures (unknown, not confirmed open); step-free access |
| **Green Park** | free admission, all visitors; toilets and refreshments extra | none | — | none dated | closures; daylight hours |
| **Kensington Gardens** | free admission, all visitors | none | under-12s named only for the playground | none dated | closures |

**Status:** all five are pending, as you asked. Nothing is marked ready (D91). About 15 minutes each to approve,
reject or change.

## 8. Tests and gates

| | Result |
|---|---|
| Brain tests, code at `871b98f` | **821 passed**, 0 failed (815 at Batch 14; new: own time, the seven categories, the near limit, the near-copy groups, the Green Park record, the time reader) |
| London gate, 3 runs, no experiment (b4bb545) | **NOT PASSED:** 15 / 16 / 15 (G2b 7/8/7, G11 7/7/7, G12 1/1/1); every other check 0 |
| The same with history v2 and the history-heavy request (b4bb545) | **NOT PASSED:** 12 / 13 / 12 (G2b 5/4/3, G11 7/7/8, G12 0/2/1) |
| Bench, 3 repeats (`compare-b15.md`) | Today 14.7 failures and 1.30 utility a day; v1 13.0 and 1.47; v2 13.0 and 1.44 |
| Apps | Not rebuilt: no app, Android, CI or `render.yaml` file changed |

**What fails:**
- **G11 (travel over the day's budget, 7 a run):** unchanged by every experiment. It is now the largest gap.
- **G2b:** the friends' Relaxed days and Full days with no break.

## 9. Decisions for Batch 16

1. **History groups and kinds (about 20 min):**
   - Approve the three near-copy groups and the 14 broad kinds, or change them.
   - Say whether the two riverside walks (the Millennium Bridge and the Somerset House terrace) are near-copies.
2. **History personalisation as product behaviour (after 1):**
   - Make v2 the behaviour for stated history lovers and the history-heavy request, still behind a flag until the
     app control exists.
   - Retire v1. About 1 h, with three gate runs.
3. **The day-focus control (`design/day-focus.md`):**
   - Approve the design: per day, "Wandering and neighbourhoods" in place of "Relaxed exploration", and bounded leans.
   - The other four leans need measuring first (about 4 h).
   - The app build is about 2 h for the Brain and 4 h for each app.
4. **The Relaxed break (about 2 h for either):**
   - (a) research one seated café card near the City stretch from its official page; or
   - (b) a "sit-down coffee near X" slot on Relaxed days, only when a run would pass 3 h, as an experiment first.
   - I recommend (b), measured. It doesn't depend on one café's hours.
5. **Own time and the run:** keep own time ending a run, never counted as recovery (today), or let runs carry on
   through it. No result changes today.
6. **Park cards' hours (about 1 h):** outdoor records plan daylight only (from the date's sunset), not the gates'
   hours, before any park becomes a card.
7. **The five records:** approve, reject or change BOA, the Household Cavalry Museum, the Maritime Museum, Green Park
   and Kensington Gardens, each from its sheet (about 15 min each).
8. **Westminster's free entry:** one confirmation, from the council's page or by asking them, would make 11 gardens
   planner-safe. Cavendish Square also needs its position settled.
9. **postcodes.io:** confirm its licence from an official page before its positions are used in anything real, or
   use Overture and the council's maps only.
10. **The shadow standard:** a record's effect counts only if it holds at production's 1 s and at a longer search,
    over repeated runs, on the planner's full value. I propose this as the rule.
11. **G11 next:** with history and breaks in hand, travel over budget is the largest remaining gate failure.
    - At 4 s it falls from 7.0 to 4.5 (§6).
    - So the first step is to split G11's days into those a longer search fixes and those the rules cause. About
      2 h, using the existing bench.
12. **Green Park and Kensington Gardens for Jonas:** the only records whose benefit held at both search limits.
    They enter only after decisions 6 and 7, as ordinary cards.

**What stays as it is:** every experiment off by default; no app change; no record ready; no new city.
