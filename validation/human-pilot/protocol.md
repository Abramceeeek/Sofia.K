# The human preference pilot: research protocol (design, 28 Nov 2026, batch 11; m371)

**Status: design only.** Abram (m371): "Stop for product approval before collecting participant data or using it to tune the engine." **No participant has been contacted and no data collected.**

## 1. Purpose, and what it can't do

- **The question:** does ODYS's personalised ranking order places closer to what a person actually enjoys than what most people like does? And does the gain hold outside ODYS's own tag vocabulary?
- **The pilot tests the method and gathers first independent evidence.** About 30 people and 20 places can't give statistical certainty across 16 traveller types, and the report won't claim it (§7).
- **Two outcomes, never mixed** (Abram, m371):

| Dataset | Who answers | What it measures |
|---|---|---|
| **Experienced** | People who have been to the place | What they actually enjoyed: an outcome |
| **Stated** | People who haven't been | What they think they'd enjoy: a predicted appeal |

## 2. The places (`places.yaml`)

**20 held-out places.** None is linked to an onboarding swipe place, so ODYS can't have been told about them directly:
- **Museums and galleries:** the National Gallery, the Science Museum, V&A South Kensington, Sir John Soane's Museum.
- **Historic places:** the Cutty Sark, St Dunstan-in-the-East.
- **Parks:** Regent's Park, Richmond Park.
- **Views:** Horizon 22, the Garden at 120.
- **Markets and shops:** Greenwich Market, Portobello Road on a Saturday, Leadenhall Market, Liberty.
- **Food and evenings:** Dishoom Covent Garden, Soho and Chinatown in the evening.
- **Active:** karting at Canary Wharf, London Fields Lido.
- **Culture and walks:** Evensong at St Paul's, the King's Cross canal.

They mix famous and little-known places, and kinds that split people. Liberty is one of the seven reference records.

**An optional reference block of 6:** the other six reference records (the British Museum, Borough Market, the Natural History Museum, Hyde Park, the Sky Garden, Tate Modern).
- They're onboarding swipe places, so they're evaluated only for a person who answered "haven't been" to them in part 1.
- They test the experience model, not the ranking.

## 3. Participants

- **Who:** adults (18+) who live in, work in or have visited London. Aim for **about 30**, of whom at least 10 visit London rather than live there. The point is a spread of interests, not of identity.
- **What is asked about them** (CLAUDE.md guardrails; nothing more):
  - where they're based (London, elsewhere in the UK, abroad), as ODYS already asks;
  - how they usually go out (alone, friends, partner, family);
  - their pace;
  - their interests (ODYS's own optional question).
- **Never asked:** nationality, ethnicity, religion, health, income, age beyond "18 or over", gender.
- **Recruitment:** Abram's own invitation (friends, colleagues' circles, travel groups), by a link. It is voluntary: no reward, no penalty, and stopping at any point is allowed.
- **Before anyone outside Abram's friends is invited, the CLAUDE.md gates apply:** the ICO fee check (D108), and the Apple outside-activities check if the pilot runs inside the app. **The recommendation is to run it outside the app** (§5), so no TestFlight build is involved.
- **Diversity check, before closing:** report the counts by where they're based, company, pace and interests. Recruit further if any of those has fewer than 5 people.

## 4. Consent, privacy and retention

- **Consent screen,** before any question:
  - what it is for;
  - what's collected;
  - that it's voluntary, and they can stop or withdraw;
  - where the data goes and for how long;
  - a contact for questions;
  - that answers never feed the app until the method has been reviewed.

  A tick box to agree, and no answers saved without it.
- **No names, emails or phone numbers in the dataset.** Each person gets a random code shown on the last screen; withdrawing means sending the code. If Abram needs to contact anyone, contact details are kept separately, by him, and deleted when the pilot closes.
- **Free text** carries a line: "Please don't include names or anything that identifies you or others." Any personal detail that slips in is deleted before analysis.
- **Storage:**
  - **Never in the repository.** The analysis reads files from a path given at run time (`scripts/human_pilot_analysis.py`).
  - The raw responses are kept in one access-controlled place Abram holds.
  - **Retention:**
    - raw responses are deleted 12 months after the pilot closes, or sooner on request;
    - the aggregated, anonymised results (counts and correlations) can be kept.
- **Lawful basis and notice:** consent. A short privacy notice in the form says who the controller is (Abram, until incorporation) and names the form tool as a processor. **A solicitor's or ICO-guidance check before strangers are invited** (Abram's existing gate).

## 5. How it runs

- **One web form, outside the app,** about 15 minutes. It uses a form tool Abram picks, or the Brain's existing anonymous swipe-page pattern (D70c: no login, no IP stored).
- **Part 1, the same questions ODYS's onboarding asks:**
  - the 10 swipe places (loved, fine, didn't enjoy, haven't been);
  - the 5 "this or that" days;
  - the optional interests and feelings;
  - where they're based, company and pace.

  These are the only inputs ODYS gets about them.
- **Part 2, the 20 held-out places, then the optional 6,** in a random order per person. For each:
  - its name;
  - one photo (openly licensed, already credited in `design/photo-credits.md`);
  - a link to its own official page.

  **No ODYS-written description, tag, score or recommendation is shown** (Abram, m371).
- **The order of parts 1 and 2 is randomised per person,** half each way, and the analysis checks for an order effect.

## 6. The questions in part 2 (the rating design)

For each place:
1. **"Have you been here?"** Yes, No, or Not sure. "Not sure" counts as not visited.
2. **If yes:**
   - **"How much did you enjoy it?"** 1 (not at all), 2, 3, 4, 5 (loved it), or "Can't remember".
   - **"Would you go again?"** Yes, maybe, no.
   - **"When was your last visit?"** In the last year, 1–3 years ago, longer ago.
   - **Optional:** "What did you like?" and "What didn't you like?" (free text); "Did anything about that visit affect how you felt?" (the crowds, the weather, who you were with, the time of day, the cost, something else).
3. **If no or not sure:**
   - **"How much would you like to go?"** 1 (not at all) to 5 (very much), or "Don't know".
   - **Optional:** "Why?" (free text).
4. **Always allowed:** skipping a place.
   - **A skipped place, "Can't remember" and "Don't know" are missing,** never a low rating.
   - **An unvisited place is never a negative rating.** Its appeal is a stated answer, kept in the stated dataset.

## 7. How it is evaluated

The analysis plan is fixed now, before any data (`methodology.md`), and implemented in `brain/scripts/human_pilot_analysis.py`.

**Decision rule:** ODYS is "better than what most people like" for this pilot only if, on the **experienced** dataset:
- the person-bootstrap 95% interval of its paired difference from the population ranking is above 0;
- **and** the gain isn't negative outside the tag vocabulary.

The stated dataset is reported apart, as a secondary result.

## 8. Effort and decisions

- **Claude:** about 3 h to build the form or pilot page, after approval; analysis code is already written and tested on a synthetic fixture.
- **Abram:** recruitment and follow-up, about 2–3 h over two weeks.
- **Participants:** about 15 minutes each.
- **Abram's decisions before it starts:**
  1. approve this protocol;
  2. the form tool;
  3. the ICO fee and privacy notice check;
  4. who invites whom.
