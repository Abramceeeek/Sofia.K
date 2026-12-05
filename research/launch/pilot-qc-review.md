# Pilot QC review: the 10 London place records (Worker C, 29 Nov 2026)

**Decision.** Don't promote any record as it stands. **Keep for review 4** (Frith Street Gallery, Mall Galleries, National Maritime Museum, Wellington Arch). **Fix first 4** (Fan Museum, Frameless, Hamiltons, Ranger's House). **Reject 2** (Floating Pocket Park, Pace Gallery). Most quotes are faithful, and no quote is fabricated. The faults are one overreach on a closure, one price that misleads, important stored facts left out, and weak gap fit. I read each record against its stored pages (not only the quoted line).

## 1. Do the quotes support the claims?

Problems, by record and claim:

- **p_rangers_house `rh_closed` (the most serious).** The claim says "Not open now". The quote says only "Open on select dates in 2027. Dates released soon." It doesn't say the house is closed in December 2026. That is an inference, written as a hard closure. It happens to be probably right, but under the evidence rules, missing isn't negative, and a closure rule needs a verified source. Restate it as "next opening: select 2027 dates, none released; December 2026 status not stated", or find the prices-and-opening-times page (not crawled).
- **p_frameless `fr_price`.** "Tickets from £21.50 (general admission)" is understated. On the stored ticket page, £21.50 is the Family Bundle price per person. The listed prices are Adult (16+) £29.50, Senior £21, Child £20, Family £21.50 and Toddler £10.50, and the calendar shows £22 on one date. A solo adult (Jonas) wouldn't pay £21.50. The text also carries a Black Friday 20% promotion (27-30 Nov), which has ended by the gate dates. Record per ticket type, and don't call a lead-in "from" price the price.
- **p_frameless `fr_age`.** It says under-18s "must leave by 6pm". `/opening-hours/` adds that they "must arrive by 4pm", and the tickets page says the Child ticket is "not available after 4pm on Fridays and Saturdays". Both conditions are missing, and these are the gate's Friday and Saturday.
- **p_frameless `fr_access`** is the venue's own statement, labelled as such. Fine. But the FAQ gives the real detail (level entrance, lifts, galleries in the basement, escalators and a staircase), and the record says "Step-free details beyond the venue's own statement" are unknown. They are stored.
- **p_frameless source.** The "official" tickets URL redirects to `tickets.frameless.com`, a ticketing platform, not the venue's own site. Label that.
- **p_wellington_arch `wa_hours`.** The quote is the page-header summary. The dedicated "Prices and Opening Times" page wasn't crawled, so winter closures (24-26 Dec) and the price are not checked. "Closed Monday and Tuesday" is inferred from "Wed-Sun". "Open Wed-Sun" covers the gate's Fri 4, Sat 5 and Sun 6 Dec, which is useful. Mark the Mon/Tue closure as inferred.
- **p_wellington_arch `wa_lift`.** This is a verified-looking current notice, but `wa_balcony` is `central: true` and scores views 2 with no condition. With the lift out, the climb may be stairs only, and nobody has recorded that. Link the two.
- **p_fan_museum `fm_hours`.** "Closed Sunday and Monday" is inferred (the page lists only Tue-Sat). Reasonable, but state it as inferred. A pre-book paragraph on the same page ("pre-book admission… you must show the confirmation") sits awkwardly beside "buy in person on the day", so the booking claim is oversimplified.
- **p_hamiltons_gallery `hg_free` and `hg_nobook`** are the same quote used for two claims. Acceptable, but merge them.
- **p_national_maritime_museum `nmm_hours`.** The quote is the Royal Museums Greenwich (parent) page, but the line quoted is the NMM's own entry. This is fine, and the note says so. Last entry 4.15 is correct.
- **p_national_maritime_museum `nmm_astro_price`.** Correct for the stored page. It is a paid add-on (£8 or £18), so the gate's "free museum" assumption fails for the headline experience. `e_nmm_astronomers` is fine, but state clearly that it is separate from the free galleries.
- **p_mall_galleries `mg_access`.** The restatement drops "fully". Low risk. **`mg_now`:** the exhibition runs 26 Nov to 12 Dec and covers the gate dates, but whether it is free or £7 isn't known, and the record says so.
- **p_pace_gallery `pace_now`.** The homepage is global. The word "London" there is a label, and no address or visiting detail is stored. The claim is hedged correctly, but it can't be planned from.
- **p_frith_street_gallery `fsg_hours`.** The hours are a footer shared by two addresses (Golden Square and 60 Frith Street). The exhibition is at Golden Square. The note flags it, but the claim states the hours flatly. Saturday "(during exhibitions)" is true while Jaki Irvine runs (to 23 Jan).

## 2. Interpretations

