# Independent review of the human pilot design (28 Nov 2026)

*An AI review (Claude, read-only, no code run) of a design and untested code. It is not evidence about people or about ODYS.*

## Verdict

The basics are right: the method is fixed before data, the baseline is other people's ratings (leave one out), the datasets are kept apart, missing is never low, no ODYS text is shown, and no protected characteristic is asked. **It is not ready to collect data.**

1. One person answers both parts in one sitting. Self-consistency inflates ODYS and the simple baseline against the population average, which is the primary contrast.
2. ODYS's score is net of price, but the outcome is enjoyment.
3. The second decision criterion passes vacuously or by coin flip, and it isn't outside the tag vocabulary.
4. Engine calls aren't checked, so a bad export value silently scores a person as "nobody".
5. Free text invites special-category data the consent doesn't cover.

Power for the bench's +0.09 is about 15–30%, so even "shown" would likely overstate the gain.

## Validity

- **Shared sitting (major).** Someone who has just picked "history & culture" and "loved the British Museum" rates the National Gallery to match. Randomising the order detects an asymmetric effect but can't remove a shared one, and with about 15 per arm the check has almost no power. Run part 2 a week later, linked by the code.
- **A proxy outcome.** Experienced rows are self-selected, range-restricted (mostly 4–5) and recalled, often from long ago (school trips). ODYS ranks places people *haven't* been to. Say it's a proxy; the in-app ratings remain the real test.
- **Recency is unusable:** `ratings.csv` has no column for it. Add one, with a pre-set "last 3 years" sensitivity, or drop the question.
- **Place vs moment.** The cards are moments (Evensong, Portobello on a Saturday, Soho after dark). Someone who walked past St Paul's answers "been". Ask "Have you done this?", naming the moment, with an "only passed through" option.
- **Price.** Cost is in the score (`features.py:45`) that the analysis reads (`human_pilot_analysis.py:85`). Karting (£35), the Cutty Sark (£22) and Dishoom (£19) lose points for a cost nobody rated. Use the non-cost part (CLAUDE.md's V), or ask "Was it worth what you paid?".
- **The product's order isn't tested.** Karting and the lido are `not_suitable` for a gentle pace (`dayplan.kept_out`) but keep their raw score, while `match.rank` puts them last. Report both orders.
- **Held out, but near.** Regent's Park has Hyde Park's exact tags, and the V&A and the Science Museum adjoin the NHM walk. Report the gain for places near a reacted swipe place and for the rest.
- **The reference block contradicts itself.** Tate Modern and the Sky Garden (items 8 and 9) aren't among the 10 swipes, so the code evaluates them for everyone, not only after "haven't been" (§2). For the other four, an experienced row means "haven't been" then "yes": an inconsistency, not data. The code also pools them into the primary measure, though they "test the experience model, not the ranking". Exclude them.
- **What people see.** 7 of the 26 places have no credited photo (`photo-credits.json`: the Science Museum, the V&A, the Cutty Sark, Greenwich Market, Dishoom, the Sky Garden, Tate Modern), contrary to §5. Card photos are ODYS's framing (the benchmark's truth-B problem in small). Official pages are uneven marketing. Show the name only for experienced ratings, the same neutral stimulus for every stated one, and log link clicks.
- **Sample.** The founder's friends share the taste that built the engine's tags, so claims stop at "these people". Visitors from abroad get kinds-of-places cards in the real app and leave Test B (D116). Here they'd mostly fall below 4 experienced places. Make UK-based people the primary analysis.

## The two datasets

They are kept apart correctly in `evaluable()` (146–149), in both leave-one-out baselines and in the decision rule. An unvisited place is never a low rating. Gaps:
- "Not sure" goes to stated, but that appeal is partly memory. Exclude it from both.
- A `visited` value such as an export's "not sure" vanishes from both datasets, while `coverage()` counts it as stated. Validate values and fail loudly.
- "Would you go again", a pre-registered secondary outcome, is loaded (60) and never analysed.

## The analysis code

- **Silent failures (bug).** No response at 92–98 is checked. `ProfileIn` takes `solo`, not the protocol's "alone". A 422 drops the whole profile, and an unknown swipe item or task drops them all. ODYS then equals population-only, biasing toward "not shown". Assert 204.
- **Data left on disk.** `tempfile.mkdtemp()` (72) writes everyone's answers to a SQLite file that is never deleted. Use `TemporaryDirectory()`.
- **Unequal denominators.** Each ranking's mean Spearman covers different people (`spearman` returns None for all-equal scores). Use the common set, or count those as ρ = 0.
- **The near-tag gate holds by construction.**
  - `ok2 = acc is None or acc >= 0.5` (220) passes with no pairs.
  - It is a pooled point estimate against chance, though §7 says "the gain".
  - By my hand calculation from the tags, the few qualifying pairs are museum-like: National Gallery–Cutty Sark 0.94, Liberty–Cutty Sark 0.92, Regent's–Hyde 1.00. Horizon 22–Sky Garden is exactly 0.90, so floating-point rounding decides it.
  - On those pairs, ODYS's only distinguishing inputs are price, the interest map (mostly tag thresholds, `aspiration.py:41`), kind penalties and small tag gaps. That isn't taste outside the tags.
  - "Rated differently" has no noise floor: a 4 against a 5 counts.
  - Replace it with a person-level comparison against the population, with an interval. Report it; don't gate on it.
