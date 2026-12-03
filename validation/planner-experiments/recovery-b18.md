# The friends' Relaxed Saturday: is there a genuine recovery opportunity? (Batch 18, m386)

**Decision: not yet.** No verified seated venue lies on the afternoon run that makes the day too long. The venues
ODYS has verified, and the ones researched but unverified, either don't break that run or cost the day far more
than D113's tolerance of 0.1 in predicted enjoyment. Automatic coffee stays off. The next step is venue evidence on
the afternoon's own route, not a planner change.

## The day

The friends' Relaxed trip, Saturday 5 Dec 2026, 11:00-21:00.
- **The long run** is the afternoon: the Garden at 120 (the City), then London Fields Lido (Hackney), then the King's
  Cross canal walk, then dinner at King's Cross.
- **Longest run without a scheduled break:** 397 min with today's planner, and 279 min with `fast_search` (Batch 17
  data, `b17-final-eval-*.json.gz`).
- The day ends 67 min early with `fast_search`. So there is time for a 30-minute break without dropping a place, if a
  venue is on the way.

## What the existing and researched cafés can do

`brain/scripts/coffee_probe.py --what-if`. This is every researched café with seating ASSUMED. It is never usable;
it only shows which venues would be worth confirming. The traveller asks for a coffee; one run each; indicative,
because other workers shared the CPU.

| Planner | Venue tried for the Saturday | Outcome |
|---|---|---|
| Today's, with `meal_route` and `travel_said` | British Library, Origin Coffee in the Entrance Hall | It would cut the run to 126 min, but it makes a back-and-forth (route defect), and the other places lose 1.47. Refused. |
| | British Museum, West Café | The run stays at 279 min, and the other places lose 1.05. Refused. |
| | St Martin-in-the-Fields, Café in the Crypt | Route defect; the other places lose 0.77. Refused. |
| `fast_search`, `meal_route` and `travel_said` | Café in the Crypt, St Martin-in-the-Fields, 12:45-13:15 | Kept, because the traveller asked, but **before lunch**. The afternoon run gets longer (279 → 291 min). |

So with the venues ODYS knows, a break either:
- lands outside the long run, which is no recovery; or
- sacrifices clearly better places (1.05-1.47, ten times the tolerance).

**A defect found:** a requested coffee is placed wherever the day scores best. Nothing steers it into the day's
longest run, so it can be kept without helping recovery. For Batch 19: when the purpose is recovery, the coffee
should go inside the longest run, or the day should say that it doesn't break it.

## Venues on the afternoon's own route (official pages, read 2 Dec 2026)

| Place | Seating | Saturday hours | Ticket to reach it | Hot drink |
|---|---|---|---|---|
| **London Fields Lido café** (Better/GLL; [lido page](https://www.better.org.uk/leisure-centre/london/hackney/london-fields-lido), [facilities](https://www.better.org.uk/leisure-centre/london/hackney/london-fields-lido/facilities)) | **Not stated.** "our cafe kiosk, operated by Hoxton Beach"; "Soak in the surrounds of London Fields Park with refreshments" | The centre: "Mon - Sun / 06:30 - 21:00" (week of 30 Nov 2026). The café's own hours aren't given. "Festive period 2026 / Mon - Sun / Closed", with no dates | Not stated for the café | Not stated |
| **The British Library** ([visit](https://www.bl.uk/visit/), [eat, drink, shop](https://www.bl.uk/visit/eat-drink-shop)) | **Implied, not stated for the cafés.** A notice for 3 Dec says the "Upper Ground Floor Atrium and First Floor walkway will close at 16.00 and seating areas there will be unavailable". A photo is captioned "Visitors sitting at the Upper Ground Floor Café" | The building: "Saturday 09.30 – 17.00". Upper Ground Floor Café: "Saturday 09.30 – 16.30". Origin Coffee Entrance Hall: "Saturday 09.30 – 16.30". The whole site is closed on 12-13 Dec | Not stated for the cafés. The Treasures Gallery "is free to visit" | Not stated (only a £3 cup deposit) |
| **King's Cross: Granary Square, Coal Drops Yard** ([kingscross.co.uk](https://www.kingscross.co.uk/)) | The site refused the reader (HTTP 403) | — | — | — |

**None of the three meets the rule** (a real venue whose own page states seating, with hours and a price or a
labelled estimate):
- The British Library is the nearest to qualifying. Its own pages refer to seating areas, but not as a statement
  about its cafés. Like the Ballroom Café, it could be approved on **your check** of the café seating.
- The Lido's kiosk states no seating.

**Even with the British Library confirmed,** the what-if above shows it breaks the run only with a back-and-forth
and a large loss on this day's plan. Its café also closes at 16:30, before the Lido-canal part of the afternoon.

## Recommendation

1. **Your check (about 10 min):** whether the British Library's Upper Ground Floor Café has seating open to
   visitors. If it does, it becomes a usable venue for days near King's Cross; it still doesn't fix this Saturday.
2. **Research for Batch 19 (about 2 h):** seated venues within about 500 m of London Fields and King's Cross's
   Granary Square, from their operators' own pages. King's Cross's own site refuses the reader, so you may need to
   check it yourself.
3. **Batch 19 (about 2 h):** when a requested coffee is for recovery, place it inside the day's longest run, or say
   that it doesn't break it.
4. **Keep automatic coffee off.** Nothing here shows a sensible automatic case.
