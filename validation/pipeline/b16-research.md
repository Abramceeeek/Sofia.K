# Batch 16, worker B: research findings (1 Dec 2026)

All quotes were read with the pipeline fetcher on 2026-12-01 and are checkable in `brain/.cache/pipeline/pages/` (pages listed in `brain/data/pipeline/london/pages.yaml`, site keys added today: `postcodes:io`, `ons:geography-licences`, `os:open-data`, `ogl:nationalarchives`, `wcc:parks-landing`, `cafe:*`, `rp:b16-green-park-kensington`, `rmg:nmm-free-entry`). `validate` passes (214 of 214 claim quotes found).

## Decision first

1. **Westminster gardens: no explicit admission statement found for any of the 12. All twelve prices stay unknown (not free).** No price claim was added. Enquiry drafted below.
2. **postcodes.io: traced. GB points are ONSPD grid references converted to WGS84, under the Open Government Licence with four acknowledgement lines; NI (BT) must not be used.** Register, sources.yaml and 7 location notes updated. Two things stay UNVERIFIED (OS OpenData licence document; attribution year).
3. **Cafés: 8 evidenced entries in `coffee-research.yaml`.** Only one (Parkside Café, Greenwich) says in its own words that no museum ticket is needed. No café page gives a drink price (menus are PDFs or images). Seating is stated for one (Science Museum Energy Café). St Paul's, Southbank Centre and the British Museum refused the fetcher (HTTP 403) and Sky Garden failed (proxy error), so none is included.
4. **Green Park / Kensington Gardens: gates 5am-midnight vs 6am-4:30pm (dusk).** No closure notice for 4-6 Dec on the pages read. One draft-card flag: "flower walks" is a spring-summer description, so do not promise flowers in December.
5. **National Maritime Museum: free entry is stated without any visitor restriction, but no page says "all visitors".**

## 1. Westminster gardens' admission

Searched: the council's parks landing page, the per-garden pages already read (Soho Square, Leicester Square, Berkeley Square, Cavendish Square, St Anne's Churchyard), the group pages (square gardens, pocket parks, green spaces of historic interest, parks, additional information), the Victoria Embankment Gardens page, plus the council's 2015 open-space audit, Green Flag standards and historic parks PDFs (PDFs cannot be read by the fetcher, so only searched by eye for context; no entry statement in them). Search for the byelaws and for managing bodies of Golden Square (council leases it from trustees per third-party sources, not an official statement) found nothing explicit.

| Garden | Explicit entry statement on an official page | Result |
|---|---|---|
| Soho Square Gardens | none | price unknown |
| Leicester Square Gardens | none | price unknown |
| Golden Square Gardens | none | price unknown |
| St Anne's Churchyard | none | price unknown |
| Covent Garden / Inigo Jones | none | price unknown |
| Drury Lane Gardens | none | price unknown |
| Christchurch Gardens | none | price unknown |
| Hanover Square | none | price unknown |
| Berkeley Square Gardens | none | price unknown |
| Cavendish Square Gardens | none | price unknown |
| Millbank Gardens | none | price unknown |
| Grosvenor Gardens | none | price unknown |

Nearest things found, and why they do not count:
- The 2015 Groundwork audit (a council PDF) defines "Free: Complete, free public access including parks which only open during the day..." as a category of its own, but its per-site tables do not list these gardens as "Free" in text I could match, it is from 2014 data, and it is a PDF outside the fetcher. Context only.
- The one "free" in the council's parks pages is "multi-use (and free to use) ball court", which is about a ball court, not entry.
- Only a statement for a named garden counts, and the page text names opening times, dogs and disabled access but no charge.

