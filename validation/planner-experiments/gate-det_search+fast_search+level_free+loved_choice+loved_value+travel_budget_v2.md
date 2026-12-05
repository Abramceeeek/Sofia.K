# The London gate (m326)

Run on 5 Dec 2026, from Brain commit 731a1fa.

**An experiment, not the planner as it is:** planner experiments det_search, fast_search, level_free, loved_choice, loved_value, travel_budget_v2 on (m376). Nothing live changes.

**NOT PASSED.** Six synthetic travellers, and two more Day Feel combinations, through the real planner (`scripts/london_gate.py`). London passes only when every check passes in every run.

G1 gap ≤ 20 min · **G2a** the places asked for (meals apart), no more than the day feel adds · **G2b** the day matches Relaxed, Balanced or Full · **G2c** time left at the end is said on the plan · G3 a loved place reflected · G4 no place they didn't enjoy, and no kind they said isn't for them · G5 age and booking rules · G6 every Why and best-time line true · G7 a gentle pace kept · G8 no journey longer than its visit · **G9** open for the whole visit that date · **G10** a sunset stop at sunset · **G11** travel within 20 min of the pace's target (soft) · **G11h** never over the traveller's own travel limit (hard) · **G12** no serious route defect (a walkable link by Tube, back over a ride's course, a return after going far away) · **G13** no false or contradictory reason · **G14** a change to the day says what it changed, its cost included · **G15** two substantial meals at least three hours apart (a tasting or a snack never counts)

All of these block a release (m350). The measures further down are for a person to review.

**G2 (original)** (no day ending more than 45 min early) is reported for comparison with the earlier reports, as Abram asked, and no longer blocks (m346). **G4 old kind rule** (no stop of a kind the person didn't enjoy one place of) is counted the same way and no longer blocks (m369): Abram's rule is that one disliked place never bans its kind. **G11x** (over the travel target only because of places the traveller explicitly asked for, and said so on the plan) is listed and doesn't block (m386).

| Traveller | Day feel | G1 | G2a | G2b | G2c | G3 | G3b | G4 | G5 | G6 | G7 | G8 | G9 | G10 | G11 | G11h | G12 | G13 | G14 | G15 | G2 original |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sam | full | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | – |
| priya | balanced | ✅ | ✅ | ❌ 2 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 2 |
| family | balanced | ✅ | ✅ | ✅ | ✅ | ❌ 1 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ 1 | ✅ | ✅ | ✅ | ✅ | ✅ | 1 |
| jonas | relaxed | ✅ | ✅ | ✅ | ✅ | ❌ 1 | ❌ 1 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 1 |
| friends | full | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ 1 | ✅ | ✅ | ✅ | ✅ | ✅ | – |
| margaret | relaxed | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ 1 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 3 |
| jonas+full | full | ✅ | ✅ | ✅ | ✅ | ❌ 1 | ❌ 1 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ 1 | ✅ | ✅ | ✅ | ✅ | ✅ | – |
| friends+relaxed | relaxed | ✅ | ✅ | ❌ 2 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 2 |

Failures in total (run 1): G1 0, G2a 0, G2b 4, G2c 0, G3 3, G3b 3, G4 0, G5 0, G6 0, G7 0, G8 0, G9 0, G10 0, G11 3, G11h 0, G12 0, G13 0, G14 0, G15 0; G2 original 7 for the six travellers (9 with the two combinations); G4 old kind rule 5 (not a blocker since m369); G11x accepted exceptions 0 (listed, not a blocker: m386)

## Repeatability

2 runs of the same commit and settings (solver limit 1.0 s a search, 4 CPUs). The solver stops at a time limit, so a run can differ slightly from the next; the tables below are run 1, and this table is every run.

| Run | G1 | G2a | G2b | G2c | G3 | G3b | G4 | G5 | G6 | G7 | G8 | G9 | G10 | G11 | G11h | G12 | G13 | G14 | G15 | G2 original (six; all eight) | Unused time | Waits mid-day | Days over the travel budget | Minutes over it | Different places |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 4 | 0 | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 7; 9 | 1726 min | 2, 109 min | 8 of 16 | 157 min | 93 |
| 2 | 0 | 0 | 4 | 0 | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 7; 9 | 1726 min | 2, 109 min | 8 of 16 | 157 min | 93 |

## Quality measures (reviewed, not pass or fail)

Free time is split by kind, as Abram asked: rest, meals and wandering are part of a good day; the waits are stated on the next stop, with what they wait for. Travel is compared with a day's budget for the person's pace (gentle 60 min, medium 90 min, full_on 120 min, unstated 90 min).

Unused time is the day's window with nothing planned: a later start, waits and an early end together (fewer is better; rest, meals and wandering are planned, so they don't count).

| Traveller | Unused per day | Rest | Meals | Wandering | Waits (count, total, longest) | Later starts | Travel per day | Meals named | Titles |
|---|---|---|---|---|---|---|---|---|---|
| sam | 22 min, 35 min | 118 min | 252 min | 143 min | 0, 0 min, 0 min | none | 101 min ⚠, 98 min ⚠ | 3 of 3 | ok |
| priya | 120 min, 135 min, 41 min | 174 min | 135 min | 0 min | 0, 0 min, 0 min | 24 min, 25 min | 86 min, 87 min, 105 min ⚠ | 0 of 3 | 0 alike, 1 long ⚠ |
| family | 104 min, 88 min | 121 min | 90 min | 0 min | 0, 0 min, 0 min | 41 min, 58 min | 76 min ⚠, 93 min ⚠ | 0 of 2 | 0 alike, 1 long ⚠ |
| jonas | 238 min | 98 min | 45 min | 0 min | 0, 0 min, 0 min | none | 49 min | 0 of 1 | 0 alike, 1 long ⚠ |
| friends | 43 min, 38 min | 123 min | 237 min | 78 min | 0, 0 min, 0 min | none | 156 min ⚠, 122 min ⚠ | 2 of 4 | ok |
| margaret | 185 min, 207 min, 216 min | 0 min | 143 min | 0 min | 2, 109 min, 65 min | 60 min | 25 min, 25 min, 38 min | 1 of 3 | ok |
| jonas+full | 21 min | 118 min | 45 min | 0 min | 0, 0 min, 0 min | none | 96 min ⚠ | 0 of 1 | 0 alike, 1 long ⚠ |
| friends+relaxed | 120 min, 113 min | 98 min | 247 min | 83 min | 0, 0 min, 0 min | 35 min | 112 min, 99 min | 2 of 4 | ok |

**Remaining time (G2c measures, m346):** each day's free time in periods over 20 min (a later start, waits and the end of the day), the longest, whether the plan says it, why it's there (chosen on a relaxed day; nothing strong enough to add; waiting for a place's time) and whether the plan offers something to do with it at the end of the day (staying on where they are):

| Traveller | Day feel | Each day: main places / asked · free time · longest · said · why · useful |
|---|---|---|
| sam | full | 6/3 · 0 min · 0 min · yes · – · –; 4/3 · 0 min · 0 min · yes · – · – |
| priya | balanced | 5/3 · 115 min · 91 min · yes · nothing strong enough to add · no; 4/3 · 110 min · 110 min · yes · nothing strong enough to add · no; 5/3 · 25 min · 25 min · yes · waits for a time · – |
| family | balanced | 5/3 · 97 min · 56 min · yes · nothing strong enough to add · no; 4/3 · 58 min · 58 min · yes · waits for a time · – |
| jonas | relaxed | 3/3 · 208 min · 208 min · yes · chosen (relaxed) · yes |
| friends | full | 6/4 · 30 min · 30 min · yes · waits for a time · –; 5/4 · 31 min · 31 min · yes · waits for a time · – |
| margaret | relaxed | 2/2 · 173 min · 173 min · yes · chosen (relaxed) · yes; 2/2 · 197 min · 197 min · yes · chosen (relaxed) · no; 2/2 · 216 min · 65 min · yes · chosen (relaxed) · yes |
| jonas+full | full | 6/3 · 0 min · 0 min · yes · – · – |
| friends+relaxed | relaxed | 4/4 · 90 min · 55 min · yes · chosen (relaxed) · no; 4/4 · 73 min · 73 min · yes · chosen (relaxed) · no |

**Journeys (m355, measured; G11 still judges the whole journey):** walking (minutes and km), Tube or bus (door to door: the walk to the station and the wait are inside the estimate; legs), the waits the day states, and the whole journey. ⚠ marks walking over 45 min a day for a gentle traveller with children, or Tube and bus over the pace's budget on their own.

| Traveller | Pace | Each day: walk min · km · Tube/bus min (legs) · waits · whole journey |
|---|---|---|
| sam | medium | 52 · 3.9 km · 49 (2) · 0 · 101; 46 · 3.5 km · 52 (2) · 0 · 98 |
| priya | medium | 86 · 6.5 km · 0 (0) · 0 · 86; 87 · 6.5 km · 0 (0) · 0 · 87; 21 · 1.6 km · 84 (3) · 0 · 105 |
| family | gentle | 53 · 4.0 km · 23 (1) · 0 · 76 ⚠; 46 · 3.5 km · 47 (2) · 0 · 93 ⚠ |
| jonas | gentle | 24 · 1.8 km · 25 (1) · 0 · 49 |
| friends | full_on | 23 · 1.7 km · 133 (5) ⚠ · 0 · 156; 49 · 3.7 km · 73 (3) · 0 · 122 |
| margaret | gentle | 25 · 1.9 km · 0 (0) · 0 · 25; 1 · 0.1 km · 24 (1) · 0 · 25; 38 · 2.9 km · 0 (0) · 109 · 38 |
| jonas+full | gentle | 70 · 5.2 km · 26 (1) · 0 · 96 |
| friends+relaxed | full_on | 6 · 0.5 km · 106 (4) · 0 · 112; 34 · 2.5 km · 65 (2) · 0 · 99 |

**Costs (m350, measured):** each day's cost per person (entry, food and fares, from the plan's own summary) against the person's daily budget, and for the whole party at each person's own price (m353: children's prices where the card's source gives them; otherwise the adult price, named). Fares are TfL's adult fares for everyone: children's fares aren't verified yet.

| Traveller | Party | Budget a day | Each day: per person · whole party |
|---|---|---|---|
| sam | 1 adult | £40.0 | £36.90 · £36.90; £40.00 · £40.00 |
| priya | 2 adults | £70.0 | £15.00 · £30.00; £27.00 · £54.00; £23.90 · £47.80 |
| family | 2 adults, 2 children | £40.0 | £18.00 · £72.00; £21.00 · £84.00 |
| jonas | 1 adult | £20.0 | £18.00 · £18.00 |
| friends | 4 adults | £70.0 | £48.40 · £193.60; £59.80 · £239.20 |
| margaret | 2 adults | none | £15.00 · £30.00; £18.00 · £36.00; £24.00 · £48.00 |
| jonas+full | 1 adult | £20.0 | £16.50 · £16.50 |
| friends+relaxed | 4 adults | £70.0 | £57.30 · £229.20; £47.50 · £190.00 |

**Generic reasons (measured; target: none for a traveller who answered onboarding, m353):** 11 of 80 planned places give only a general reason ("suits most people").

**Loved places with no card yet** (catalogue gaps, measured): Big Ben and Parliament Square; Camden Market; Hampstead Heath ponds (swimming); IFS Cloud Cable Car; Primrose Hill at sunset; Regent's Canal walk from Little Venice


**Extra places** (Abram: "it must match the person's actual preferences"): 29 places beyond the number a day each person asked for. The rule: a day holds at most that number of places with under a 0.65 chance of Good (the planner's own estimate), so every place beyond it is a strong match. Days breaking it: 0. The weaker places, within each day's own number:

- sam 2026-12-04 (7 places, 3 asked): A park break in Victoria Embankment  (garden) 0.59; Through the City towers, Bank to Liv (architecture_walk) 0.57
- sam 2026-12-05 (6 places, 3 asked): Through Somerset House to the river  (riverside) 0.62
- priya 2026-12-06 (5 places, 3 asked): A park break: St James's Park and it (park) 0.54; Down Villiers Street until the river (riverside) 0.63; An unhurried hour in the Wellcome Co (museum) 0.55
- margaret 2026-12-06 (3 places, 2 asked): Lunch in the brick-vaulted crypt of  (cafe) 0.64
- jonas+full 2026-12-04 (7 places, 3 asked): Through the City towers, Bank to Liv (architecture_walk) 0.62; Beigel Bake: a salt beef bagel on Br (bakery) 0.64

**How each day ends:** sam: A heated outdoor swim at London Fields at 19:46, A Bombay café supper at Dishoom, Coven at 19:55; priya: Waterloo Bridge at sunset, both ways at 16:29, Tower Bridge at sunset from Alderman S at 16:10, An unhurried hour in the Wellcome Coll at 17:52; family: Tower Bridge at sunset from Alderman S at 16:04, Through Somerset House to the river te at 16:48; jonas: The Garden at 120: a rooftop garden am at 14:32; friends: Down Villiers Street until the river o at 20:30, Dinner near London Fields Lido at 20:29; margaret: British Museum: Egypt galleries, the G at 14:07, Across the Millennium Bridge towards S at 13:43, Through Somerset House to the river te at 16:13; jonas+full: Beigel Bake: a salt beef bagel on Bric at 17:44; friends+relaxed: Dinner near London Fields Lido at 20:05, Dinner near Sky Garden at 19:47

**Unused time, all 16 days:** 1726 min, a mean of 108 min a day.

**The largest waits, and what they wait for:**
- **margaret:** 65 min before Through Somerset House to the river terr (2026-12-06), waiting for its best time
- **margaret:** 44 min before Lunch in the brick-vaulted crypt of St M (2026-12-06), waiting for the day's shape

**The same stop for 3 or more of the 6 travellers** (variety; fewer is better): m_st_dunstan_garden (6), m_park_break_embankment (6), m_garden_at_120 (6), m_rfh_foyers_rest (5), m_sky_garden (4), m_city_towers_walk (4), m_alderman_stairs_sunset (4), m_wahaca_southbank (3), m_to_river_somerset (3), m_millennium_bridge_dome (3), m_london_fields_lido (3), m_beigel_bake_late (3)

**Relaxed runs within 15 min of the 3 h limit** (looked at, either side): none

**Relaxed days whose only pause is the person's own time** (not counted as recovery): none

**The test measures a good trip; it doesn't define one.** Never make a traveller's day worse to turn a check green (Abram, 24 Nov).

## Each failure (run 1)

- sam G4 old kind rule (not a blocker since m369): 2026-12-04 The Hunterian: the art and science of su (museum, like a place they didn't enjoy)
- **priya G2b:** 2026-12-04 balanced, but ends 91 min early
- **priya G2b:** 2026-12-05 balanced, but ends 110 min early
- priya G2 (original, not a blocker): 2026-12-04 ends 91 min early
- priya G2 (original, not a blocker): 2026-12-05 ends 110 min early
- **family G3:** no stop reflects a loved place
- **family G11:** 2026-12-05 93 min of travel, budget 60 (gentle): 46 min walking, 47 min by Tube or bus; mostly Tube or bus
- family G2 (original, not a blocker): 2026-12-04 ends 56 min early
- **jonas G3:** no stop reflects a loved place
- **jonas G3b:** Hyde Park, loved, not in the 1-day trip
- jonas G2 (original, not a blocker): 2026-12-04 ends 208 min early
- jonas G4 old kind rule (not a blocker since m369): 2026-12-04 St Dunstan-in-the-East: a ruined church  (historic_site, like a place they didn't enjoy)
- jonas G4 old kind rule (not a blocker since m369): 2026-12-04 The Garden at 120: a rooftop garden amon (roof_garden, like a place they didn't enjoy)
- **friends G11:** 2026-12-04 156 min of travel, budget 120 (full_on): 23 min walking, 133 min by Tube or bus; mostly Tube or bus
- **margaret G3b:** Uber Boat on the Thames, loved, not in the 3-day trip
- margaret G2 (original, not a blocker): 2026-12-04 ends 173 min early
- margaret G2 (original, not a blocker): 2026-12-05 ends 197 min early
- margaret G2 (original, not a blocker): 2026-12-06 ends 47 min early
- **jonas+full G3:** no stop reflects a loved place
- **jonas+full G3b:** Hyde Park, loved, not in the 1-day trip
- **jonas+full G11:** 2026-12-04 96 min of travel, budget 60 (gentle): 70 min walking, 26 min by Tube or bus; mostly walking
- jonas+full G4 old kind rule (not a blocker since m369): 2026-12-04 The Garden at 120: a rooftop garden amon (roof_garden, like a place they didn't enjoy)
- jonas+full G4 old kind rule (not a blocker since m369): 2026-12-04 St Dunstan-in-the-East: a ruined church  (historic_site, like a place they didn't enjoy)
- **friends+relaxed G2b:** 2026-12-04 relaxed, but 217 min of visits without a scheduled break
- **friends+relaxed G2b:** 2026-12-05 relaxed, but 274 min of visits without a scheduled break
- friends+relaxed G2 (original, not a blocker): 2026-12-04 ends 55 min early
- friends+relaxed G2 (original, not a blocker): 2026-12-05 ends 73 min early