- **p_floating_pocket_park `fpp_calm`** carries `peaceful: 1` and `outdoors: 1` on the estate's own marketing ("little oasis of calm"). The landlord is selling an office-and-retail estate, and the same page says "a very busy part of London". Marketing taken as a score. The "London's only floating park" line (`fpp_park`) is also an unverified superlative, and the copy is dated 2022. Drop the peaceful score.
- **p_wellington_arch `wa_balcony`** gives views 2 as a primary appeal from "panoramic views over central London" (marketing wording). Researched at best, and the primary appeal is arguably too strong until the real height and any restrictions are known. `wa_sculpture` ("largest bronze sculpture in Europe") is a venue superlative stated unattributed.
- **p_national_maritime_museum `nmm_library`** supports `learning: 1`. That stretches it: the Caird Library is a research archive, and the page doesn't say it is open to casual visitors. `nmm_stories` ("epic stories") is correctly noted as marketing.
- **p_fan_museum `fm_contents`** gives culture 2 from "devoted entirely to the fan". That is the museum's description of its subject, which is acceptable. The word "award-winning" is correctly ignored.
- **p_frameless `fr_immersive`** is correctly noted as the venue's own word. Fine.

## 3. Unknowns that the stored pages answer

- **Fan Museum:** family ticket £10 (up to 2 adults and 3 children), concessions £3, free entry for under-7s and disabled visitors, free seniors on Wednesdays, and "the Orangery is no longer available as a public café" (no tea stop). Also the current exhibition (to 9 Jan). The family is the target traveller, so the £10 ticket is the key miss.
- **Hamiltons:** hours are stated (Mon-Fri 10-6 "September-May only", Sat 11-4, closed on bank holidays). The record's `needs` says they are "not stated plainly", and no hours fact was written. For Fri 4 and Sat 5 Dec this is decisive. Sunday is not stated.
- **Mall Galleries:** the full concession list (under-25s free, students £3.50), cashless site, café on site, no cloakroom, and the other exhibition running to 31 Dec.
- **Frameless:** timed entry, with advance booking strongly recommended (a booking fact is missing), last entry two hours before closing, and a PG-style content warning. Opening times weren't stated on the stored page (that gap is real).
- **NMM:** the Royal Observatory is temporarily closed (relevant to any Greenwich family plan), and Queen's House (free) is next door.
- **Rangers House:** the stored text confirms no 2026 dates, a Bridgerton link, and an address. Nothing else is recoverable.

## 4. Gap fit

- **Jonas (Fri 4 Dec, under £20, gentle, nature, quiet).** Gallery records can serve a quiet low-spend day only weakly, because his interest is nature. **Mall Galleries** (St James's, about 1 km from the centre; free unless the exhibition charges; hours unknown) is the best fit. **Frith Street** (Soho; open Fri 11-6; price unknown) and **Hamiltons** (Mayfair; free; Fri 10-6; about 1 km from Hyde Park) are plausible 30-45 minute stops, but only commercial galleries. **Floating Pocket Park** is the only outdoor place and is too thin to plan. The B gap asked for parks and gardens and returned none.
- **Hyde Park pull (family and Jonas).** **Wellington Arch** (Hyde Park Corner, open Fri-Sun, price and lift unknown) is the strongest record, and it is on the park's edge. **Frameless** (Marble Arch) is next to the park but is a ticketed, high-spend, dark digital show, not a "park-lover's" place, and it is poor for a low-spend day.
- **Family near Greenwich.** **NMM** is the best record: free, 10-5, and the Astronomers gallery has a clear audience (ages 4-104, £8). **Fan Museum** is a short walk from the park and cheap (£10 family), but it is **closed Sunday 6 Dec** and a niche subject. **Ranger's House** is closed, so it is useless for the gate and shouldn't be offered.

## 5. Pipeline lessons

1. **Crawl the right pages.** Ranger's House and Wellington Arch crawled `/stonehenge/` and the Battle of Hastings page, while the venue's own "Prices and Opening Times" page was missed. Follow only the venue's own sub-pages (hours, prices, access, visit).
2. **Make extraction exhaustive for hard facts.** A fact stated on a stored page must become a claim (Hamiltons' hours, the Fan Museum's family ticket). Add a check that flags a stored page containing price, hours or "free" text that no claim cites.
3. **Never turn an absence into a closure or score.** Reject claims that restate "not stated" as negative (`rh_closed`), and require each interpretation score to cite a non-marketing quote.
4. **Per-ticket-type prices and conditions.** Record the adult price separately from a "from" price, and keep the conditions (arrive by, not after, last entry, seasonal).
5. **Discovery and matching.** Gap A and B returned commercial galleries and almost no parks or gardens, so the candidate filter ignored the gate's real need. Rank candidates by gap fit (free or low price, outdoors or quiet, distance) before researching. Reject a stub (Pace: no address, hours or price) at the crawl stage. Add `expires` and the date-open check (gate dates) to validation, since no record carries `expires`.
