# Food data strategy for London (29 Nov 2026)

**Decision first.** Build a food layer of **separate dimensions, each with its own source, date and status**. Only hygiene rating, cuisine and location can come from open data today. Halal, kosher, vegan, allergen, menu and price facts are **unknown by default**, and ODYS shows one only when a named source says it. Every claim below was read on **29 Nov 2026** unless marked UNVERIFIED. Nothing here is legal advice.

## 1. Hygiene rating (FSA FHRS): reusable, with conditions

- **Access (food.gov.uk/uk-food-hygiene-rating-data-api, 29 Nov):**
  - Free API, no registration. Version 2 needs the header `x-api-version: 2` (api.ratings.food.gov.uk/help).
  - Bulk: full CSV (616,229 businesses listed) and per-authority XML or JSON, London included. Bulk files are updated daily and the API is live. Some authorities show older update dates.
  - Fields named on the page: business type, rating or "Awaiting Publication", scores, longitude and latitude, local authority code, NewRatingPending. Name, address and inspection date are not listed on the pages read (UNVERIFIED: check the API index).
- **Licence (gov.uk FSA "about our services", 29 Nov):** FSA content is under the **Open Government Licence v3.0**. Ratings data use is subject to the OGL. Users **must show a current rating or state the date of the information**, and a wrong rating may be an offence. The rating images and FSA logo are trademarks and must not be altered.
- **Caveats on the data page:** FHRSIDs can change when authorities merge, addresses and coordinates can be missing, and ratings reflect the inspection date.
- **What it does not say:** food quality, cuisine, diet, allergen handling or price. Scotland uses a different scheme (FHIS).
- **Rule:** show "Hygiene rating 5, inspected on [date]" with the date. Match to a place by address and distance, and never show a rating on a name match alone.

## 2. OpenStreetMap: a labelled claim

- **Tags:** `cuisine`, `opening_hours`, `diet:<type>=yes/only/no`. The OSM wiki (Key:diet) says `yes` means a proper choice exists, `only` means only that diet, and `no` means not at all or not reliably. It gives **no verification guidance for halal or kosher**.
- **Licence (openstreetmap.org/copyright):** ODbL. Credit OpenStreetMap contributors, state the licence, and share-alike for derived databases.
- **Repo pilot (`decisions/plan-london-then-cities.md` §2b, 24 Nov; 20 of 36 tiles answered, so shares, not London totals):**
  - Of 10,168 food and drink places: cuisine 56.6%, website 27.4%, opening_hours 22.0%.
  - `diet:vegetarian` 5.4%, `diet:vegan` 2.8%, `diet:halal` **1.3%**.
  - Overture had only 115 halal restaurants for all London.
- **Reading:** coverage is far too thin to filter on, and the tags are unchecked. Display only as "OpenStreetMap contributors list this as halal. Check with the venue." Never "certified".

## 3. Overture places: candidates only

- **Licence (docs.overturemaps.org/guides/places):** CDLA Permissive 2.0 and Apache 2.0 by source, with CC0 for AllThePlaces. No OSM data inside. Joining it to OSM may carry ODbL obligations. Exact attribution wording is UNVERIFIED (read the attribution page before release).
- **Categories:** the `food_and_drink` top level with a hierarchy (for example cantonese_restaurant, chinese_restaurant, asian_restaurant, restaurant). A basic_category field is also given. The old `categories` property was removed in the Sept 2026 release.
- **Quality (`validation/place-knowledge/overture-sample.md`, 28 Nov):** across 45 visitor-category records, 15 were right, 7 approximately right and 12 wrong. 4 of 10 could not be found, and the 5 restaurants sampled included 2 not found and 1 closed. It has no hours or prices. Coordinates are good (median 34 m).
- **Use:** to find and place candidates. Existence needs a second source, such as an FSA match or the venue's site.

## 4. Halal and kosher: no reusable list found

- **HMC (halalhmc.org/outlets):** a public searchable list of certified butchers, caterers, takeaways and dessert shops. The page has **no terms of use and no reuse licence**, and the footer says "© 2026 HMC (UK). All Rights Reserved." So **reuse is not permitted by default. Do not scrape or copy it.** Ask HMC for written permission, as `decisions/dpia-food-needs.md` already says. Until then, hand-check a venue against the public page, record the date, and link to it.
- **KLBD (kosher.org.uk):** the site has listings of restaurants and takeaways and of caterers. Whether they cover London is not confirmed on the page read. There is no reuse statement, and the footer says "© 2026 United Synagogue, All Rights Reserved." Same rule as HMC.
- **London Beth Din, HFA:** not confirmed. hmcuk.org was not reachable from this session. HFA's directory is UNVERIFIED (the earlier repo note found none). The repo notes that certifiers' standards differ (HMC does not certify stunned meat), so name the certifier and never write just "halal".

