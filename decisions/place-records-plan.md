# From 7 place records to 74: a staged plan (28 Nov 2026, batch 10; m369)

**Status: proposal.** Abram (m369): "I would rather have 20 genuinely well-understood places than 74 records that look complete but contain weak or unverified claims." The order follows that. Nothing starts until the preference benchmark is accepted (Abram's order: the benchmark first).

## Decision first

- **A place gets a record only when it meets the standard in code** (`brain/src/brain/experiences.py`): every claim sourced and dated; at most two primary appeals per experience, each a sourced 2; unknowns left as unknown.
- **No tag is added to make a record look complete.** A dimension nobody has read a source on stays unknown, and the engine treats it as missing, never as 0 or negative.
- **Batches of 5–7 places**, each checked before the next:
  1. the standard's automatic checks;
  2. a blind second scoring of a sample, by a separate assessor (as in batch 9);
  3. the benchmark run before and after, to see whether records improve recommendations or only explanations.
- **Each batch is the places that matter most for real days:** the places plans pick most often, then the places whose cards claim the most with the least evidence.

## Stages

| Stage | Places | What it establishes | Check | Claude's hours (GUESS) |
|---|---|---|---|---|
| 0 | The 7 reference places | Re-score their dimensions under the corrected 0-or-unknown rule. Map swipes to experiences (swipe 12 is the walk from South Kensington, not the Mammals hall) | The standard's checks; Abram checks the swipe map (about 30 min of his) | 1.5 |
| 1 | The 6 places most often in plans that have no record (from the popularity table and the gate's plans) | Their experiences, primary and secondary appeals, verified hours, dated closures, access, price, booking, checked dates | Standard's checks; second scoring of 2 of them; benchmark before and after | 3 |
| 2 | The 7 places whose cards claim most on least evidence: 3 or more tags at 2 and no checked source for the main one | The same; most likely to change what the engine says | The same | 3.5 |
| 3 | The remaining museums and galleries (art against history matters most here) | The same | The same, plus a check that no gallery's reason says history | 4 |
| — | **Stop and review with Abram at 20 places.** Is the benchmark moving? Are the second-scoring agreement and the share of verified claims holding? | | | — |
| 4 | The rest, in batches of 7, only if stage 3's review says so | The same | The same | about 10 |

**Each record needs, for each experience:**
- what is actually available there, from the place's own pages;
- what makes it distinctive: the primary appeals, each organised around and sourced;
- the secondary appeals;
- every claim marked verified, researched, inferred or unknown, with source, date and expiry;
- practical facts: opening dates and dated closures (structured, so the planner reads them: the m369 lesson), step-free access, price, booking and age rules;
- when it was last checked.

## How unknowns stay unknown

- **Every claim has a status**; the standard rejects:
  - a score without a source;
  - an interpretation marked verified;
  - an inferred claim behind a 2.
- **A dimension isn't listed until a source has been read on it.** Not listed means unknown.
- **A fact a page doesn't state is recorded as `status: unknown`** (Tate Modern's step-free route), never guessed.
- **Sites that refuse the fetch** (the British Museum, Liberty) give researched claims at best, never verified. So their hard rules stay unverified until a page can be read, and the engine says so.
- **Facts expire by type** (hours after 90 days, prices after 180). An expired fact is said, never silently used.

## What this won't do

- **No bulk import** from Overture or any other source. Overture finds candidates and coordinates only (`validation/place-knowledge/overture-sample.md`).
- **No change to real plans from a record** until Abram approves the switch from the cards' tags to the records' derived tags (`decisions/place-knowledge-model.md` §1).
