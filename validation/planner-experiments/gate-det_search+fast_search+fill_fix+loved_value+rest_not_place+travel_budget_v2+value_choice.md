# The London gate (m326)

Run on 6 Dec 2026, from Brain commit 6d90144.

**An experiment, not the planner as it is:** planner experiments det_search, fast_search, fill_fix, loved_value, rest_not_place, travel_budget_v2, value_choice on (m376). Nothing live changes.

**NOT PASSED.** Six synthetic travellers, and two more Day Feel combinations, through the real planner (`scripts/london_gate.py`). London passes only when every check passes in every run.

G1 gap ≤ 20 min · **G2a** the places asked for (meals apart), no more than the day feel adds · **G2b** the day matches Relaxed, Balanced or Full · **G2c** time left at the end is said on the plan · G3 a loved place reflected · G4 no place they didn't enjoy, and no kind they said isn't for them · G5 age and booking rules · G6 every Why and best-time line true · G7 a gentle pace kept · G8 no journey longer than its visit · **G9** open for the whole visit that date · **G10** a sunset stop at sunset · **G11** travel within 20 min of the pace's target (soft) · **G11h** never over the traveller's own travel limit (hard) · **G12** no serious route defect (a walkable link by Tube, back over a ride's course, a return after going far away) · **G13** no false or contradictory reason · **G14** a change to the day says what it changed, its cost included · **G15** two substantial meals at least three hours apart (a tasting or a snack never counts)

All of these block a release (m350). The measures further down are for a person to review.

**G2 (original)** (no day ending more than 45 min early) is reported for comparison with the earlier reports, as Abram asked, and no longer blocks (m346). **G4 old kind rule** (no stop of a kind the person didn't enjoy one place of) is counted the same way and no longer blocks (m369): Abram's rule is that one disliked place never bans its kind. **G11x** (over the travel target only because of places the traveller explicitly asked for, and said so on the plan) is listed and doesn't block (m386).

| Traveller | Day feel | G1 | G2a | G2b | G2c | G3 | G3b | G4 | G5 | G6 | G7 | G8 | G9 | G10 | G11 | G11h | G12 | G13 | G14 | G15 | G2 original |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sam | full | ✅ | ✅ | ❌ 1 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ 1 | ✅ | ✅ | ✅ | ✅ | ✅ | 1 |
| priya | balanced | ✅ | ✅ | ❌ 3 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 3 |
| family | balanced | ✅ | ✅ | ❌ 1 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ 1 | ✅ | ✅ | ✅ | ✅ | ✅ | 2 |
| jonas | relaxed | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ 1 | ✅ | ✅ | ✅ | ✅ | ✅ | 1 |
| friends | full | ✅ | ✅ | ❌ 2 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ 1 | ✅ | ✅ | ✅ | ✅ | ✅ | 2 |
| margaret | relaxed | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 3 |
| jonas+full | full | ✅ | ✅ | ❌ 1 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ 1 | ✅ | ✅ | ✅ | ✅ | ✅ | 1 |
| friends+relaxed | relaxed | ✅ | ✅ | ❌ 2 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 2 |

Failures in total (run 1): G1 0, G2a 0, G2b 10, G2c 0, G3 0, G3b 0, G4 0, G5 0, G6 0, G7 0, G8 0, G9 0, G10 0, G11 5, G11h 0, G12 0, G13 0, G14 0, G15 0; G2 original 12 for the six travellers (15 with the two combinations); G4 old kind rule 2 (not a blocker since m369); G11x accepted exceptions 0 (listed, not a blocker: m386)

## Repeatability

2 runs of the same commit and settings (solver limit 1.0 s a search, 4 CPUs). The solver stops at a time limit, so a run can differ slightly from the next; the tables below are run 1, and this table is every run.

| Run | G1 | G2a | G2b | G2c | G3 | G3b | G4 | G5 | G6 | G7 | G8 | G9 | G10 | G11 | G11h | G12 | G13 | G14 | G15 | G2 original (six; all eight) | Unused time | Waits mid-day | Days over the travel budget | Minutes over it | Different places |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 5 | 0 | 0 | 0 | 0 | 0 | 12; 15 | 2164 min | 0, 0 min | 8 of 16 | 184 min | 76 |
| 2 | 0 | 0 | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 5 | 0 | 0 | 0 | 0 | 0 | 12; 15 | 2164 min | 0, 0 min | 8 of 16 | 184 min | 76 |

## Quality measures (reviewed, not pass or fail)

Free time is split by kind, as Abram asked: rest, meals and wandering are part of a good day; the waits are stated on the next stop, with what they wait for. Travel is compared with a day's budget for the person's pace (gentle 60 min, medium 90 min, full_on 120 min, unstated 90 min).

Unused time is the day's window with nothing planned: a later start, waits and an early end together (fewer is better; rest, meals and wandering are planned, so they don't count).

| Traveller | Unused per day | Rest | Meals | Wandering | Waits (count, total, longest) | Later starts | Travel per day | Meals named | Titles |
|---|---|---|---|---|---|---|---|---|---|
| sam | 168 min, 10 min | 110 min | 192 min | 153 min | 0, 0 min, 0 min | none | 90 min, 122 min ⚠ | 3 of 3 | ok |
| priya | 120 min, 215 min, 225 min | 113 min | 135 min | 0 min | 0, 0 min, 0 min | 24 min, 26 min, 28 min | 86 min, 102 min ⚠, 57 min | 0 of 3 | 0 alike, 2 long ⚠ |
| family | 66 min, 112 min | 176 min | 90 min | 0 min | 0, 0 min, 0 min | none | 110 min ⚠, 71 min ⚠ | 0 of 2 | 0 alike, 1 long ⚠ |
| jonas | 140 min | 132 min | 45 min | 0 min | 0, 0 min, 0 min | none | 83 min ⚠ | 0 of 1 | ok |
| friends | 83 min, 140 min | 30 min | 237 min | 73 min | 0, 0 min, 0 min | none | 149 min ⚠, 117 min | 2 of 4 | ok |
| margaret | 115 min, 187 min, 170 min | 74 min | 135 min | 0 min | 0, 0 min, 0 min | none | 40 min, 38 min, 64 min ⚠ | 0 of 3 | ok |
| jonas+full | 146 min | 136 min | 45 min | 0 min | 0, 0 min, 0 min | none | 83 min ⚠ | 0 of 1 | ok |
| friends+relaxed | 160 min, 107 min | 78 min | 247 min | 83 min | 0, 0 min, 0 min | 30 min | 115 min, 107 min | 2 of 4 | ok |

**Remaining time (G2c measures, m346):** each day's free time in periods over 20 min (a later start, waits and the end of the day), the longest, whether the plan says it, why it's there (chosen on a relaxed day; nothing strong enough to add; waiting for a place's time) and whether the plan offers something to do with it at the end of the day (staying on where they are):

| Traveller | Day feel | Each day: main places / asked · free time · longest · said · why · useful |
|---|---|---|
| sam | full | 3/3 · 163 min · 163 min · yes · nothing strong enough to add · yes; 4/3 · 0 min · 0 min · yes · – · – |
| priya | balanced | 5/3 · 115 min · 91 min · yes · nothing strong enough to add · no; 3/3 · 202 min · 176 min · yes · nothing strong enough to add · yes; 3/3 · 215 min · 187 min · yes · nothing strong enough to add · yes |
| family | balanced | 5/3 · 53 min · 53 min · yes · nothing strong enough to add · no; 3/3 · 107 min · 107 min · yes · nothing strong enough to add · yes |
| jonas | relaxed | 3/3 · 120 min · 120 min · yes · chosen (relaxed) · no |
| friends | full | 5/4 · 58 min · 58 min · yes · nothing strong enough to add · no; 4/4 · 120 min · 120 min · yes · nothing strong enough to add · no |
| margaret | relaxed | 2/2 · 105 min · 105 min · yes · chosen (relaxed) · yes; 2/2 · 177 min · 177 min · yes · chosen (relaxed) · yes; 2/2 · 165 min · 165 min · yes · chosen (relaxed) · no |
| jonas+full | full | 3/3 · 141 min · 141 min · yes · nothing strong enough to add · yes |
| friends+relaxed | relaxed | 4/4 · 145 min · 115 min · yes · chosen (relaxed) · no; 4/4 · 67 min · 67 min · yes · chosen (relaxed) · no |

**Journeys (m355, measured; G11 still judges the whole journey):** walking (minutes and km), Tube or bus (door to door: the walk to the station and the wait are inside the estimate; legs), the waits the day states, and the whole journey. ⚠ marks walking over 45 min a day for a gentle traveller with children, or Tube and bus over the pace's budget on their own.

| Traveller | Pace | Each day: walk min · km · Tube/bus min (legs) · waits · whole journey |
|---|---|---|
| sam | medium | 11 · 0.8 km · 79 (3) · 0 · 90; 62 · 4.7 km · 60 (2) · 0 · 122 |
| priya | medium | 86 · 6.5 km · 0 (0) · 0 · 86; 19 · 1.4 km · 83 (3) · 0 · 102; 34 · 2.5 km · 23 (1) · 0 · 57 |
| family | gentle | 29 · 2.2 km · 81 (3) ⚠ · 0 · 110; 19 · 1.4 km · 52 (1) · 0 · 71 |
| jonas | gentle | 53 · 4.0 km · 30 (1) · 0 · 83 |
| friends | full_on | 46 · 3.5 km · 103 (4) · 0 · 149; 28 · 2.1 km · 89 (3) · 0 · 117 |
| margaret | gentle | 40 · 3.0 km · 0 (0) · 0 · 40; 38 · 2.9 km · 0 (0) · 0 · 38; 10 · 0.8 km · 54 (1) · 0 · 64 |
| jonas+full | gentle | 53 · 4.0 km · 30 (1) · 0 · 83 |
| friends+relaxed | full_on | 40 · 3.0 km · 75 (3) · 0 · 115; 13 · 1.0 km · 94 (3) · 0 · 107 |

**Costs (m350, measured):** each day's cost per person (entry, food and fares, from the plan's own summary) against the person's daily budget, and for the whole party at each person's own price (m353: children's prices where the card's source gives them; otherwise the adult price, named). Fares are TfL's adult fares for everyone: children's fares aren't verified yet.

| Traveller | Party | Budget a day | Each day: per person · whole party |
|---|---|---|---|
| sam | 1 adult | £40.0 | £37.80 · £37.80; £38.00 · £38.00 |
| priya | 2 adults | £70.0 | £15.00 · £30.00; £23.90 · £47.80; £30.00 · £60.00 |
| family | 2 adults, 2 children | £40.0 | £23.90 · £95.60; £31.90 · £127.60 (children's price not known: The Uber Boat up the riv) |
| jonas | 1 adult | £20.0 | £18.00 · £18.00 |
| friends | 4 adults | £70.0 | £48.40 · £193.60; £59.80 · £239.20 |
| margaret | 2 adults | none | £15.00 · £30.00; £27.00 · £54.00; £40.90 · £81.80 |
| jonas+full | 1 adult | £20.0 | £18.00 · £18.00 |
| friends+relaxed | 4 adults | £70.0 | £50.90 · £203.60; £56.80 · £227.20 |

**Generic reasons (measured; target: none for a traveller who answered onboarding, m353):** 8 of 62 planned places give only a general reason ("suits most people").

**Loved places with no card yet** (catalogue gaps, measured): Big Ben and Parliament Square; Camden Market; Hampstead Heath ponds (swimming); IFS Cloud Cable Car; Primrose Hill at sunset; Regent's Canal walk from Little Venice


**Extra places** (Abram: "it must match the person's actual preferences"): 11 places beyond the number a day each person asked for. The rule: a day holds at most that number of places with under a 0.65 chance of Good (the planner's own estimate), so every place beyond it is a strong match. Days breaking it: 0. The weaker places, within each day's own number:

- sam 2026-12-05 (5 places, 3 asked): The Hunterian: the art and science o (museum) 0.64; Quiet treasures in the British Libra (gallery) 0.61
- priya 2026-12-06 (3 places, 3 asked): An unhurried hour in the Wellcome Co (museum) 0.63
- jonas 2026-12-04 (3 places, 3 asked): The Hunterian: the art and science o (museum) 0.63
- friends 2026-12-05 (4 places, 4 asked): Beigel Bake: a salt beef bagel on Br (bakery) 0.64
- jonas+full 2026-12-04 (3 places, 3 asked): The Hunterian: the art and science o (museum) 0.63
- friends+relaxed 2026-12-05 (5 places, 4 asked): A park break in Victoria Embankment  (garden) 0.62; A steak and dripping chips at Flat I (restaurant) 0.64

**How each day ends:** sam: A heated outdoor swim at London Fields at 17:17, Fresh pasta at Padella, by Borough Mar at 20:00; priya: Waterloo Bridge at sunset, both ways at 16:29, The Natural History Museum: into the w at 15:04, Quiet treasures in the British Library at 14:53; family: St Dunstan-in-the-East: a ruined churc at 16:07, The Uber Boat up the river from Greenw at 15:13; jonas: A park break: the Serpentine in Hyde P at 16:00; friends: Down Villiers Street until the river o at 20:02, Dinner near Granary Square and Coal Dr at 19:00; margaret: Into the Turbine Hall and the free gal at 15:15, British Museum: Egypt galleries, the G at 14:03, Lunch near Battersea Power Station Pie at 14:15; jonas+full: A park break: the Serpentine in Hyde P at 15:39; friends+relaxed: Dinner near Sky Garden at 19:05, Dinner near Granary Square and Coal Dr at 19:53

**Unused time, all 16 days:** 2164 min, a mean of 135 min a day.

**The largest waits, and what they wait for:**

**The same stop for 3 or more of the 6 travellers** (variety; fewer is better): m_wellcome_reading_room (4), m_wahaca_southbank (3), m_st_dunstan_garden (3), m_sky_garden (3), m_park_break_hyde (3), m_london_fields_lido (3), m_hunterian_museum (3), m_garden_at_120 (3), a_kings_cross_canal (3)

**Relaxed runs within 15 min of the 3 h limit** (looked at, either side): friends+relaxed 2026-12-04 182 min (fails)

**Relaxed days whose only pause is the person's own time** (not counted as recovery): none

**The test measures a good trip; it doesn't define one.** Never make a traveller's day worse to turn a check green (Abram, 24 Nov).

## Each failure (run 1)

- **sam G2b:** 2026-12-04 full, but ends 163 min early
- **sam G11:** 2026-12-05 122 min of travel, budget 90 (medium): 62 min walking, 60 min by Tube or bus; mostly walking
- sam G2 (original, not a blocker): 2026-12-04 ends 163 min early
- sam G4 old kind rule (not a blocker since m369): 2026-12-05 The Hunterian: the art and science of su (museum, like a place they didn't enjoy)
- sam G4 old kind rule (not a blocker since m369): 2026-12-05 An unhurried hour in the Wellcome Collec (museum, like a place they didn't enjoy)
- **priya G2b:** 2026-12-04 balanced, but ends 91 min early
- **priya G2b:** 2026-12-05 balanced, but ends 176 min early
- **priya G2b:** 2026-12-06 balanced, but ends 187 min early
- priya G2 (original, not a blocker): 2026-12-04 ends 91 min early
- priya G2 (original, not a blocker): 2026-12-05 ends 176 min early
- priya G2 (original, not a blocker): 2026-12-06 ends 187 min early
- **family G2b:** 2026-12-05 balanced, but ends 107 min early
- **family G11:** 2026-12-04 110 min of travel, budget 60 (gentle): 29 min walking, 81 min by Tube or bus; mostly Tube or bus
- family G2 (original, not a blocker): 2026-12-04 ends 53 min early
- family G2 (original, not a blocker): 2026-12-05 ends 107 min early
- **jonas G11:** 2026-12-04 83 min of travel, budget 60 (gentle): 53 min walking, 30 min by Tube or bus; mostly walking
- jonas G2 (original, not a blocker): 2026-12-04 ends 120 min early
- **friends G2b:** 2026-12-04 full, but ends 58 min early
- **friends G2b:** 2026-12-05 full, but ends 120 min early
- **friends G11:** 2026-12-04 149 min of travel, budget 120 (full_on): 46 min walking, 103 min by Tube or bus; mostly Tube or bus
- friends G2 (original, not a blocker): 2026-12-04 ends 58 min early
- friends G2 (original, not a blocker): 2026-12-05 ends 120 min early
- margaret G2 (original, not a blocker): 2026-12-04 ends 105 min early
- margaret G2 (original, not a blocker): 2026-12-05 ends 177 min early
- margaret G2 (original, not a blocker): 2026-12-06 ends 165 min early
- **jonas+full G2b:** 2026-12-04 full, but ends 141 min early
- **jonas+full G11:** 2026-12-04 83 min of travel, budget 60 (gentle): 53 min walking, 30 min by Tube or bus; mostly walking
- jonas+full G2 (original, not a blocker): 2026-12-04 ends 141 min early
- **friends+relaxed G2b:** 2026-12-04 relaxed, but 182 min of visits without a scheduled break
- **friends+relaxed G2b:** 2026-12-05 relaxed, but 279 min of visits without a scheduled break
- friends+relaxed G2 (original, not a blocker): 2026-12-04 ends 115 min early
- friends+relaxed G2 (original, not a blocker): 2026-12-05 ends 67 min early
