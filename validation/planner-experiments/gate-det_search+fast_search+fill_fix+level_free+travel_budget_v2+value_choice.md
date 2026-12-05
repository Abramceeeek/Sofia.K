# The London gate (m326)

Run on 5 Dec 2026, from Brain commit f848d5e.

**An experiment, not the planner as it is:** planner experiments det_search, fast_search, fill_fix, level_free, travel_budget_v2, value_choice on (m376). Nothing live changes.

**NOT PASSED.** Six synthetic travellers, and two more Day Feel combinations, through the real planner (`scripts/london_gate.py`). London passes only when every check passes in every run.

G1 gap ≤ 20 min · **G2a** the places asked for (meals apart), no more than the day feel adds · **G2b** the day matches Relaxed, Balanced or Full · **G2c** time left at the end is said on the plan · G3 a loved place reflected · G4 no place they didn't enjoy, and no kind they said isn't for them · G5 age and booking rules · G6 every Why and best-time line true · G7 a gentle pace kept · G8 no journey longer than its visit · **G9** open for the whole visit that date · **G10** a sunset stop at sunset · **G11** travel within 20 min of the pace's target (soft) · **G11h** never over the traveller's own travel limit (hard) · **G12** no serious route defect (a walkable link by Tube, back over a ride's course, a return after going far away) · **G13** no false or contradictory reason · **G14** a change to the day says what it changed, its cost included · **G15** two substantial meals at least three hours apart (a tasting or a snack never counts)

All of these block a release (m350). The measures further down are for a person to review.

**G2 (original)** (no day ending more than 45 min early) is reported for comparison with the earlier reports, as Abram asked, and no longer blocks (m346). **G4 old kind rule** (no stop of a kind the person didn't enjoy one place of) is counted the same way and no longer blocks (m369): Abram's rule is that one disliked place never bans its kind. **G11x** (over the travel target only because of places the traveller explicitly asked for, and said so on the plan) is listed and doesn't block (m386).

| Traveller | Day feel | G1 | G2a | G2b | G2c | G3 | G3b | G4 | G5 | G6 | G7 | G8 | G9 | G10 | G11 | G11h | G12 | G13 | G14 | G15 | G2 original |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sam | full | ✅ | ✅ | ❌ 2 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ 1 | 2 |
| priya | balanced | ✅ | ✅ | ❌ 3 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ 1 | ✅ | ✅ | ✅ | ✅ | ✅ | 3 |
| family | balanced | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ 2 | ✅ | ✅ | ✅ | ✅ | ✅ | 1 |
| jonas | relaxed | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ 1 | ✅ | ✅ | ✅ | ✅ | ✅ | 1 |
| friends | full | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ 2 | ✅ | ✅ | ✅ | ✅ | ✅ | – |
| margaret | relaxed | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 3 |
| jonas+full | full | ✅ | ✅ | ❌ 1 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ 1 | ✅ | ✅ | ✅ | ✅ | ✅ | 1 |
| friends+relaxed | relaxed | ✅ | ✅ | ❌ 2 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 2 |

Failures in total (run 1): G1 0, G2a 0, G2b 8, G2c 0, G3 0, G3b 0, G4 0, G5 0, G6 0, G7 0, G8 0, G9 0, G10 0, G11 7, G11h 0, G12 0, G13 0, G14 0, G15 1; G2 original 10 for the six travellers (13 with the two combinations); G4 old kind rule 5 (not a blocker since m369); G11x accepted exceptions 0 (listed, not a blocker: m386)

## Repeatability

2 runs of the same commit and settings (solver limit 1.0 s a search, 4 CPUs). The solver stops at a time limit, so a run can differ slightly from the next; the tables below are run 1, and this table is every run.

| Run | G1 | G2a | G2b | G2c | G3 | G3b | G4 | G5 | G6 | G7 | G8 | G9 | G10 | G11 | G11h | G12 | G13 | G14 | G15 | G2 original (six; all eight) | Unused time | Waits mid-day | Days over the travel budget | Minutes over it | Different places |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 7 | 0 | 0 | 0 | 0 | 1 | 10; 13 | 1849 min | 0, 0 min | 10 of 16 | 292 min | 83 |
| 2 | 0 | 0 | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 7 | 0 | 0 | 0 | 0 | 1 | 10; 13 | 1849 min | 0, 0 min | 10 of 16 | 292 min | 83 |

## Quality measures (reviewed, not pass or fail)

Free time is split by kind, as Abram asked: rest, meals and wandering are part of a good day; the waits are stated on the next stop, with what they wait for. Travel is compared with a day's budget for the person's pace (gentle 60 min, medium 90 min, full_on 120 min, unstated 90 min).

Unused time is the day's window with nothing planned: a later start, waits and an early end together (fewer is better; rest, meals and wandering are planned, so they don't count).

| Traveller | Unused per day | Rest | Meals | Wandering | Waits (count, total, longest) | Later starts | Travel per day | Meals named | Titles |
|---|---|---|---|---|---|---|---|---|---|
| sam | 100 min, 184 min | 26 min | 164 min | 153 min | 0, 0 min, 0 min | 47 min | 92 min ⚠, 66 min | 2 of 3 | ok |
| priya | 120 min, 155 min, 177 min | 88 min | 135 min | 0 min | 0, 0 min, 0 min | 24 min, 26 min, 55 min | 86 min, 125 min ⚠, 67 min | 0 of 3 | 0 alike, 1 long ⚠ |
| family | 58 min, 5 min | 156 min | 90 min | 0 min | 0, 0 min, 0 min | none | 114 min ⚠, 100 min ⚠ | 0 of 2 | 0 alike, 1 long ⚠ |
| jonas | 175 min | 118 min | 45 min | 0 min | 0, 0 min, 0 min | none | 92 min ⚠ | 0 of 1 | 0 alike, 1 long ⚠ |
| friends | 28 min, 27 min | 78 min | 247 min | 73 min | 0, 0 min, 0 min | none | 164 min ⚠, 154 min ⚠ | 2 of 4 | ok |
| margaret | 115 min, 187 min, 170 min | 74 min | 135 min | 0 min | 0, 0 min, 0 min | none | 40 min, 38 min, 64 min ⚠ | 0 of 3 | ok |
| jonas+full | 130 min | 89 min | 45 min | 0 min | 0, 0 min, 0 min | none | 101 min ⚠ | 0 of 1 | 0 alike, 1 long ⚠ |
| friends+relaxed | 114 min, 104 min | 50 min | 247 min | 83 min | 0, 0 min, 0 min | 38 min | 118 min, 126 min ⚠ | 2 of 4 | ok |

**Remaining time (G2c measures, m346):** each day's free time in periods over 20 min (a later start, waits and the end of the day), the longest, whether the plan says it, why it's there (chosen on a relaxed day; nothing strong enough to add; waiting for a place's time) and whether the plan offers something to do with it at the end of the day (staying on where they are):

| Traveller | Day feel | Each day: main places / asked · free time · longest · said · why · useful |
|---|---|---|
| sam | full | 5/3 · 60 min · 60 min · yes · nothing strong enough to add · no; 3/3 · 179 min · 132 min · yes · nothing strong enough to add · no |
| priya | balanced | 5/3 · 115 min · 91 min · yes · nothing strong enough to add · no; 4/3 · 142 min · 116 min · yes · nothing strong enough to add · no; 3/3 · 172 min · 117 min · yes · nothing strong enough to add · yes |
| family | balanced | 5/3 · 53 min · 53 min · yes · nothing strong enough to add · no; 4/3 · 0 min · 0 min · yes · – · – |
| jonas | relaxed | 3/3 · 150 min · 150 min · yes · chosen (relaxed) · yes |
| friends | full | 6/4 · 0 min · 0 min · yes · – · –; 5/4 · 0 min · 0 min · yes · – · – |
| margaret | relaxed | 2/2 · 105 min · 105 min · yes · chosen (relaxed) · yes; 2/2 · 177 min · 177 min · yes · chosen (relaxed) · yes; 2/2 · 165 min · 165 min · yes · chosen (relaxed) · no |
| jonas+full | full | 4/3 · 120 min · 120 min · yes · nothing strong enough to add · no |
| friends+relaxed | relaxed | 4/4 · 84 min · 46 min · yes · chosen (relaxed) · yes; 4/4 · 65 min · 65 min · yes · chosen (relaxed) · no |

**Journeys (m355, measured; G11 still judges the whole journey):** walking (minutes and km), Tube or bus (door to door: the walk to the station and the wait are inside the estimate; legs), the waits the day states, and the whole journey. ⚠ marks walking over 45 min a day for a gentle traveller with children, or Tube and bus over the pace's budget on their own.

| Traveller | Pace | Each day: walk min · km · Tube/bus min (legs) · waits · whole journey |
|---|---|---|
| sam | medium | 34 · 2.5 km · 58 (2) · 0 · 92; 40 · 3.0 km · 26 (1) · 0 · 66 |
| priya | medium | 86 · 6.5 km · 0 (0) · 0 · 86; 40 · 3.0 km · 85 (3) · 0 · 125; 43 · 3.2 km · 24 (1) · 0 · 67 |
| family | gentle | 48 · 3.6 km · 66 (2) ⚠ · 0 · 114 ⚠; 19 · 1.4 km · 81 (2) ⚠ · 0 · 100 |
| jonas | gentle | 6 · 0.5 km · 86 (3) ⚠ · 0 · 92 |
| friends | full_on | 60 · 4.5 km · 104 (4) · 0 · 164; 5 · 0.4 km · 149 (4) ⚠ · 0 · 154 |
| margaret | gentle | 40 · 3.0 km · 0 (0) · 0 · 40; 38 · 2.9 km · 0 (0) · 0 · 38; 10 · 0.8 km · 54 (1) · 0 · 64 |
| jonas+full | gentle | 16 · 1.2 km · 85 (3) ⚠ · 0 · 101 |
| friends+relaxed | full_on | 15 · 1.1 km · 103 (4) · 0 · 118; 33 · 2.5 km · 93 (3) · 0 · 126 |

**Costs (m350, measured):** each day's cost per person (entry, food and fares, from the plan's own summary) against the person's daily budget, and for the whole party at each person's own price (m353: children's prices where the card's source gives them; otherwise the adult price, named). Fares are TfL's adult fares for everyone: children's fares aren't verified yet.

| Traveller | Party | Budget a day | Each day: per person · whole party |
|---|---|---|---|
| sam | 1 adult | £40.0 | £37.50 · £37.50; £39.50 · £39.50 |
| priya | 2 adults | £70.0 | £15.00 · £30.00; £23.90 · £47.80; £18.00 · £36.00 |
| family | 2 adults, 2 children | £40.0 | £21.00 · £84.00; £34.90 · £139.60 (children's price not known: The Uber Boat up the riv) |
| jonas | 1 adult | £20.0 | £14.90 · £14.90 |
| friends | 4 adults | £70.0 | £48.40 · £193.60; £52.30 · £209.20 |
| margaret | 2 adults | none | £15.00 · £30.00; £27.00 · £54.00; £40.90 · £81.80 |
| jonas+full | 1 adult | £20.0 | £14.90 · £14.90 |
| friends+relaxed | 4 adults | £70.0 | £48.40 · £193.60; £52.30 · £209.20 |

**Generic reasons (measured; target: none for a traveller who answered onboarding, m353):** 2 of 68 planned places give only a general reason ("suits most people").

**Loved places with no card yet** (catalogue gaps, measured): Big Ben and Parliament Square; Camden Market; Hampstead Heath ponds (swimming); IFS Cloud Cable Car; Primrose Hill at sunset; Regent's Canal walk from Little Venice


**Extra places** (Abram: "it must match the person's actual preferences"): 17 places beyond the number a day each person asked for. The rule: a day holds at most that number of places with under a 0.65 chance of Good (the planner's own estimate), so every place beyond it is a strong match. Days breaking it: 0. The weaker places, within each day's own number:

- sam 2026-12-04 (6 places, 3 asked): Leadenhall Market: Victorian arches  (market_hall) 0.61
- priya 2026-12-06 (4 places, 3 asked): A park break in Victoria Embankment  (garden) 0.54

**How each day ends:** sam: Dinner near Leadenhall Market at 19:00, Canal steps and Coal Drops Yard at Kin at 17:48; priya: Waterloo Bridge at sunset, both ways at 16:29, Tower Bridge at sunset from Alderman S at 16:04, Through Somerset House to the river te at 16:03; family: Tower Bridge at sunset from Alderman S at 16:07, The Uber Boat up the river from Greenw at 17:00; jonas: A park break: the Serpentine in Hyde P at 15:30; friends: A steak and dripping chips at Flat Iro at 21:00, Dinner near Granary Square and Coal Dr at 20:45; margaret: Into the Turbine Hall and the free gal at 15:15, British Museum: Egypt galleries, the G at 14:03, Lunch near Battersea Power Station Pie at 14:15; jonas+full: A park break: the Serpentine in Hyde P at 16:00; friends+relaxed: A steak and dripping chips at Flat Iro at 20:14, Dinner near London Fields Lido at 19:55

**Unused time, all 16 days:** 1849 min, a mean of 116 min a day.

**The largest waits, and what they wait for:**

**The same stop for 3 or more of the 6 travellers** (variety; fewer is better): m_st_dunstan_garden (6), m_garden_at_120 (6), m_alderman_stairs_sunset (4), m_wahaca_southbank (3), m_sky_garden (3), m_park_break_hyde (3), m_flat_iron_covent_garden (3), a_kings_cross_canal (3)

**Relaxed runs within 15 min of the 3 h limit** (looked at, either side): friends+relaxed 2026-12-04 195 min (fails)

**Relaxed days whose only pause is the person's own time** (not counted as recovery): none

**The test measures a good trip; it doesn't define one.** Never make a traveller's day worse to turn a check green (Abram, 24 Nov).

## Each failure (run 1)

- **sam G2b:** 2026-12-04 full, but ends 60 min early
- **sam G2b:** 2026-12-05 full, but ends 132 min early
- **sam G15:** 2026-12-05 A steak and dripping chips at Flat I at 13:20, 80 min after Mexican street food at Wahaca, in sh
- sam G2 (original, not a blocker): 2026-12-04 ends 60 min early
- sam G2 (original, not a blocker): 2026-12-05 ends 132 min early
- sam G4 old kind rule (not a blocker since m369): 2026-12-05 The Hunterian: the art and science of su (museum, like a place they didn't enjoy)
- **priya G2b:** 2026-12-04 balanced, but ends 91 min early
- **priya G2b:** 2026-12-05 balanced, but ends 116 min early
- **priya G2b:** 2026-12-06 balanced, but ends 117 min early
- **priya G11:** 2026-12-05 125 min of travel, budget 90 (medium): 40 min walking, 85 min by Tube or bus; mostly Tube or bus
- priya G2 (original, not a blocker): 2026-12-04 ends 91 min early
- priya G2 (original, not a blocker): 2026-12-05 ends 116 min early
- priya G2 (original, not a blocker): 2026-12-06 ends 117 min early
- **family G11:** 2026-12-04 114 min of travel, budget 60 (gentle): 48 min walking, 66 min by Tube or bus; mostly Tube or bus
- **family G11:** 2026-12-05 100 min of travel, budget 60 (gentle): 19 min walking, 81 min by Tube or bus; mostly Tube or bus
- family G2 (original, not a blocker): 2026-12-04 ends 53 min early
- **jonas G11:** 2026-12-04 92 min of travel, budget 60 (gentle): 6 min walking, 86 min by Tube or bus; mostly Tube or bus
- jonas G2 (original, not a blocker): 2026-12-04 ends 150 min early
- jonas G4 old kind rule (not a blocker since m369): 2026-12-04 The Garden at 120: a rooftop garden amon (roof_garden, like a place they didn't enjoy)
- jonas G4 old kind rule (not a blocker since m369): 2026-12-04 St Dunstan-in-the-East: a ruined church  (historic_site, like a place they didn't enjoy)
- **friends G11:** 2026-12-04 164 min of travel, budget 120 (full_on): 60 min walking, 104 min by Tube or bus; mostly Tube or bus
- **friends G11:** 2026-12-05 154 min of travel, budget 120 (full_on): 5 min walking, 149 min by Tube or bus; mostly Tube or bus
- margaret G2 (original, not a blocker): 2026-12-04 ends 105 min early
- margaret G2 (original, not a blocker): 2026-12-05 ends 177 min early
- margaret G2 (original, not a blocker): 2026-12-06 ends 165 min early
- **jonas+full G2b:** 2026-12-04 full, but ends 120 min early
- **jonas+full G11:** 2026-12-04 101 min of travel, budget 60 (gentle): 16 min walking, 85 min by Tube or bus; mostly Tube or bus
- jonas+full G2 (original, not a blocker): 2026-12-04 ends 120 min early
- jonas+full G4 old kind rule (not a blocker since m369): 2026-12-04 St Dunstan-in-the-East: a ruined church  (historic_site, like a place they didn't enjoy)
- jonas+full G4 old kind rule (not a blocker since m369): 2026-12-04 The Garden at 120: a rooftop garden amon (roof_garden, like a place they didn't enjoy)
- **friends+relaxed G2b:** 2026-12-04 relaxed, but 195 min of visits without a scheduled break
- **friends+relaxed G2b:** 2026-12-05 relaxed, but 352 min of visits without a scheduled break
- friends+relaxed G2 (original, not a blocker): 2026-12-04 ends 46 min early
- friends+relaxed G2 (original, not a blocker): 2026-12-05 ends 65 min early
