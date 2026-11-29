"""The London data pipeline (batch 12, m374; `research/launch/programme.md`).

Open data discovers, official pages are read, every fact is quoted and checked against the stored page, and
everything waits in a review queue:
1. `discover`: candidate places from Overture's places theme (CDLA Permissive 2.0 and Apache 2.0, no share-alike:
   `research/launch/source-register.md`), normalised, with each source's own id and licence kept.
2. `dedup`: against each other and against ODYS's own cards.
3. `fetch`: the official site's visit pages, stored as text outside the repository (copyright), with a hash.
4. Research (an AI worker): place records in the existing experiences schema (`brain/data/places/`), each claim with
   a verbatim quote from a stored page.
5. `evidence`: the quote must be in the stored page; `experiences.problems()` must pass; anything else is
   downgraded or queued. Unknown stays unknown.
6. A review queue. Nothing is promoted automatically (D91).

**Offline only.** The app and the planner never import this package (`tests/test_pipeline.py` checks), and its
records live in `brain/data/pipeline/`, which nothing in a plan reads.
"""
