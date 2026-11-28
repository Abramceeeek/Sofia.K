# The uncertainty signal: one honest flag, kept apart from suitability (design, 28 Nov 2026, batch 10; m369)

**Status: design only.** Abram (m369): "Implement only after the benchmark work has established a trustworthy evaluation method." Nothing here changes the engine yet.

## Decision first

- **ODYS answers two separate questions about each place, for each traveller:**
  1. **Suitability:** does this place appear to suit them? This is the class: must-go, strong match, good discovery, poor match, not suitable. It is a judgement of fit, from the evidence there is.
  2. **Evidence:** does ODYS have enough evidence to make that judgement? This is one flag, `insufficient_evidence: true | false`, with the reasons.
- **The flag replaces the three confidence levels** (low, medium, high), which didn't separate good judgements from bad on fresh travellers (batch 9).
- **The flag is never a suitability class and never a negative judgement.**
  - A place can be a promising match while ODYS is unsure: a good discovery, with the flag true.
  - A place can be a poor match on strong evidence: a poor match, with the flag false.
- **The "low confidence" class is retired** when this is built. Its places keep the suitability their score gives (good discovery or poor match), and the flag says that ODYS isn't sure.

## 1. When the flag is true

`insufficient_evidence` is true when **any** of these holds. Each one is a reason, given in words.

| Reason | When | In words, for the traveller |
|---|---|---|
| `no_answers` | They haven't answered anything yet | "We don't know your tastes yet." |
| `main_appeal_unknown` | The place's record says what it's about (a primary appeal), and nothing they've said touches it: no clear lean, no interest picked, no place they loved or disliked that's about it | "We don't know enough about whether you enjoy {art} yet." |
| `conflict` | Clear evidence on both sides that can't both be the deciding one (likes food, avoids crowds, at a busy food market at its busy time) | "Some of what you've told us points both ways here." |
| `unknown_at_this_time` | The place is known to be busy, or different, at some times, and the visit's own time isn't known | "It's busy on Saturday afternoons; we don't know when you'd go." |
| `population_only` | The judgement rests on most people's weights, not theirs: the score's largest terms aren't from their own answers | "This is what most people think, not yet what you do." |

## 2. When the flag is false

The flag is false when none of the above holds. That happens in either of two ways:
- **Their own word about this place decides it:** they loved it, rated it, asked for it, or excluded it.
- **Their evidence touches what the place is about, and it points one way:**
  - at least one primary appeal (or, for a card-only place, a feature it's tagged for) has clear or stated evidence from them;
  - the score's largest terms come from their own answers;
  - nothing conflicts.

**What "clear" means is already in the engine:** δ moved past 0.15, with 0.8 of the posterior on its sign; a stated interest; a place they loved that's mostly about it. **Weak evidence never clears the flag:** one dislike of a place partly about it.

## 3. Missing information is not negative evidence

| | Missing | Negative |
|---|---|---|
| What it is | Nothing they've said bears on it | Something they said points against it |
| Effect on suitability | **None.** The score is unchanged, and the class follows the score | Lowers the score, or makes it a poor match when their own answers drive it |
| Effect on the flag | **Sets it** (`main_appeal_unknown`, `population_only`) | None by itself; with a positive on the same place, `conflict` |
| Words | "We don't know enough about whether you enjoy this kind of experience yet." | "You said you didn't enjoy the British Museum, and this is a similar kind of place." |
| Ranking | Ranked by its score with everything else, never pushed down for being unknown | Ranked lower by its score |

## 4. Conflicting answers

- **Two answers about the same place:**
  - ratings are combined (averaged), over the swipe;
  - a request beats recorded evidence;
  - the newest request wins.

  That's already built (m368). Nothing conflicts there; it is resolved, and `preferences` says how.
- **Evidence for and against different things the place offers** (it serves food, which they like; it's busy, which they avoid):
  - the suitability comes from the score, which weighs both;
  - the flag is true, with `conflict`;
  - both sides are said.
- **A stated interest against their answers** (they picked food, but their answers lean away from it): stated beats weak, and clear beats stated. If two clear signs disagree, `conflict`.

## 5. How the traveller sees it

- **A recommended place with the flag true** shows its reason as now, plus one quiet line: "We don't know enough about whether you enjoy this kind of experience yet." No icon or colour that reads as a warning.
- **A place with the flag true is never described as a poor match** for that reason alone.
- **The app never shows a number, a percentage or a level** for the flag.
- **"Improve future plans"** can offer the one question that would clear it: "Do you enjoy art galleries?" That's a later step, after the benchmark shows whether answering helps.

## 6. How it will be checked before it ships (the benchmark's job)

On the sealed travellers of the preference benchmark (`scripts/preference_bench.py`), on **both** truth sources:
1. **Places with the flag true have a larger error** (engine score against the hidden truth) than places with it false, by more than the bootstrap interval. If not, the flag doesn't mean what it says, and it isn't shipped.
2. **The flag is true more often with two swipes than with the full onboarding**, and more often for unusual travellers than usual ones.
3. **Flagged places are no worse on average** than unflagged ones in the traveller's hidden ranking: the base rate, not lower. Unknown, not bad.
4. **The flag fires on a minority of judgements after the full onboarding.** A flag on most places tells no one anything. The share is reported, and no target is set until the bench is reviewed.

**Hours to build, after the benchmark is accepted:** about 3 h (GUESS), Brain only. The apps show the line where they show the reason, so about 1 h each (GUESS), with Abram's go.