## 5. Vegan and vegetarian

- The Vegan Society's site links to a trademarked-products search. It is a product register, not a venue register. I could not confirm its scope or reuse terms (UNVERIFIED).
- No authoritative, reusable register of vegan or vegetarian London venues was found. The venue's own site (a quoted claim) and the OSM tag (a labelled claim) are the only options.

## 6. Allergens: never a fact in ODYS

- **Law (gov.uk "Allergen guidance for food businesses", 29 Nov):** for loose food a business must give allergen information on any of the **14 allergens**, in writing or verbally with a visible notice. Foods **prepacked for direct sale** need a full ingredients label with allergens emphasised. The 1 Oct 2021 date for Natasha's Law is not on the page read (UNVERIFIED here). The page also warns the rules may change under the UK-EU SPS Agreement of 20 Nov 2026.
- **Why ODYS can't assert suitability:** the duty and the knowledge sit with the venue. Recipes, suppliers and cross-contamination change, and ODYS can't verify any of them. A wrong "safe" claim is severe harm (DPIA risk 6).
- **What ODYS says on every food stop, to everyone:** "Allergies? Ask the venue before ordering. Venues must give allergen information on the 14 main allergens." Add a link to the venue's own allergen page only if it was read and dated. This matches the existing design: allergies are never asked or stored.

## 7. Menus and prices

- **Obtainable and safe:** the venue's own website or PDF menu, read and dated, with a link. Quote a price only as "£X on the venue's menu, read [date]". Otherwise show "price not checked" (the six London food cards today carry ODYS estimates only).
- **Not safe:** review and delivery platforms. Deliveroo's terms (deliveroo.co.uk/legal, first 100,000 characters read) restrict copying, republishing or downloading site content beyond personal non-commercial use. Just Eat's terms returned 403 (UNVERIFIED). No scraping of either. Google Places data waits for its terms to be read (existing repo note).

## 8. Data model: one record per dimension

Each food place has a base record (id, name, address, coordinates) and these separate dimension records. Each has `value`, `source` (named, with URL), `checked_on`, and `status` of `verified`, `inferred` or `unknown`. A dimension never fills another one.

| Dimension | Source allowed | Status rule | The app may say |
|---|---|---|---|
| Hygiene rating | FSA FHRS (OGL) | verified, if matched by address | "Rated 5 on [inspection date], per the FSA" |
| Cuisine | OSM or Overture label, or the venue's site | inferred, or verified from the venue | "Listed as Turkish by OpenStreetMap" |
| Halal / kosher | Certifier listing with date and name; the venue's words; OSM tag | verified only for a certifier's listing; otherwise inferred; default unknown | "Listed by HMC, checked [date]" or "OSM contributors say halal. Ask the venue" |
| Vegetarian / vegan / gluten-free | Venue's site (a claim); OSM tag | inferred at best | "The venue says it has vegan dishes" |
| Allergens | None | always unknown | The fixed "ask the venue" line only |
| Menu | Venue's site | verified once read, then expires | "Menu on the venue's site" with a link |
| Price | Venue's menu | verified with a date, else estimate | "£X, read [date]" or "price not checked" |
| Quality | None open. Overture confidence is not quality. | unknown | Nothing, or ODYS's own rating once earned |

- **Inference ban:** never infer halal, vegan, allergen or kosher status from a name, cuisine or area (`decisions/evidence-rules.md` line 44, and the test that already exists).
- **Expiry:** flag a verified record as stale after 90 days, as the DPIA draft proposes (a GUESS).
- **Privacy:** a traveller's halal, kosher, vegetarian or vegan need can reveal religion, belief or health, so it is special category data (UK GDPR Article 9). It stays on the phone, behind separate explicit consent and a signed DPIA, as `decisions/dpia-food-needs.md` and CLAUDE.md require. That is not built until a UK data-protection solicitor reviews it. Until then the app shows every venue's evidence to everyone and filters nothing by need.

## 9. Minimum viable food layer for a London beta (GUESS hours, Claude's)

| Piece | Hours |
|---|---|
| FSA bulk-load of London plus address matching, rating and date display, OGL credit | 5-7 |
| OSM cuisine and diet labels, "credited and unchecked", ODbL notice | 3-4 |
| Per-dimension record and display rules, plus tests that nothing is inferred | 4-5 |
| The fixed allergen line on every food stop (both apps) | 2 |
| Venue-site check for about 30 venues (menu link and price date), 10-15 min each | 5-8 |
| **Total** | **about 19-26 h** |

- **Abram:** about 1 h to approve the display wording, and one email to HMC asking about reuse.
- **Not in the beta:** halal or kosher filtering (waits on the DPIA, the solicitor and certifier permission), scraped menus, any allergen suitability, and any quality score.
