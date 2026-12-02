# Time to the first feasible plan (Batch 18, m390)

Re-measured on the quiet machine at commit `9d60250` with worker A's script (the two largest captured solves: the
family's 118-candidate day and the friends' 189-candidate day), 1 s limit, median of 5, every solve feasible (5/5).

| Day | Rules | Today's encoding | `fast_search` |
|---|---|---|---|
| family, 118 candidates | as today | 0.063 s | 0.005 s |
| | with a hard limit (target + 20) | 0.046 s | 0.004 s |
| | travel_budget_v2 | 0.065 s | 0.005 s |
| | v2 + steep | 0.064 s | 0.005 s |
| | v2 + steep + limit | 0.045 s | 0.005 s |
| friends' Friday, 189 candidates | as today | 0.441 s | 0.010 s |
| | with a hard limit | 0.433 s | 0.009 s |
| | travel_budget_v2 | 0.447 s | 0.009 s |
| | v2 + steep | 0.451 s | 0.010 s |
| | v2 + steep + limit | 0.421 s | 0.010 s |
