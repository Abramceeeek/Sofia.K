# TfL data: licence and attribution record (batch 18, m388)

Read 2 December 2026. Worker B. Every claim has its URL; anything not read from the page itself is **UNVERIFIED**.

## Decision

1. **TfL's terms page could not be read here.** `tfl.gov.uk/corporate/terms-and-conditions/transport-data-service`, `.../info-for/open-data-users/our-open-data` and TfL's developer forum all answered HTTP 403 (a bot check) to both the page reader and `curl`, and `api-portal.tfl.gov.uk` answers `curl` with a JavaScript "Verification required" page. So **no licence name, attribution wording, caching rule or commercial-use clause below is confirmed from TfL's own text.** Abram must read the terms in a browser (checklist at the end). The earlier source register says the same (`research/launch/source-register.md`, item 3).
2. **No blanket licence.** TfL's own portal says the data is released "on the condition that" users follow the transport data terms; whether a dataset carries OGL, ODbL or a third party's licence is decided per feed. Nothing here is treated as one licence for everything. Journey Planner results, StopPoint/Line data and river bus data are listed separately below, each with what is known and what is not.
3. **No TfL call was made** by this worker, because anonymous use is shown as technically allowed (50 requests a minute) but whether TfL's terms bind an anonymous caller, and whether a validation sample may be kept, is unconfirmed (point 1). ODYS's existing use is with a registered key (D126); the validation script (`brain/scripts/tfl_validate.py`) runs only with Abram's own key, and keeps only minutes, never TfL's text.
4. **Existing production use (D126) is registered use, but not yet shown compliant.** It sends Abram's `app_key` (`brain/src/brain/tfl.py`), shows "Powered by TfL Open Data" in both apps' settings credits (`app/Sources/SafetyAndSettingsViews.swift:269`, `android/.../Safety.kt`), and stores about 2,000 journeys in its database for 14 days (`REFRESH_DAYS`). The wording and the storage period are unconfirmed against TfL's text (below).

## What was read (official pages)

| Claim | Page and date | Status |
|---|---|---|
| Registration is "recommended"; confirm email, sign in, subscribe to the "500 Requests per min" product under Products, key in Profile; requests carry `app_key`; `app_id` is no longer required | https://api-portal.tfl.gov.uk/ , 2 Dec 2026 (via page reader, summarised) | read |
| "Anonymous access to our API is limited to 50 requests a minute"; the 500-a-minute product by application; higher quotas on request | https://api-portal.tfl.gov.uk/products , 2 Dec 2026 | read |
| FAQ: the one general product is "500 Requests per min"; it does not say whether keyless calls are allowed; higher volumes by email; points to the terms for licence | https://api-portal.tfl.gov.uk/faq , 2 Dec 2026 | read |
| The public data "is for open data users to use in their own software and services", on condition they follow the transport data terms | https://api-portal.tfl.gov.uk/ , 2 Dec 2026 | read |
| Terms of use of the Unified API data are at https://tfl.gov.uk/corporate/terms-and-conditions/transport-data-service | https://api-portal.tfl.gov.uk/faq , 2 Dec 2026 | read (link only) |

The 50 and 500 limits agree with Abram's notes, and with a repeat on TfL's forum (https://techforum.tfl.gov.uk/t/what-is-the-rate-limit-or-quota-for-the-api/22, seen only as a search result, not opened).

## Not read (the terms themselves): secondary summaries only

Search summaries of the blocked pages (2 Dec 2026, https://tfl.gov.uk/corporate/terms-and-conditions/transport-data-service and the search results linked from it) said, all **UNVERIFIED**:
- the licence is based on the Open Government Licence **v2.0** "with specific amendments for Transport for London" (Abram's note says OGL v3.0; which version, or whether v3.0 applies to some data, is unresolved);
- attribution statement "Powered by TfL Open Data" (other TfL pages reportedly use "Data provided by Transport for London" and, for the Journey Planner, "Powered by the Transport for London Journey Planner API");
- no TfL branding or logos and no suggestion of official status or endorsement; rights end automatically on non-compliance; TfL may throttle;
- re-use is allowed commercially, and a registration is required;
- some feeds contain other parties' data with their own conditions (TfL's forum thread title, "Important information about external data sources in TfL open data", https://techforum.tfl.gov.uk/t/important-information-about-external-data-sources-in-tfl-open-data/3019, 403).

## By dataset

| Dataset ODYS uses or would use | Licence | Attribution | Registration, limits | Caching, storage, commercial use | Anonymous use |
|---|---|---|---|---|---|
| **Journey Planner results** (`/Journey/JourneyResults`; `tfl.py`) | UNVERIFIED (OGL v2-based with TfL amendments per secondary summaries). Journey Planner may combine rail operators' data: UNVERIFIED | UNVERIFIED: "Powered by TfL Open Data" is what both apps show; "Powered by the Transport for London Journey Planner API" is a possible extra | 500 a minute with key (portal); ODYS fills at 200 a minute (`WARM_PER_MIN`) | Caching and storage terms UNVERIFIED (ODYS keeps about 2,000 legs 14 days). Commercial use UNVERIFIED | 50 a minute shown on the products page; whether the terms apply identically UNVERIFIED |
| **StopPoint / Line data** (not used by ODYS today; line names reach the plan only inside Journey Planner summaries) | UNVERIFIED. The most likely feeds carrying other parties' data (OSM-derived stop data under ODbL, third-party rail) are the ones TfL's forum thread warns about: UNVERIFIED | UNVERIFIED | as above | UNVERIFIED. ODbL would add share-alike on a derived database, if any such feed is ever stored | as above |
| **River bus data** (Journey Planner mode `river-bus`; TfL river pages) | UNVERIFIED. The operator's own pages (Uber Boat by Thames Clippers) are the operator's, with no licence found on the pages read | UNVERIFIED for TfL; for Uber Boat, credit by name and link | as above | Uber Boat's timetable PDF is the operator's publication: ODYS card text is written in its own words with the PDF's facts; no reuse licence read, so do not copy the table | as above |
| **Live arrivals / status / bus data** (not used) | Separate terms exist for live bus and river bus arrivals (https://tfl.gov.uk/corporate/terms-and-conditions/live-bus-departure-information, a search result, 403 not read). UNVERIFIED | UNVERIFIED | UNVERIFIED | Do not add without reading | UNVERIFIED |

## What Abram must read and confirm in a browser (about 20 min)

1. On https://tfl.gov.uk/corporate/terms-and-conditions/transport-data-service: the licence name and version, the exact attribution text, and whether the Journey Planner has its own wording.
2. Whether results may be **stored** (ODYS stores minutes and the "Jubilee line to London Bridge" text for 14 days) and **shown to users**; any limit on cache time.
3. Whether **commercial** use needs more than registration, and whether the key should be re-registered to the company at incorporation (the key now is Abram's own application).
4. Whether **anonymous** (keyless) calls are bound by the same terms. Until then no one should call without a key.
5. Which feeds carry ODbL or third-party data (the forum thread above) and whether any ODYS uses.
6. Whether a validation **sample** (the minutes of about 40 legs, not TfL's text) may be kept in the repository; until confirmed, `tfl_validate.py` keeps only the comparison.

Related existing record: `research/launch/source-register.md` (TfL row), `research/launch/infrastructure-audit.md`.