The landing page gives the contact: "Get in touch with our Parks team and we'll get back to you as soon as possible. Contact us by email parks@westminster.gov.uk or call 020 7641 6000" (https://www.westminster.gov.uk/leisure-libraries-and-community/parks-and-open-spaces, 2026-12-01).

**Draft enquiry (not sent):**

> To: parks@westminster.gov.uk
> Subject: Written confirmation: is entry to these Westminster gardens free?
>
> Hello Parks team,
>
> I am building a trip-planning app for visitors to London and want to describe your gardens accurately. Your website gives opening hours, access and dog rules for each garden, but I could not find a statement about whether there is any charge to enter. Could you please confirm in writing, for each of the gardens below, whether entry is free for the public during opening hours, and point me to where this is stated (a web page, byelaw or other document I can cite)?
>
> Soho Square Gardens; Leicester Square Gardens; Golden Square Gardens; St Anne's Churchyard (Soho); Covent Garden / Inigo Jones Garden; Drury Lane Gardens; Christchurch Gardens (Victoria); Hanover Square; Berkeley Square Gardens; Cavendish Square Gardens; Millbank Gardens; Grosvenor Gardens (Lower and Upper).
>
> If any of these is managed by someone other than the council, or has times when it is closed to the public (for example, private events), please say so and name the manager. I will only quote what you confirm.
>
> Thank you,
> [name]

## 2. postcodes.io licence

Full wording and URLs are in `research/launch/source-register.md` (postcodes.io note) and `research/launch/sources.yaml` (`postcodes_io`).

- **(a) Dataset.** "Lookup a UK postcode against the ONS Postcode Directory (ONSPD)." (https://postcodes.io/docs/api/lookup-postcode/). "Latitude and longitude are derived from these grid references using specific transformations (OSGB_1936_to_WGS_1984_Petroleum for GB and TM75_to_WGS_1984_2 for NI)." (https://postcodes.io/docs/overview/). ONS: "Our postcode products (derived from Code-Point® Open) are subject to the Open Government Licence." (https://www.ons.gov.uk/methodology/geography/licences). The point is the postcode's mean address location, so approximate.
- **(b) Licence.** Code: "Postcodes.io source code is available under the MIT Licence." Data: "Great Britain postcode data may be used under the terms of the OS OpenData licence." (https://postcodes.io/docs/licences/). OS: "We use the Open Government Licence (OGL) for OS OpenData." (OS copyright acknowledgements page). OGL v3.0 page fetched.
- **(c) Attribution.** postcodes.io, OS, Royal Mail and National Statistics lines as quoted in the register; ONS adds "Source: Office for National Statistics licensed under the Open Government Licence v.3.0". OS says Code-Point Open users must also show the Royal Mail and National Statistics lines. Use all four wherever a postcode position is shown.
- **(d) NI.** "Northern Ireland postcode data (i.e. beginning "BT") may be used under the terms of the ONSPD licence. Non-commercial use is free. Commercial use requires a licence from NI Land & Property Services." Reject BT postcodes.
- **UNVERIFIED:** the OS OpenData licence document itself (OS licence URLs returned 404); the year to print (postcodes.io prints 2025; ONSPD loaded is "August 2026"); the public API's rate limit and SLA.
- Seven Westminster records (Soho Square, Leicester Square, St Anne's, Drury Lane, Christchurch, Hanover Square, Berkeley Square) now carry the traced dataset and attribution in their location note, with "approximate" kept. `run4.yaml` (not mine) still has the old "licence UNVERIFIED" text in its change log.

## 3. Cafés

See `brain/data/pipeline/london/coffee-research.yaml` (8 entries; every quote machine-checked against the cached page).

| id | host card | hours (Fri 4 to Sun 6 Dec) | seating | ticket needed |
|---|---|---|---|---|
| cafe_crypt_st_martin | m_st_martin_crypt_lunch | Fri/Sat 10:00-19:30, Sun 11:00-17:00 (week commencing 30 Nov) | not stated | unknown |
| cafe_tate_modern_corner | m_tate_modern | Fri/Sat 10:00-23:00, Sun 10:00-18:00 | not stated | unknown (museum says free admission) |
| cafe_national_gallery_bar_giorgio | m_national_gallery | Fri 10:00-19:00, Sat/Sun 10:00-17:45 | not stated | unknown (gallery general admission free) |
| cafe_british_library_origin_entrance_hall | m_british_library_treasures | Fri 09:30-17:00, Sat 09:30-16:30, Sun 11:00-17:00 | not stated | unknown |
| cafe_va_main_cafe | m_va_south_kensington | Fri 10:00-21:00, Sat/Sun 10:00-17:00 | not stated | unknown (museum free) |
| cafe_nhm_central_cafe | m_nhm_whale_hall | opens 10:00, closing not stated | not stated | unknown |
| cafe_science_museum_energy_cafe | m_science_museum | 10:00-17:30 daily | stated (mezzanine seating) | unknown |
| cafe_rmg_parkside_cafe | m_national_maritime_museum | 09:30-17:00 daily | not stated | no ("you don't need a Museum ticket to enter") |

Gaps: no coffee price anywhere (menus are PDFs or images the fetcher cannot read); no café in the City (St Paul's 403, Sky Garden proxy error, Leadenhall Market has no single official café page), Southbank Centre 403, British Museum 403. A phone check or a manual read of those pages is the next step; I did not fall back to third-party sites. The St Martin's page's visitor reviews say entry is free and "plenty of tables and chairs", but those are reviews, not used.

## 4. Green Park and Kensington Gardens (report only)

**(a) Access.**
- Green Park: "Some pedestrian gates 5am - midnight" and "Some pedestrian and vehicle gates open from 5am and close at midnight each day throughout the year." (https://www.royalparks.org.uk/visit/parks/green-park/faqs, 2026-12-01). It says "some" gates, so which gates is not stated; it does not say 24 hours or dusk.
- Kensington Gardens: key information says "Pedestrian gates 6am - 4:30pm"; the FAQ says "The park opens from 6am and closes at dusk each day, which varies throughout the year." (https://www.royalparks.org.uk/visit/parks/kensington-gardens/faqs). The two agree for early December (dusk is about 15:55 in London, my own knowledge, UNVERIFIED), and the official figure to plan on is 6am to 4:30pm. A 2026 opening-times PDF is linked from the FAQ and was not read.

**(b) Closures 4-6 Dec 2026.** None found on the pages read. Both FAQs say temporary closure notices are on each park's own page, and nothing there names 4-6 Dec. The Royal Parks "Park closures" page is stale ("Update: 23 June All parks remain open as normal with their usual operating hours.") and the severe-weather page is "Updated: 22 October 2026" (Storm Austen; Kensington Gardens items on 25 October). Neither covers early December. Re-check on 3 Dec.

**(c) Features.**
- Green Park (draft: "A walk through the park's trees and grassland", green_nature 2): supported. "The Green Park is one of London's eight Royal Parks, a peaceful triangle of mature trees and grasslands offering a quiet retreat from city life." and "With its shaded avenues of mature trees and stretches of picturesque grassland". Walking: "The wide, tree-lined paths and avenues of The Green Park are a favourite space for many Londoners who work close by to take a lunchtime stroll". Quiet/calm: "Today, London's The Green Park is one of the most peaceful of all the Royal Parks". History_culture, light: memorials (Bomber Command, Canada Memorial, Memorial Gates) "commemorated in this peaceful green setting". Flag: "you'll notice that there are no flower beds in The Green Park", and the flowering meadows and daffodils are spring, so nothing about flowers in December. Not supported: water, views, awe. Deckchairs ("feel free to hire a deckchair") appear in a summer context, so no seating claim for December. Source: https://www.royalparks.org.uk/visit/parks/green-park and /things-to-do.
- Kensington Gardens (draft: "A walk along the flower walks and tree avenues", green_nature 2): supported in wording ("You are invited to explore the historic tree avenues, majestic vistas and blossoming flower walks"), and quiet/calm ("The meandering flower walks on each side of the park offer a tranquil place to sit and admire fine horticulture."). Flag: "blossoming flower walks" is seasonal marketing; the pages do not say what is in flower in December, so do not promise flowers. Water: "the iconic Italian Gardens beckon with their symmetrical beauty and cascading fountains" and "down by the Long Water, keeping company with the swans and ducks" (water present; views not stated). History_culture: "From The Albert Memorial; the high water mark of Victorian Gothic, to the elegant Italian Gardens, or the charming Peter Pan statue, you can spend a delightful hour or two discovering the history and heritage of the park." Walking: "If you're up for a longer walk than a lunchtime stroll, the Diana Princess of Wales Memorial Walk covers seven miles". Awe: only "majestic vistas" (marketing), not enough to score awe. Source: https://www.royalparks.org.uk/visit/parks/kensington-gardens and /things-to-do.

## 5. National Maritime Museum free entry

"The National Maritime Museum is free, and you do not need to book." (https://www.rmg.co.uk/national-maritime-museum, 2026-12-01) and "Free entry National Maritime Museum Includes entry to all galleries, plus daily events and activities. Paid exhibitions not included" (https://www.rmg.co.uk/plan-your-visit/tickets-prices, 2026-12-01). Neither says "all visitors" or lists any group that is excluded; no residency or age condition appears on the pages read. Paid exhibitions (for example the ZWO Astronomy Photographer of the Year exhibition) are not free. The existing `nmm_price` claim is therefore right as written ("Free entry; paid exhibitions are not included").

## Files changed
`brain/data/pipeline/london/places/` (7 location notes), `brain/data/pipeline/london/pages.yaml` (15 site keys appended), `brain/data/pipeline/london/coffee-research.yaml` (new), `research/launch/source-register.md`, `research/launch/sources.yaml`, this file. `review_queue.yaml` was rewritten by `validate`.
