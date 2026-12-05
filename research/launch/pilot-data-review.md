# Pilot data review: London pipeline run 1 (Overture 2026-11-18.0)

Reviewed 29 Nov 2026 by Worker A. Sources: `candidates.yaml`, `entities.yaml`, `gaps.yaml`, `source-register.md`, `gate-diagnosis/summary.md`.

## Decision

Treat the 48 as a lead list, not 48 cards. Only **16 fit**, **11 are doubtful** and **21 are not visitor places**. Roughly two thirds of the "art_gallery" hits are commercial dealers, because the gap asked for `art_gallery` and Overture uses it for dealers. Next run, drop `art_gallery` from the gap categories or filter on a name/website test. Licensing is light: CDLA-Permissive-2.0 has no attribution duty. Research about 26 new places, and fill the last 4 of 30 with low-value fillers. Three website fields are link-tree pages, and one matched duplicate (Greenwich Vintage Market) is probably wrong.

## 1. Category quality

Prices and hours come from official pages fetched on 29 Nov 2026. Many official sites returned 403 (Royal Academy, Hayward, Kensington Palace, National Poetry Library); for those, prices stay **UNVERIFIED**.

**Fits (16).**
- Natural History Museum (existing card): free galleries, free entry ticket (nhm.ac.uk/visit/).
- Apsley House: English Heritage; open Wed-Sun 11-5 (english-heritage.org.uk/visit/places/apsley-house/); price UNVERIFIED.
- Wellington Arch: English Heritage; Wed-Sun 10-4 (.../wellington-arch/); price UNVERIFIED.
- Floating Pocket Park: small public green space at Merchant Square; UNVERIFIED beyond name and category.
- The Fan Museum: £5 adult, £3 child, family £10, Tue-Sat 11-5 (thefanmuseum.org.uk).
- Ranger's House: English Heritage; "open on select dates in 2027" (.../rangers-house-the-wernher-collection/), so **not plannable now**.
- Painted Hall (existing card): the venue's own site is ornc.org; ticketed (price not on the page), children 16 and under free.
- Greenwich Market (existing card).
- The Westcombe Woodlands: community woodland; UNVERIFIED.
- St James's Park (existing card).
- The Photographers' Gallery, Mall Galleries, National Portrait Gallery (existing card), Westminster Reference Library, Jubilee Gardens, National Poetry Library: public or charitable venues, probably free or cheap; entry prices UNVERIFIED (the Mall Galleries site only links to an admissions page). The National Gallery homepage says admission is free, but that is a different venue and no NPG page was read.

**Doubtful (11).**
- Kensington Palace: ticketed, price UNVERIFIED; the free Kensington Gardens are better value.
- Darwin Centre: part of the NHM, no postcode, same website, so probably a duplicate.
- Frameless Immersive Art Experience: tickets "from £21.50" (frameless.com), well above a low budget.
- Dorothy Circus Gallery: commercial.
- The Greenwich Vintage Market: a different business from the market card, and not yet verified.
- The Flood Gallery: small gallery inside Greenwich Market.
- Royal Museums Greenwich: a parent organisation, not a place. The National Maritime Museum and Queen's House are free, but Cutty Sark is £22 and the Royal Observatory is closed for restoration (rmg.co.uk). Split it into those venues.
- Meridian Adventure Play Centre: a playground run by an operator (better.org.uk); age and access rules UNVERIFIED.
- Pace Gallery: free but a commercial dealer.
- Royal Academy: exhibitions are ticketed, price UNVERIFIED (403).
- Hayward Gallery: ticketed, price UNVERIFIED (403).

**Not visitor places (21).**
- Dealers and commercial galleries: HackelBury Fine Art, Gladwell & Patterson, Hamiltons Gallery, Thackeray Gallery, The Osborne Studio Gallery, Thompsons Gallery, Gallery 19, 54 The Gallery, artfix Greenwich, MMX Gallery, Ben Oakley Gallery, Eden Gallery, Gallery Different, Willow Gallery, Gallery 8, Shapero Modern, Frith Street Gallery, Huxley Parlour. Most are free to enter, but they are shops, so they are weak "moments".
- Cheval Residences - Thorney Court: serviced apartments.
- The London Library: a membership library, £265 to £655 a year (londonlibrary.co.uk). The page does not say whether non-members can visit.
- Science Museum Library: appears to be a research library, not the museum. UNVERIFIED.

## 2. Duplicates

