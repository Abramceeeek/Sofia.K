# The human preference pilot: research protocol (design, 28 Nov 2026, batch 11; m371; revised 29 Nov after the independent review, m372)

**Status: design only.** Abram (m371): "Stop for product approval before collecting participant data or using it to tune the engine." **No participant has been contacted and no data collected.**

**What changed after the review** (`review.md`; each change is marked *m372* below):
- part 2 is now a week after part 1;
- moments are named in plain words, with no photos;
- there is no free text;
- the reference block is gone;
- the consent covers withdrawal and tuning separately;
- the ICO fee is checked before the first participant;
- the decision rule is stricter (`methodology.md`).

## 1. Purpose, and what it can't do

- **The question:** does ODYS's personalised ranking order places closer to what a person actually enjoys than what most people like does? And than ODYS's own population ranking?
- **The pilot tests the method and gathers first independent evidence.** About 30 people and 20 places can't give statistical certainty across traveller types, and the report won't claim it.
  - *m372:* a "shown" means "worth a properly sized round", about these people.
  - The real test stays the in-app ratings after real days.
- **Two outcomes, never mixed** (Abram, m371):

| Dataset | Who answers | What it measures |
|---|---|---|
| **Experienced** | People who have done the moment | What they enjoyed, as recalled: a proxy outcome (*m372*: self-selected, often 4–5, sometimes long ago) |
| **Stated** | People who haven't | What they think they'd enjoy: a predicted appeal |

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

**Near what they told ODYS (*m372*).** Some are close to a swipe place:
- Regent's Park has Hyde Park's tags.
- The V&A and the Science Museum sit beside the Natural History Museum walk.

The analysis reports the gain separately for places near a place the person reacted to and for the rest.

*m372: the optional reference block of 6 is dropped.* Two of its places (Tate Modern, the Sky Garden) aren't among the app's 10 swipe places, so they would have been evaluated for everyone. For the others, an experienced row would mean "haven't been" in part 1 and "yes" in part 2.

## 3. Participants

- **Who:** adults (18+) who live in, work in or have visited London. Aim for **about 30**, and at least 20 analysable (§7).
  - *m372:* **the primary analysis is UK-based people.**
  - Visitors from abroad get the kinds-of-places onboarding in the real app and are a separate cohort (D116). Most would fall below 4 experienced places, so they're reported apart.