- **Order effect.** The methodology says the paired difference; the code reports the mean ODYS ρ, with no interval and no action.
- **Intervals.** A percentile bootstrap at about 20 people is too narrow. The places are fixed, so one of the 20 (karting, say) can drive everyone's result. Add a t or BCa interval and a leave-one-place-out range.
- **Tests that can't fail.** The assertion at 74–75 of `test_unvisited_and_missing_never_count_as_experienced` is a tautology (every evaluable row has a rating). The appeal values (2, 4) overlap enjoyment's 2. No test shows that a signal gives "shown" and noise "not shown", nor covers the near-tag or reference paths.

## Power and claims

The arithmetic is right (about 96 people for 0.1; 0.18 at 30). But:
- 0.35 for the difference, with about 0.4 per ranking, implies the per-person ρs correlate at about 0.6. At 4 places, the null SD of ρ is 0.58.
- The analysable N falls below 30 after the 4-place filter (GUESS 15–25).
- At the bench's +0.09, an upper bound from a world shaped by the tags, power is about 29% (n 30, SD 0.35) to 14% (n 20, SD 0.45).

So "shown" would likely be an overestimate (the winner's curse), and only "better than the mean of about 25 friends".
- **Outputs:** an estimate with its interval, plus go/no-go numbers (visit rates, completion, missingness, the SD of the differences). "Shown" then means "worth a properly sized round".
- **Stopping:** a minimum analysable N (say 20) and a close date, with no interim looks.
- **Comparisons:** ODYS against ODYS population-only, and against the simple baseline, as paired co-primaries. Beating the crowd isn't personalisation if the population weights do the work.
- **Tuning:** none on this pilot. A third of 30 people, on the same 20 places, tests neither new people nor new places.

## Consent, privacy and ethics

- **Pseudonymous, not anonymous.** Abram can recognise friends from their answers. Say so.
- **Special-category data.** "Why?" and "What did you like?" beside Evensong, Soho, a lido or Dishoom invite religion, sexuality, health or ethnicity (Art 9), with no Art 9 condition. The analysis ignores free text, so drop it.
- **Bundled purposes.** "Never feeds the app until reviewed" implies later commercial tuning. Ask for that with a separate, optional tick.
- **Withdrawal (Art 7(3)).** A code shown only at the end leaves partial answers and lost codes beyond withdrawal. Show it first, discard incomplete responses, set a deadline before the analysis, and store the consent version with each response.
- **Notice and storage.** Add the right to complain to the ICO, and the form tool's location and transfer basis. Keep the data out of the production database and its backups, or the 12-month deletion fails.
- **ICO fee.** Friends' data processed for a business isn't exempt. Re-check before the first participant, not only before strangers.
- **Recruitment.** No Apple colleagues before the outside-activities check. Use a group post and one general reminder, and never chase individuals. 26 branching places take nearer 20–30 minutes (GUESS), not 15.
- **Records.** m371 has no decision-log row. Record Abram's requirements verbatim.

## Top 5 changes

1. **A trustworthy engine run (GUESS 2 h):** assert every response; validate the CSVs; a temporary directory; tests that can fail (signal → "shown", null → "not shown", the tautology fixed).
2. **A fair comparison (GUESS 3 h):** the non-cost score or a "worth it" question; co-primaries against population-only and the simple baseline; reference places out; the product's order, recency and near-swipe splits as sensitivities.
3. **A pilot decision rule (GUESS 1.5 h):** t/BCa and leave-one-place-out intervals; a minimum N and a close date; the near-tag gate replaced by a reported comparison; go/no-go numbers; no tuning.
4. **Less shared-sitting and stimulus bias (GUESS 2 h, plus Abram 0.5 h):** part 2 a week later; "Have you done this?"; one stimulus for all 26, or none; "Not sure" excluded; UK-based people as primary.
5. **Consent and data (GUESS 2 h for Claude, plus Abram's ICO check and the solicitor):** no free text; a tuning tick; the code first and a deadline; wording on pseudonymity, the ICO and transfers; a store outside the backups.
