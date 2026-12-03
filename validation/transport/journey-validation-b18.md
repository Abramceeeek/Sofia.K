# ODYS journey estimates against TfL: validation sample, NOT RUN (batch 18, m388)

**Status: built, not run.** No TfL call was made. The terms that govern a call could not be read (`tfl-licence.md`), and the task's rule was to call only if anonymous use was clearly allowed without anyone registering or accepting terms for ODYS. The portal shows anonymous calls limited to 50 a minute (https://api-portal.tfl.gov.uk/products, 2 Dec 2026) but not whether TfL's terms bind them. So nothing below is a result.

## The sample (`journey-sample.csv`, 39 legs, offline)

Built by `python scripts/tfl_validate.py build` from the gate's plans (`validation/planner-experiments/data/b17-final-eval-base.json.gz`, commit 016825d, no experiments), with card coordinates from `brain/data/moments/`. ODYS's number is `LondonEstimate.minutes` and `.mode` (the boat rows use the card's stated 62 minutes). Charing Cross (51.507819, -0.126137) starts every day.

- By ODYS mode: 16 walks, 17 Tube/bus legs under 35 min, 3 long Tube/bus legs, 3 boat legs (the westbound card's own pier-to-pier, asked with `mode=river-bus,walking`).
- Whole days, so the G11 question can be answered by re-scoring them: the family's Saturday (the Batch 17 leg Charing Cross to Greenwich included), the friends' Friday and Saturday, Sam's Friday and Saturday, Priya's Saturday, Jonas's Friday, Margaret's Sunday: the days nearest their G11 limit (pace target + 20: gentle 60, medium 90, full-on 120, as `london_gate.TRAVEL_BUDGET`). Multi-leg journeys are what TfL itself returns (the planner's own Tube/bus/walk mixes); the sample asks TfL for each leg, so a leg that TfL splits into several is the multi-leg case.
- Times of day: weekdays Friday 4 December at 08:30, 12:00, 18:00; weekend 5 and 6 December at 10:00 and 15:00 (a slot per leg by its position in the day; these are grid slots, not the plan's clock times). Spec asked for Saturday 10:00 and 15:00 and weekday 08:30, 12:00, 18:00: 24 weekend legs (12 at 10:00, 12 at 15:00) and 15 weekday legs (5, 6, 4).
- Limits of the sample: it is the planner's own legs, so it is heavy on short walks (16 of 39 are walks) and has only 3 long legs; the error of long journeys will be the least certain number.

## What Abram must do (about 10 min, then 2 min of running)

1. Read TfL's terms (checklist in `tfl-licence.md`) and decide whether a validation run with his key, and keeping a minutes-only comparison in the repository, is within them.
2. Export his own key (never in a file): `export TFL_APP_KEY=...`.
3. From `brain/`: `python scripts/tfl_validate.py run` (39 requests, at most 45 a minute, cached outside the repository in the system temp folder or `TFL_VALIDATE_CACHE`), then `python scripts/tfl_validate.py report`. This overwrites this file with the results: the error against TfL fastest and typical, by mode, length and time of day, the bias, and the G11 status of every whole day with and without TfL's minutes. The report step was tested on made-up numbers only (not kept).

## What to expect (a hypothesis, not a finding)

Batch 17's single leg: ODYS 52 against TfL fastest 41 (Charing Cross to Cutty Sark, Saturday 5 December 10:00, accessed 1 December 2026). One leg is not a distribution; ODYS's Tube/bus model is `10 min access + 1.3 × straight-line at 18 km/h + 5 min egress` (`brain/src/brain/travel.py`), which is a guess for every parameter.