- **What is asked about them** (CLAUDE.md guardrails; nothing more):
  - where they're based (London, elsewhere in the UK, abroad), as ODYS already asks;
  - how they usually go out (solo, with friends, a partner or family);
  - their pace;
  - their interests (ODYS's own optional question).
- **Never asked:** nationality, ethnicity, religion, health, income, age beyond "18 or over", gender.
- **Recruitment:**
  - Abram's own invitation, by a link: friends, friends' circles, travel groups.
  - *m372:* one group post and one general reminder; nobody is chased individually.
  - *m372:* **no Apple colleagues** until the Apple outside-activities check is done (CLAUDE.md legal gates).
  - It is voluntary: no reward, no penalty, and stopping at any point is allowed.
- **Who the sample is (*m372*):** Abram's friends may share the taste that shaped ODYS's tags. Claims stop at "these people".
- **Diversity check, before closing:** report the counts by where they're based, company, pace and interests. Recruit further if any of those has fewer than 5 people.

## 4. Consent, privacy and retention

- **Consent screen,** before any question:
  - what it is for;
  - what's collected;
  - that it's voluntary, and they can stop or withdraw;
  - where the data goes and for how long;
  - a contact for questions;
  - *m372:* **the right to complain to the ICO;**
  - *m372:* **the form tool's name, where it stores data, and the transfer basis if outside the UK.**
- **Two separate tick boxes (*m372*):**
  1. **required:** take part in the pilot, whose results test ODYS's method;
  2. **optional:** allow the answers to be used later to tune ODYS's recommendations, only after the method is reviewed and Abram approves.

  No answers are saved without the first.
- **Pseudonymous, not anonymous (*m372*).** The dataset holds no names, emails or phone numbers. But Abram may recognise friends from their answers, and the notice says so.
- **The participant code, first (*m372*):**
  - each person gets a random code on the **first** screen, and again by the form's own receipt if they choose;
  - withdrawing means sending the code, up to the stated **withdrawal deadline** (the day before the analysis runs);
  - incomplete responses are discarded;
  - the consent version is stored with each response.

  If Abram needs to contact anyone, contact details are kept separately, by him, and deleted when the pilot closes.
- **No free text (*m372*).** "What did you like?" and "Why?" are gone. Beside Evensong, Soho, a lido or Dishoom they invite religion, sexuality, health or ethnicity (UK GDPR Art. 9), which the consent doesn't cover. The analysis never used them.
- **Storage:**
  - **Never in the repository,** and **never in the production database or its backups** (*m372*), so the 12-month deletion holds.
  - The analysis reads files from a path given at run time (`scripts/human_pilot_analysis.py`). It runs the engine in a temporary directory, deleted afterwards.
  - The raw responses are kept in one access-controlled place Abram holds.
  - **Retention:**
    - raw responses are deleted 12 months after the pilot closes, or sooner on request;
    - the aggregated results (counts and correlations) can be kept.
- **Lawful basis and notice:** consent. A short privacy notice in the form says:
  - who the controller is (Abram, until incorporation);
  - the form tool, as a processor.
- **Before the first participant (*m372*):**
  - **Abram re-checks the ICO fee.** Friends' data processed for a business isn't exempt (D108 was "before strangers").
  - A solicitor's or ICO-guidance check of the notice stays a gate before strangers.

## 5. How it runs

- **Two short web forms, outside the app** (*m372*: about 10 minutes each). They use a form tool Abram picks, or the Brain's existing anonymous swipe-page pattern (D70c: no login, no IP stored).
- **Part 1, the same questions ODYS's onboarding asks:**
  - the app's 10 swipe places (loved, fine, didn't enjoy, haven't been);
  - the 5 "this or that" days;
  - the optional interests and feelings;
  - where they're based, company and pace.

  These are the only inputs ODYS gets about them.
- **Part 2, a week later (*m372*),** linked by the code:
  - the 20 places, in a random order per person;
  - each shown as **the moment's name in plain words**, e.g. "Choral Evensong at St Paul's Cathedral" or "Portobello Road market on a Saturday";
  - **no photos and no links** (*m372*): card photos are ODYS's framing, 7 of the 26 had none, and official pages are uneven marketing.

  **No ODYS-written description, tag, score or recommendation is shown** (Abram, m371).
- *m372:* **The week's gap replaces the randomised order.** Answering both in one sitting would let someone match their part-2 ratings to what they'd just said, which favours ODYS against the crowd.

## 6. The questions in part 2 (the rating design)

For each moment:
1. **"Have you done this?"** (*m372*, the moment, not the place):
   - Yes;
   - Only passed by or through;
   - No;
   - Not sure.

   **"Only passed through" and "Not sure" count in neither dataset.**
2. **If yes:**
   - **"How much did you enjoy it?"** 1 (not at all), 2, 3, 4, 5 (loved it), or "Can't remember".
   - **"Would you do it again?"** Yes, maybe, no.
   - **"When was the last time?"** In the last 3 years, longer ago, or "Don't remember" (*m372*: the analysis has a pre-set "last 3 years" sensitivity).
3. **If no:**
   - **"How much would you like to?"** 1 (not at all) to 5 (very much), or "Don't know".
4. **Always allowed:** skipping a moment.
   - **A skip, "Can't remember" and "Don't know" are missing,** never a low rating.
   - **Not having done it is never a negative rating.** Its appeal is a stated answer, kept in the stated dataset.

## 7. How it is evaluated

The analysis plan is fixed now, before any data (`methodology.md`), and implemented and tested in `brain/scripts/human_pilot_analysis.py`.

**Decision rule** (*m372*, stricter):
- It is read only with **at least 20 analysable UK-based people,** by a close date set in advance, with no interim looks.
- On the **experienced** dataset, ODYS personalised (scored **without the price**, since the outcome is enjoyment) must beat **both**:
  - the population average;
  - ODYS's own population-only ranking.
- For each comparison:
  - **both** the t and the bootstrap 95% intervals are above 0;
  - and **no single place carries it** (leave-one-place-out).

The comparison with the simple "pick from your interests" baseline is a co-primary result, reported with its own verdict. The stated dataset is reported apart and never decides.

## 8. Effort and decisions

- **Claude:**
  - about 3 h to build the two forms or pilot pages, after approval;
  - the analysis code is written and tested on synthetic fixtures (a clear signal reads "shown", noise "not shown", bad data stops the run).
- **Abram:**
  - recruitment and follow-up, about 2–3 h over three weeks;
  - the ICO fee re-check, about 0.5 h.
- **Participants:** about 10 minutes, twice.
- **Abram's decisions before it starts:**
  1. approve this protocol;
  2. the form tool (and where it stores data);
  3. the ICO fee re-check and the privacy notice check;
  4. who invites whom (no Apple colleagues yet);
  5. the close date and the withdrawal deadline.
