# Tracked workstreams (28 Nov 2026; Abram, m369)

Abram: "We need to know whether each improvement is actually solving the problem it claims to solve." So each workstream has its own measure, and none is mixed into another's.

| # | Workstream | The problem | Its own measure | State |
|---|---|---|---|---|
| 1 | **Planner quality: Day Feel and the pace's travel budget** | The London gate fails G2b (the day matches Relaxed, Balanced or Full) and G11 (travel within 20 min of the pace's budget): 5 each from batch 6 to batch 9. Since the m369 fix: G2b 6–7, G11 6–7, and G12 1 in one run of three. All the new failures are the friends traveller's: with museums allowed back, one second of solver time no longer finds their full day (`validation/planner-fixes/report.md`) | The gate's G2b, G11 and G12, three runs, never weakened | Open. **Abram's decision needed** on the solver time (report §5). **Kept apart from the preference benchmark** |
| 2 | **Preference measurement** | No evidence yet that personalisation beats what most people like | `scripts/preference_bench.py` on the sealed travellers, both truth sources, against the population and the old engines (`validation/benchmark/`) | Built and run in batch 10. **The independent review says it isn't fit for tuning yet** (`validation/benchmark/results.md`): its truth copies ODYS's tags, and its gain is all inside them. Minimum next: a content-independent truth and clustered statistics (about 8–12 h). No tuning |
| 3 | **The uncertainty signal** | Three confidence levels that don't separate good judgements from bad | `decisions/uncertainty-signal.md` §6, on the benchmark | Designed; builds after workstream 2 is accepted |
| 4 | **Place records** | 67 of 74 places known only by hand-set tags | `decisions/place-records-plan.md`: the standard's checks, blind second scoring, the benchmark before and after | Planned; starts after workstream 2 |
| 5 | **Stored, trip-scoped requests** | A must-go or "not this place" lives in one query | Tests; the engine bench's must-go trials | After 2–4 |