- **Science Museum Library vs `m_science_museum` (ambiguous): not a duplicate.** It is a different facility 17 m away, and it is a weak visitor place.
- **artfix Greenwich vs `a_greenwich_market` (ambiguous): not a duplicate.** It is a gallery 41 m from the market (name overlap 0.50).
- **NHM, Greenwich Market, St James's Park, National Portrait Gallery, Painted Hall: correct matches** (1.00 name overlap, 6 to 48 m).
- NHM matches `m_nhm_whale_hall`. That card is a moment inside the museum, so the venue is "covered" only in part.
- **The Greenwich Vintage Market vs `a_greenwich_market`: probably wrong.** At 130 m with a "Vintage" name, it is likely a separate market. Re-mark as ambiguous.
- **Missed:** Darwin Centre belongs to the NHM (same site and website).
- The `duplicate_rate` of 0.125 counts only the 6 existing cards.

## 3. Websites

Most are the venue's own site. Flag these:
- **Aggregators:** Apsley House, The Photographers' Gallery and Jubilee Gardens all point at linktr.ee. Replace each with the operator's page (English Heritage, thephotographersgallery.org.uk and so on).
- **Parent or generic pages:**
  - Darwin Centre (nhm.ac.uk).
  - Science Museum Library (sciencemuseum.org.uk).
  - Meridian Adventure Play Centre (better.org.uk).
  - Royal Museums Greenwich (rmg.co.uk).
  - Cheval Residences (a company homepage).
- **Wrong sub-page:** Westminster Reference Library points to the Westminster music library page. Hamiltons points to /contact/.
- **Tracking parameters:** Shapero Modern has `utm_*` in the URL. Strip them.
- Floating Pocket Park points to merchantsquare.co.uk, the estate's site, not a park page.
- Operator pages are fine: hrp.org.uk, english-heritage.org.uk, southbankcentre.co.uk (Hayward), ornc.org (Painted Hall).
- The Westcombe Woodlands site has no `https://` scheme.

## 4. Licensing for these records

Every row lists the datasets `meta` and `Overture`, and Mall Galleries also lists `BrightQuery`. All three are recorded as CDLA-Permissive-2.0 (`candidates.yaml`).
- The Overture attribution page (docs.overturemaps.org/attribution/, 29 Nov 2026) says Meta and BrightQuery data are "Available under CDLA Permissive 2.0". It has no ODbL-style credit line for Places. It suggests citing "Overture Maps Foundation, overturemaps.org" with the access date.
- The CDLA text (cdla.dev/permissive-2-0/, 29 Nov 2026) says:
  - **Section 2.1:** if you share the Data, you must make the licence text available with it.
  - **Attribution:** no credit duty.
  - **Section 4.1:** the data comes with no warranty.
  - **Section 3.1:** no restriction on Results.

**(a) Discovery only.** There is no obligation. Keep the `provenance` block anyway.

**(b) Showing a name or location in the app.**
- No credit is required under the licence.
- Whether showing a few facts counts as "sharing the Data" is unclear (UNVERIFIED, for a solicitor). The safe course is a credits-screen entry linking the CDLA text and naming Overture Maps Foundation, plus the Meta and BrightQuery data sources.
- Do not publish the raw `candidates.yaml` without the CDLA text.
- Whether the `Overture` dataset entry has a different licence is UNVERIFIED. The schema page (docs.overturemaps.org/schema/reference/places/place/) gives no licence terms.
- The `confidence` and `operating_status` fields are unverified machine output. Do not show them as facts.

## 5. Ranked shortlist (research first)

Rank order is by gap fit, then low cost.

1. Fan Museum: £5, Greenwich, a gentle day.
2. Westcombe Woodlands: free, quiet.
3. National Poetry Library: quiet, central, probably free.
4. Jubilee Gardens: a free river-side green by the South Bank.
5. Westminster Reference Library: a quiet place near the centre, probably free.
6. Floating Pocket Park: a free green near Hyde Park.
7. Wellington Arch: a viewpoint by Hyde Park.
8. Apsley House: by Hyde Park, a historic house.
9. The Photographers' Gallery: low cost.
10. Mall Galleries.
11. Royal Museums Greenwich, split into the National Maritime Museum and Queen's House (both free).
12. Ranger's House: only once it reopens in 2027.
13. Royal Academy: check for free areas.
14. Hayward Gallery.
15. Kensington Palace: pair it with Kensington Gardens.
16. Meridian Adventure Play Centre: a family stop.
17. Pace Gallery.
18. The Flood Gallery.
19. The Greenwich Vintage Market: confirm it is separate from the market card.
20. Dorothy Circus Gallery.
21. Frameless: a costed rainy-day option only.
22. Painted Hall: enrich the existing card.
23. National Portrait Gallery: enrich the existing card.
24. St James's Park: enrich the existing card.
25. Natural History Museum: add the Hyde Park-side approach.
26. Greenwich Market: enrich the existing card.
27-30. Low-value fillers, free dealers: Hamiltons Gallery (photography), Frith Street Gallery, Huxley Parlour, Thackeray Gallery. Use them only for rainy-day variety.

Only about 26 deserve research. Anything past that is padding.
