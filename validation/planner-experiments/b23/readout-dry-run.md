# The read-out for real ratings, run dry on the synthetic panel (m404, step 3b)

**SYNTHETIC PEOPLE, diagnostic only (m396).** Written by `brain/scripts/learning_milestones.py --panel-run <stored run>` for four of the stored runs. It shows the read-out working end to end; the numbers say nothing about real travellers. These runs were stored before a run kept its population version, so each says so.

```
DRY RUN on the synthetic panel, arm `base`: invented travellers, their hidden ratings standing in for ratings. Not evidence about real travellers (m396). The panel's travellers come five to a scenario, so an interval from resampling travellers is too narrow here; with real people, people are the unit.
Learning by milestone (SYNTHETIC: not real-user validation): each rated stop against the prediction its plan was made with, and against the population's weights alone (the baseline). Brier score: lower is better; gain = baseline minus personal, above 0 when the person's answers helped.
Rows with fewer than 30 rated stops are exploratory: read each one, not the averages.
  after onboarding: 1504 rated stops from 160 people; observed Good 64%, mean predicted 71%; Brier 0.2272; baseline 0.2366, gain +0.0094; AUC 0.627.
  after the first rating: no rated stops yet.
  after 2 days out: no rated stops yet.
  after 5 days out: no rated stops yet.
  after 20 ratings: no rated stops yet.
340 plan(s) record no population version (made before m404, or a panel run stored without it): read as version 0.2, which this read-out cannot check.
Over every rated stop (SYNTHETIC: not real-user validation):
  SYNTHETIC · all plans: 1504 rated stops from 160 people; Brier 0.2272 against 0.2366 for the population's weights; gain +0.0094, 95% interval +0.0024 to +0.0165 (people resampled); AUC 0.627 against 0.506.
  SYNTHETIC · One configuration made every plan: 6d90144 · det_search+fast_search+fill_fix+travel_budget_v2.
```

```
DRY RUN on the synthetic panel, arm `base_rest`: invented travellers, their hidden ratings standing in for ratings. Not evidence about real travellers (m396). The panel's travellers come five to a scenario, so an interval from resampling travellers is too narrow here; with real people, people are the unit.
Learning by milestone (SYNTHETIC: not real-user validation): each rated stop against the prediction its plan was made with, and against the population's weights alone (the baseline). Brier score: lower is better; gain = baseline minus personal, above 0 when the person's answers helped.
Rows with fewer than 30 rated stops are exploratory: read each one, not the averages.
  after onboarding: 1481 rated stops from 160 people; observed Good 64%, mean predicted 71%; Brier 0.2277; baseline 0.2377, gain +0.0100; AUC 0.629.
  after the first rating: no rated stops yet.
  after 2 days out: no rated stops yet.
  after 5 days out: no rated stops yet.
  after 20 ratings: no rated stops yet.
340 plan(s) record no population version (made before m404, or a panel run stored without it): read as version 0.2, which this read-out cannot check.
Over every rated stop (SYNTHETIC: not real-user validation):
  SYNTHETIC · all plans: 1481 rated stops from 160 people; Brier 0.2277 against 0.2377 for the population's weights; gain +0.0101, 95% interval +0.0029 to +0.0171 (people resampled); AUC 0.629 against 0.503.
  SYNTHETIC · One configuration made every plan: 6d90144 · det_search+fast_search+fill_fix+rest_not_place+travel_budget_v2.
```

```
DRY RUN on the synthetic panel, arm `rec_vc`: invented travellers, their hidden ratings standing in for ratings. Not evidence about real travellers (m396). The panel's travellers come five to a scenario, so an interval from resampling travellers is too narrow here; with real people, people are the unit.
Learning by milestone (SYNTHETIC: not real-user validation): each rated stop against the prediction its plan was made with, and against the population's weights alone (the baseline). Brier score: lower is better; gain = baseline minus personal, above 0 when the person's answers helped.
Rows with fewer than 30 rated stops are exploratory: read each one, not the averages.
  after onboarding: 1415 rated stops from 160 people; observed Good 65%, mean predicted 73%; Brier 0.2216; baseline 0.2343, gain +0.0127; AUC 0.652.
  after the first rating: no rated stops yet.
  after 2 days out: no rated stops yet.
  after 5 days out: no rated stops yet.
  after 20 ratings: no rated stops yet.
340 plan(s) record no population version (made before m404, or a panel run stored without it): read as version 0.2, which this read-out cannot check.
Over every rated stop (SYNTHETIC: not real-user validation):
  SYNTHETIC · all plans: 1415 rated stops from 160 people; Brier 0.2216 against 0.2343 for the population's weights; gain +0.0127, 95% interval +0.0045 to +0.0209 (people resampled); AUC 0.652 against 0.491.
  SYNTHETIC · One configuration made every plan: 6d90144 · det_search+fast_search+fill_fix+loved_value+travel_budget_v2+value_choice.
```

```
DRY RUN on the synthetic panel, arm `rec_vc_rest`: invented travellers, their hidden ratings standing in for ratings. Not evidence about real travellers (m396). The panel's travellers come five to a scenario, so an interval from resampling travellers is too narrow here; with real people, people are the unit.
Learning by milestone (SYNTHETIC: not real-user validation): each rated stop against the prediction its plan was made with, and against the population's weights alone (the baseline). Brier score: lower is better; gain = baseline minus personal, above 0 when the person's answers helped.
Rows with fewer than 30 rated stops are exploratory: read each one, not the averages.
  after onboarding: 1379 rated stops from 160 people; observed Good 65%, mean predicted 73%; Brier 0.2198; baseline 0.234, gain +0.0142; AUC 0.656.
  after the first rating: no rated stops yet.
  after 2 days out: no rated stops yet.
  after 5 days out: no rated stops yet.
  after 20 ratings: no rated stops yet.
340 plan(s) record no population version (made before m404, or a panel run stored without it): read as version 0.2, which this read-out cannot check.
Over every rated stop (SYNTHETIC: not real-user validation):
  SYNTHETIC · all plans: 1379 rated stops from 160 people; Brier 0.2198 against 0.234 for the population's weights; gain +0.0142, 95% interval +0.0059 to +0.0225 (people resampled); AUC 0.656 against 0.489.
  SYNTHETIC · One configuration made every plan: 6d90144 · det_search+fast_search+fill_fix+loved_value+rest_not_place+travel_budget_v2+value_choice.
```
