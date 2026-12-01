# Batch 17: café evidence for an optional sit-down coffee break

Date: 1 Dec 2026. Trip dates Fri 4 to Sun 6 Dec 2026. Data: `brain/data/pipeline/london/coffee-research.yaml` (last four entries), pages in `pages.yaml` under `cafe:` keys.

## Decision

- **British Museum West Café (Benugo): can be a verified seated break now, on what Claude read itself.** The operator's page states seating, outdoor seating and daily 10:00-17:00. Gaps: no drink price, and no statement on ticket need (ticket_needed unknown).
- **Southbank Ballroom Café: can be approved as Abram decided, but every fact is Abram's report** (`verified_by: Abram (1 Dec 2026)`). southbankcentre.co.uk refused the fetcher (HTTP 403) on three URLs, so Claude has no quote of its own. It has the only price evidence (Americano £3.75). Fri 4 to Sun 6 Dec are outside the closure.
- **St Paul's Crypt Café and Sky Garden café: stay pending.**

## 1. Ballroom Café, Royal Festival Hall (Southbank Centre)

- URL: https://www.southbankcentre.co.uk/food-and-drink/ballroom-cafe/ ; fetch result 1 Dec 2026: `not read: HTTP 403`. Also refused: /visit/opening-times and /whats-on/temporary-closure.
- Reported by Abram (1 Dec 2026), not read by Claude: a place to sit and enjoy refreshments (level 2); Tue-Sun 10:00-20:00, closed Monday; menu PDF on bynder.southbankcentre.co.uk lists tea £2.95, Americano £3.75, cappuccino or latte £4.00 (PDF URL not seen, so not fetched); Royal Festival Hall temporarily closed from 7pm on 1 December 2026 until 10am on 3 December 2026.
- Per date: Fri 4 Dec, Sat 5 Dec and Sun 6 Dec are all open 10:00-20:00 (normal Tue-Sun pattern). Derived from the closure report: 1 Dec closes 19:00; 2 Dec closed; 3 Dec opens 10:00. Whether the closure notice names the Ballroom Café itself was not seen.
- Ticket: unknown. Position: host card `m_rfh_foyers_rest`, lat 51.505768, lon -0.1168 (postcode centroid, per the card).
- Unknown: exact closure wording; the café's own seating words; ticket need.

## 2. West Café, British Museum (Benugo)

- URL: https://www.benugo.com/sites/cafes/west-cafe/ ; read 1 Dec 2026 (page cached, sha256 0ec84c2e...).
- Café: "With plenty of grab and go options and a large cake table, the West Café is on the right-hand side of the Great Court as you enter the museum."
- Seating: "There’s plenty of seating options or you could enjoy your food outside, weather permitting." Facilities list includes "Outdoor seating".
- Hours: "Monday: 10:00 - 17:00 ... Sunday: 10:00 - 17:00" (all seven days). Fri 4, Sat 5, Sun 6 Dec: 10:00-17:00. No date-specific closure on the page.
- Ticket: not stated. Price: none on the page.
- Position: host card `m_bm_great_court`, lat 51.51931, lon -0.12671 (OpenStreetMap, per the card).
- Unknown: hot-drink price; ticket need; whether the museum's own page says otherwise.

## 3. Crypt Café, St Paul's Cathedral (pending)

- Benugo, https://www.benugo.com/sites/cafes/crypt-cafe/ (read 1 Dec 2026): "Opening times Monday: 09:00 - 17:00 Tuesday: 09:00 - 17:00 Wednesday: 10:00 - 17:00 Thursday: 09:00 - 17:00 Friday: 09:00 - 17:00 Saturday: 09:00 - 17:00 Sunday: 11:00 - 16:30". So Fri 4 09:00-17:00, Sat 5 09:00-17:00, Sun 6 11:00-16:30.
- Café: "Located beneath the iconic St Paul’s Cathedral, the Crypt Café occupies a truly historic space within the largest crypt in Europe." It also says guests "can enjoy hot and cold drinks"; seating not stated; no price.
- St Paul's, https://www.stpauls.co.uk/visit-us: **refused the fetcher (HTTP 403)**. Abram reports that St Paul's says the public can reach the café without a sightseeing ticket via the North West Crypt door (verified_by Abram, 1 Dec 2026), and that the cathedral and Benugo publish different weekday hours. The cathedral's figures were not given, so the discrepancy cannot be stated exactly; only Benugo's hours are on record.
- Unknown: the cathedral's hours; seating; price.

## 4. Sky Garden ground-floor café (pending)

- https://skygarden.london/gift-shop/ (read 1 Dec 2026): "Grab a warming drink and a light bite from the café with a choice of freshly prepared pastries and sandwiches. You’ll find the us on the ground floor opposite the main entrance into Sky Garden." Hours: "Café Monday to Friday: 7:30am - 6pm Saturday & Sunday: 11am - 6pm". So Fri 4 07:30-18:00, Sat 5 and Sun 6 11:00-18:00.
- https://skygarden.london/visit/how-to-visit-2-2/ (read 1 Dec 2026): "PUBLIC GARDEN - TICKETED HOURS Monday – Friday: 10am – 6pm Saturday – Sunday & Bank Holidays: 11am – 9pm".
- Seating: not stated on either page. Whether the café needs a garden ticket: not stated. No price.
