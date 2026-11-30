# "What kind of day would you like?": the day-focus control (design only; batch 15, m380)

**Status:** a design for Abram's review. Nothing is built in either app. Abram: "Don't spend time rebuilding both apps
until the history taxonomy is agreed." The Brain side is the experiments already measured (`history`,
`history_heavy`, `history_kinds` / `history_similar`), all off by default.

## 1. The question and the choices

Asked in trip setup, one day at a time, after the day's hours and Day Feel:

> **What kind of day would you like?**

| Choice | One line under it |
|---|---|
| **A balanced mix** (default) | A bit of everything you like |
| **Mostly history** | Up to four history stops, each a different kind of experience |
| **Mostly nature** | Parks, gardens and green walks first |
| **Mostly food and markets** | Markets and places to eat, with time to wander |
| **Art and culture** | Galleries, performances and design |
| **Relaxed exploration** | Neighbourhoods to wander, few fixed stops |

**A naming clash to settle first:**
- **The clash:** "Relaxed exploration" sits next to Day Feel's "Relaxed", which is about pace (breathing room,
  no more than 3 h without a break).
- **Recommendation:** call this one **"Wandering and neighbourhoods"**. Then the focus is about *what* the day holds
  and Day Feel stays about *how fast*. Abram's earlier rule holds: "Keep Day Feel separate from physical Pace".

## 2. One day or the whole trip

**Per day, with a trip-wide shortcut.**
- **Per day:** trips mix. One day at the British Museum, the next in Richmond Park.
- **Shortcut:** setup shows one control with "Same for every day" switched on. Switching it off shows a control on
  each day.
- **A day out (a single day):** one control.
- **Default:** "A balanced mix". A person who skips the question gets today's planner, unchanged.

## 3. How it works with the person's preferences

A focus is a **lean for that day**, not a new profile. Their liked, loved and disliked places, interests and model
weights stay as they are. The focus is never learned as a preference.

| Focus | What the planner does that day | What never changes |
|---|---|---|
| Mostly history | History cap of 4 (`history_heavy`), no rule against two in a row, never two near-copies | Dislikes, age and access rules, budget, pace and travel budget, opening hours, loved places, explicit must-go places |
| Mostly nature | Green places weigh more; at least one green stop if one fits | The same |
| Mostly food and markets | Food and markets weigh more; a market wander may replace a sight | The same; food needs (when built) and the lunch rules |
| Art and culture | Galleries and performances weigh more; **the near-copy rule relaxes** (two painting galleries are what's asked) | The same |
| Wandering and neighbourhoods | Area wanders (D72) weigh more, up to two a day instead of one | The same |

**Rules:**
- **A lean is a bounded utility bonus,** like the variety nudge (D113), never a hard requirement.
- **No match:** if nothing of the kind fits the day (opening hours, distance), the plan says so: "No more
  history stops fit today: everything else was closed by 17:00."
- **The person's own dislikes always win:** "mostly history" never brings back a museum they said they didn't
  enjoy.

## 4. How it shows in the itinerary

- **The day's heading:** "A history day: 4 stops, each a different kind of history".
- **A stop's reason:** names the focus when the focus chose it: "You asked for a history day: a royal interior,
  after the morning's paintings".
- **No focus words when it changed nothing:** on a "mostly nature" day that is already all parks, the heading
  just names the parks.

## 5. How the person changes it

- **Where:** tap the day's heading chip ("History day ▾") to open the same six choices.
- **Effect:** choosing another re-plans **that day only**, through the existing "Re-plan the rest" flow (D124). The
  morning stays if the day has started.
- **Undo:** for one minute ("Back to the history day").
- **Saved:** with the trip; the next re-plan keeps it.

## 6. The Brain's side

- **API:** `TripDaysIn` gets `focus` per day: `balanced` | `history` | `nature` | `food_markets` | `art_culture` |
  `wandering`. It replaces the experimental `history_day` boolean (`history_day: true` is `focus: history`).
- **Mapping:** each focus maps to the experiments already measured (history) or to new bounded leans (the others),
  each measured on the gate, three runs, before it is offered.
- **Records:** the stored plan keeps the focus, so ratings can later show whether a focus day was enjoyed more.
  The human pilot can ask exactly that.

## 7. Before building, and the cost

1. **Abram agrees the history kinds** (`validation/planner-experiments/history-review-v2.md`).
2. **The other four leans** are measured on the gate the way history was, with three runs each (about 4 h of
   engineering).
3. **Build:**
   - the Brain field, mapping and tests (about 2 h);
   - the iPhone and Android controls, the day heading and the change sheet (about 4 h each), with CI screenshots.
   - Every app change is made in both apps (D125).

The question is optional. The app works exactly as today for anyone who doesn't answer it.
