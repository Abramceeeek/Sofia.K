# Open-data source and licence register (London place pipeline)

Accessed 29 Nov 2026. Machine-readable version: `sources.yaml` (every URL and access date is there). Anything I could not read is marked **UNVERIFIED**. Not legal advice. Hour cost of this work: about 1.5 h of agent time, 0 of Abram's.

## Decision first

1. **Use all of it, but build the place database as layers, not one merged table.** Keep OSM-derived rows (OSM, and Overture's buildings, transportation, divisions) in their own tables. Keep permissive and OGL sources (Overture places, FSA, Historic England, Wikidata, postcodes) in theirs. Join them at query time. That is the pattern the OSMF "Collective Database" guideline blesses; a single deduplicated merged place table is exactly what that guideline says it does **not** cover.
2. **Open-Meteo's free tier is not allowed for ODYS** once it charges for trips or subscriptions or shows ads. Budget a paid plan (price UNVERIFIED: the pricing page lists no figure) or use a different forecast source. TravelTime's free tier is likewise non-commercial.
3. **TfL, Historic England and OGL attribution wording are not confirmed.** Those pages returned 403. Re-read them in a browser before launch.
4. A solicitor should confirm the OSM position before any public release (see Open questions).

## Register

| Source | Licence | Share-alike | Commercial | Key | Free limits |
|---|---|---|---|---|---|
| OSM / Geofabrik / Overpass | ODbL 1.0 | Yes | Yes, with SA + credit | No | Public Overpass: 10k queries, 1 GB, 10 min per day; commercial should self-host or pay |
| Overture places | CDLA-Permissive 2.0 / Apache 2.0 / CC0 per provider | No | Yes | No | none stated |
| Overture buildings, transportation, divisions | ODbL | Yes | With SA + credit | No | none stated |
| Overture addresses | per source (UK UNVERIFIED) | Varies | UNVERIFIED | No | none stated |
| Historic England NHLE | OGL v3.0 | No | Yes (Hub terms UNVERIFIED) | Not stated | not stated |
| TfL Unified API | TfL licence (OGL-v2-based, UNVERIFIED) | No | UNVERIFIED | Yes | "500 requests" plan, period UNVERIFIED |
| FSA hygiene ratings | OGL v3.0 | No | Yes | No | none stated |
| London Datastore | per dataset | Varies | UNVERIFIED | No | n/a |
| Wikidata | CC0 | No | Yes | No | WDQS 60 s timeout, 5 parallel |
| Open-Meteo | CC BY 4.0 data; free API non-commercial | No | Paid plan only | Paid only | free: 600/min, 5,000/h, 10,000/day |
| postcodes.io (ONSPD, OS Open Names) | MIT code only. GB postcode data: OGL v3.0 (ONSPD from OS Code-Point Open); NI "BT" data needs a commercial licence from LPS: do not use | No | Yes for GB, with the four acknowledgements below; never NI | No | UNVERIFIED (public API limits not on pages read) |
| TravelTime | Commercial terms | No | Production plan only | Yes | Basic 120 hits/min |

## Per-source notes

**OSM.** Extract: Geofabrik Greater London (PBF about 125 MB, also SHP/GPKG, change files; free, no key; usernames and changeset IDs stripped). Overpass public instance: under 10,000 queries and 1 GB a day; "Commercial use should use self-hosted or paid Overpass servers." Prefer the Geofabrik extract. Attribution: the OSMF guideline has no fixed string; "© OpenStreetMap contributors" is accepted; data (non-map) uses should carry the credit plus the ODbL text or a link in a readme or the metadata. Useful: names, amenity/tourism/leisure/historic tags, paths, parks, `opening_hours` where mapped (coverage UNVERIFIED).

**Produced Work vs Derivative Database, plainly.** A *Produced Work* is something made from the database that is not itself a database: a map image, a PDF, a screen. You must credit OSM and say it is ODbL, but you do not have to open your own data. The OSMF test: if the published result is intended for extracting the original data, it is a database, not a Produced Work. A *Derivative Database* is a new database based on OSM (adapted, rearranged, enriched). If you publicly use one, you must offer that database under the ODbL (clause 4.4), including when you publicly use a Produced Work made from it. A *Collective Database* is OSM left unmodified inside a collection of independent databases; no share-alike on the other parts.

**What this means for ODYS.** The app's screens and plans are Produced Works: credit only. But a ODYS place table that mixes OSM rows with Overture, FSA or your own fields into one deduplicated list is likely a Derivative Database. The OSMF guideline treats a combination as independent only if each data type within a regional cut is entirely OSM or entirely non-OSM, and any database key joining the two counts as a "reference". Its own example (a proprietary restaurant list merged with OSM and deduplicated) is "not covered". Whether serving that table through ODYS's API counts as "publicly using" it is for a solicitor (the ODbL's definition of Publicly Use was not fetched: UNVERIFIED). Hand-written moment cards are likely fine as long as they are your own text and cite OSM only as a credit; whether ODYS's own cards fall inside "Derivative Database" if built by looking at OSM data is also a solicitor question. Geocoding guideline: a geocoder on unmodified OSM does not trigger share-alike on results, but a general-purpose geodatabase built from results does.

**Overture.** Access by DuckDB/CLI on S3 (us-west-2), no key; releases dated (latest seen 2026-11-18.0); cadence UNVERIFIED. Places fields: id, geometry, names, basic_category, taxonomy, confidence, operating_status, websites, phones, brand, addresses. No opening hours. Licences differ by theme and, in places, by provider; read `sources[]` per row. Foursquare rows need the NOTICE.txt and the changed-date wording. OSM-derived themes need "© OpenStreetMap contributors, Overture Maps Foundation".

**Historic England NHLE.** ArcGIS FeatureServer, updated daily, British National Grid coordinates; OGL v3.0; credit "© Historic England 2026" and Ordnance Survey per planning.data.gov.uk. Historic England's own terms page returned 403; a search summary says other laws protecting heritage still apply. Rate limits and key: UNVERIFIED.

**TfL Unified API.** Register on api-portal.tfl.gov.uk, subscribe to the "500 requests" plan, send `app_key`. The licence page returned 403. A search summary says: OGL v2-based with TfL amendments, "Powered by TfL Open Data", Ordnance Survey credit where relevant, no TfL brand marks or implied official status, terms may change at any time. All UNVERIFIED until read directly.

**FSA ratings.** No key; header `x-api-version` required; daily CSV of about 616,000 English businesses. OGL v3.0; logos and FHRS images are excluded from the OGL and cannot be altered. You must show the current rating or the date the information was updated; showing a wrong rating may be an offence. Useful: rating, rating date, business type, lat/long (sometimes missing).

**London Datastore.** Site terms allow use for any purpose; state the GLA cannot guarantee accuracy; do not imply GLA endorsement. Licence is per dataset and none were read.

**Wikidata.** CC0; attribution requested, not required. WDQS: 60 s timeout, 5 parallel queries per IP, 429 with Retry-After, descriptive User-Agent. Images it points to are Commons files with their own licences.

**Open-Meteo.** CC BY 4.0: "Weather data by Open-Meteo.com" linked. London uses UKMO 2 km, hourly updates, 7 days. Free tier bars apps with subscriptions or advertising and "commercial products or promotions". Paid: Standard 1M, Professional 5M calls a month; price not shown on fetched pages (UNVERIFIED).

**postcodes.io.** Traced 1 Dec 2026 from pages read with the pipeline fetcher (cache hashes in `brain/data/pipeline/london/pages.yaml`, site `postcodes:io`).
- **Dataset behind latitude and longitude (a).** The lookup endpoint says "Lookup a UK postcode against the ONS Postcode Directory (ONSPD)." (postcodes.io/docs/api/lookup-postcode). The overview says "Latitude and longitude are derived from these grid references using specific transformations (OSGB_1936_to_WGS_1984_Petroleum for GB and TM75_to_WGS_1984_2 for NI)." So the point is the ONSPD grid reference for the postcode, converted to WGS84; it is the mean of the postcode's addresses ("the mean location of all addresses in that postcode"), so it is approximate, not an entrance. The page lists three upstream datasets: ONSPD, OS Open Names (places; not the postcode point), and the Scottish Postcode Directory (Scotland; not used for London). ONS says "Our postcode products (derived from Code-Point® Open) are subject to the Open Government Licence." (ons.gov.uk/methodology/geography/licences). I did not find a page that names the ONSPD edition's file in the API's own docs beyond "Currently loaded: August 2026".
- **Licence of each (b).** Code: "Postcodes.io source code is available under the MIT Licence." (postcodes.io/docs/licences). Data: "Great Britain postcode data may be used under the terms of the OS OpenData licence." (same page). OS says OpenData is under the OGL: "We use the Open Government Licence (OGL) for OS OpenData." (OS copyright acknowledgements page); ONS: ONSPD products "are subject to the Open Government Licence." The OGL v3.0 text itself (nationalarchives.gov.uk) was fetched. MIT covers the software only, not the data.
- **Attribution (c).** postcodes.io: "Contains Ordnance Survey data © Crown copyright and database right 2025. Contains Royal Mail data © Royal Mail copyright and database right 2025. Contains National Statistics data © Crown copyright and database right 2025. Contains NRS data © Crown copyright and database right 2025." (NRS applies to Scotland only.) ONS: "Contains OS data © Crown copyright and database right [year]", "Contains Royal Mail data © Royal Mail copyright and database right [year]", "Source: Office for National Statistics licensed under the Open Government Licence v.3.0". OS (Code-Point Open): "Contains OS data © Crown copyright and database right (year)", plus "Contains Royal Mail data © Royal Mail copyright and Database right [year]" and "Contains National Statistics data © Crown copyright and database right [year]". Apply all four lines (OS, Royal Mail, National Statistics, ONS source) wherever a postcode position is shown or exported. The year: postcodes.io prints 2025 while it says the loaded ONSPD is August 2026; which year to print is UNVERIFIED (ask Ideal Postcodes or use the year of the loaded release).
- **Northern Ireland (d).** "Northern Ireland postcode data (i.e. beginning "BT") may be used under the terms of the ONSPD licence. Non-commercial use is free. Commercial use requires a licence from NI Land & Property Services." ONS: "If you also use the Northern Ireland data (postcodes starting with "BT"), you need a separate licence for commercial use direct from Land and Property Services." Decision: BT postcodes must not be used; reject them in any import.
- **Not found / UNVERIFIED.** The OS OpenData Licence document itself (the pages ordnancesurvey.co.uk/business-government/licences/open-data and /legal/open-data-licence returned 404) and the public API's rate limit or SLA. The postcodes.io wording "OS OpenData licence" is read as the OGL because OS says so; the ONS page for the NSPL and ONSPD licence file ("Here are the licensing details") was not opened.

**TravelTime.** Basic key: 120 hits a minute, not for commercial use, including public-sector use. Production: fixed annual price, quote only, minimum 12 months; caching and retention rights only in the Production order.

## Cross-source conflicts

- Any OSM-derived table (OSM, Overture buildings/transport/divisions) is share-alike; mixing it with a permissive or OGL table in the same data type is the one real conflict.
- OGL, CC0 and CDLA data have no share-alike, so they combine freely with each other. Whether OGL data can sit inside an ODbL derivative: UNVERIFIED (OGL text returned 403).
- Foursquare-sourced Overture rows carry Apache 2.0 notice duties; keep the `sources` field.

## Open questions for Abram

1. **ODbL share-alike on a merged place database.** Do we keep OSM as a separate layer (design cost: some duplicate places, more joins), or accept that the merged table is ODbL and published? Needs a solicitor before the first stranger test.
2. Does serving place data through the Brain's API to the apps count as "Publicly Use" under the ODbL? Solicitor.
3. Open-Meteo or TravelTime: pay for commercial plans, or choose another source? Get real quotes (none published).
4. Please open the TfL licence, Historic England Open Data Hub terms and the OGL v3 text in a browser (all 403 here) and confirm attribution wording.
5. Which Overture address sources cover the UK, and under what licence? Not read.
6. Add a credits screen (OSM, Overture, Historic England, FSA, ONS, Open-Meteo, TfL) to both apps; wording above is the starting point.
