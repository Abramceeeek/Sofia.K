# Eastbound Uber Boat to Greenwich: facts and a first measurement (batch 18, m388)

All facts are from Uber Boat by Thames Clippers' own pages, read 2 Dec 2026. The card is a **draft** (`brain/data/moments/m_uber_boat_east_day.yaml`, id `m_uber_boat_east_day`); nothing is ready or live.

| Fact | Source |
|---|---|
| Winter timetable effective 9 November 2026 (routes unchanged); no service 25 and 26 December; bank holidays run the weekend timetable; no closures or December reductions stated at Greenwich, Embankment or London Eye | https://www.thamesclippers.com/plan-your-journey/service-changes and the PDF https://www.thamesclippers.com/media/0bsihnsk/winter-timetable-from-9-november2026-v2.pdf (page 6, Weekend Eastbound) |
| RB1 (daily, Central and East zones) and RB6 (daily, West, Central and East) both call at Embankment and Greenwich; RB2 (weekends) runs Embankment to Battersea only | https://www.thamesclippers.com/routemap |
| Saturday eastbound from Embankment: first 08:57 and last 23:50 (page), from the PDF 29 sailings that reach Greenwich | https://www.thamesclippers.com/plan-your-journey/find-your-pier/embankment-pier ; the PDF |
| Saturday, Embankment to Greenwich on the same boat: 43 to 52 min, median 47 (29 sailings, computed from the PDF's columns). From London Eye: 49-57 (median 52); Bankside: 33-41 (37); Tower: 23-31 (27); Westminster: 53-63 (58) | the PDF, page 6 (worker's computation, columns matched by position) |
| Frequency, Embankment eastbound, Saturday 10:28 to 17:52: 25 sailings, 10 to 29 min apart (mean 18.5); before them 08:57, 09:17, 09:49 | the PDF |
| Fare: adult Oyster/contactless "Central & East" £11.40 off-peak, **£12.40 peak**; weekends are peak all day; "TfL daily cap does not apply to River services"; Embankment to North Greenwich is the page's example needing Central and East | https://www.thamesclippers.com/plan-your-journey/ticket-information (read 2 Dec 2026). The page says fares are effective "until 31 October 2026, after which revised fares will be issued" yet still showed them: **UNVERIFIED that £12.40 is today's fare**, and that Greenwich Pier counts as East. Children's fares not read |
| Accessibility: both Embankment and Greenwich piers are stated accessible; Greenwich access to the vessels step-free from street level, crew supply ramps; Embankment has a ramp for wheelchairs, scooters and prams | embankment-pier page above; https://www.thamesclippers.com/plan-your-journey/find-your-pier/greenwich-pier |
| Westbound comparison: the existing card's 62 min and £22.90 are Greenwich to Battersea (all zones) | `m_uber_boat_west_day.yaml` |

Piers seen: Embankment, Bankside, London Bridge City, Tower, Canary Wharf, Greenland (Surrey Quays), Masthouse Terrace, Greenwich (Cutty Sark's pier). Not every boat calls at every pier (both pier pages). London Eye and Westminster also have eastbound boats to Greenwich (times above); the draft starts at Embankment because it is nearest Charing Cross (the default start).

## Is it useful? A smoke check, not the measurement

`brain/scripts/boat_probe.py` plans the family's trip three ways in temporary copies of the data: as it is; with the draft card treated as ready; and with it ready and the westbound boat cards ruled out. One run at 1 s (`nice -n 5`, other workers sharing the CPU), file `boat-probe-b18-smoke.md`:

- As it is and with the card ready: **identical Saturdays**, 96 min travel (+36 on the 60 target, over the 80), own value -1.216, £34.90, westbound boat planned. The eastbound card is not chosen.
- With the westbound boats ruled out: the eastbound card still is not chosen (travel 104 min, own value +0.28, no boat at all).
- One 4 s diagnostic with `fast_search` (not kept) also left it unchosen, while the day shifted between runs: single runs move a lot, so the lead's 3-run version decides. **So far there is no evidence the card helps; its scores are placeholders (copied from the westbound card), which is the first thing that would change a result.**
