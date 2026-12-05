# Discovery offer, Batch 19 (m393)

All behind `discovery_offer` (off by default; no field or line changes when it is off, tested).

## What changed
- **A. Only visitor experiences.** `dayplan.is_visitor_experience(moment, kind, key)` is the one definition. Not a discovery: a catalogue kind of restaurant, cafe, bakery, food_street (or toilet, transport, station); a meal card or one priced as food; a card with the feeling word "Resting"; a park break; any `lunch@`, `dinner@`, `coffee@`, `#lunch`, `#dinner` slot. `discoveries_in` applies it, and so does the "Something to discover" stop label. A food stop in an extra try is judged as the planner always did, never offered. Test lists real cards on both sides.
- **B. Each discovery's own figures** (`dayplan.discovery_figures`), for every discovery considered, included (`discovery_values`, status "included") or offered (`discoveries` and `discovery_values`, status "offered"):
  `fit` (match class), `p_good` (the planner's chance of Good), `enjoyment`, `added_journey_min` and `journey_cost` (leave-one-out: legs in and out less the direct leg, same travel estimate, leg penalty of the plan: full cost under `travel_budget_v2`), `effect_on_day` (`dropped`, `moved` by 10 min or more, `ends_later_min`), `incremental_value` (enjoyment less journey cost), `try_change` (the whole try against ending earlier, shared by that try's discoveries), `why_offered`.
  The include/offer test is unchanged: the whole day must beat ending earlier by 0.1. A try with several discoveries where some have `incremental_value <= 0` and some do not is searched once more without the unworthy ones (one extra half-length search, only then); the new try is used if one is kept, else the original decision stands. Offered ones keep their figures.
- **C. Early endings.** A Full day (offer on) that finishes more than 45 min before its end time adds "We've found no additional strong matches that fit the remaining time and your travel preferences." and, only when an offer exists, "Here is an optional nearby discovery you could consider." Offers live only in `head["discoveries"]`, never in `stops`, places or the target (test).

## Smoke run (1 s search, discovery_offer, fast_search, travel_budget_v2; indicative)
Nothing was included on any day; all offers fell short of ending earlier. Lowest `incremental_value` to highest, own figures:

| Traveller, day | Offered | enjoyment | added min | journey cost | incremental | try change |
|---|---|---|---|---|---|---|
| Sam 4 Dec | Wellcome Reading Room | -0.076 | 13 | 0.043 | -0.119 | -0.701 |
| | British Library | -0.320 | 3 | 0.000 | -0.320 | -0.701 |
| | Leadenhall Market | -0.574 | 3 | 0.000 | -0.574 | -1.703 |
| | Old Spitalfields Market | 0.015 | 0 | 0.000 | +0.015 | -1.703 |
| | Hunterian / Covent Garden-Soho / Villiers St | -0.190 / -0.252 / -0.714 | 9, 9, 8 | 0, 0, 0.056 | -0.190 / -0.252 / -0.770 | -1.840 |
| Sam 5 Dec | London Fields Lido | 0.084 | 25 | 0.280 | -0.196 | -0.196 |
| Friends 4 Dec | Villiers St | -0.001 | 6 | 0.000 | -0.001 | -0.413 |
| | City towers walk | -0.333 | 0 | 0.000 | -0.333 | -0.836 |
| Jonas+full 4 Dec | St Dunstan garden | 0.397 | 6 | 0.000 | +0.397 | -0.040 |
| | Garden at 120 | 0.509 | 6 | 0.000 | +0.509 | -0.040 |

Priya (3 days) and Friends 5 Dec: nothing offered, no early-end line. Sam's and Friends' summaries carry both new sentences; Jonas too.
Reading: Jonas's two gardens are each worth it alone (+0.40, +0.51) but that try drops the Hunterian and Wellcome (try change -0.04, a near-tie that fails); this is the case where the old figure (-0.04 for both) hid very different values. Most of a try's loss comes from the places it drops or moves, not from the discovery's own journey (Sam, 4 Dec: journey costs 0 to 0.06, tries lose 0.7 to 1.8).

## Risks
- The mixed-try rerun costs one more half-length search where it fires; it did not fire in these runs (no try had a mixed set), so it is covered by logic and unit figures only, not a smoke case.
- `journey_cost` uses the plan's own leg penalty on the straight leg estimate (TfL times where the view has them); a stop without a map pin falls back to the longer of its two legs.
- `effect_on_day` describes the try each discovery was found in; two discoveries from one try share it and `try_change`.
- Offers from different tries can sit side by side with different effects on the day (Sam 4 Dec); they are alternatives, not a set.
