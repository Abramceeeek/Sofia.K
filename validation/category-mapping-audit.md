# Audit of the kinds-of-places mapping (`brain/data/categories.yaml`) (28 Nov 2026, batch 11; m371)

**Decision first.** The mapping is too broad. It can recreate the old kind ban in a new form:
- **What the visitor rules out:** the kind described on the card they saw: its title, its line and its example photo.
- **What the mapping excludes:** every place of the catalogue kinds Claude mapped it to, in m369.
- **For three of the eight cards, that is far more than the visitor said.** "Big museums with famous collections" excludes all 15 museums, including Sir John Soane's house, the Foundling Museum and Young V&A.

**Proposed:**
- each card lists its **core** places, the ones clearly within its own description, and only those are excluded;
- places of the same kind outside the description are **related**: a small penalty, as for a similar place, never excluded.

**Nothing has been changed** (Abram, m371: "Do not silently change mappings without documenting the effect"). The proposal waits for his approval.

## 1. Who is affected

- **Visitors from abroad only.** The kinds-of-places cards are their onboarding (D116). Londoners and the rest of the UK never see them, and no gate traveller answers them.
- **A place-specific dislike can't become a category exclusion.** Checked in `dayplan.kept_out` and the engine: a disliked place keeps out its own cards, and similar places only lose a little (`match.similar_cut`). The only path to a whole-kind exclusion is this mapping (`api.explicit_kinds`).
- **Explicit and inferred stay distinguishable in the code.**
  - The exclusion's reason reads "kinds you said aren't for you: museum".
  - The engine records it as a `dislike_kind` instruction from `settings`, with the visitor's own answer behind it.
  - **But the reason overstates:** it names the catalogue kind ("museum"), not what the visitor said ("big museums with famous collections").

## 2. The mapping today, card by card

| Card the visitor sees | Its own words | Mapped to | Places excluded today | Within its description | Outside it | Verdict |
|---|---|---|---|---|---|---|
| **Big museums with famous collections** | "Treasures from around the world, under one roof" | `museum` | 15 | the British Museum, the Natural History Museum, V&A South Kensington, the Science Museum, the National Maritime Museum | Bank of England Museum, Sir John Soane's Museum, London Transport Museum, the Wallace Collection, the Wellcome Collection's Reading Room, Young V&A, the Foundling Museum, London Museum Docklands, the Hunterian, the Garden Museum | **Too broad: 10 of 15 aren't "big museums with famous collections"** (house museums, specialist and children's museums, a reading room) |
| **Art galleries** | "Paintings you've seen in books, in front of you" | `gallery` | 5 | the National Gallery, the Courtauld, the National Portrait Gallery, Tate Modern | **the British Library's Treasures** (manuscripts and maps) | **One wrong grouping:** the British Library's catalogue kind is "gallery" |
| **Old buildings and hidden history** | "Ruins, courtyards and corners with a story" | `historic_site` | 6 | St Dunstan-in-the-East, Dr Johnson's House (its courts), Charles Dickens's house | the Cutty Sark (a ship), the Painted Hall and the Queen's House (grand royal buildings, more art and architecture than "hidden corners") | **Too broad, by its own line:** "hidden" corners, not landmarks |
| **Parks and gardens** | "Grass, trees and water in the middle of the city" | `park`, `garden`, `wild_park` | 9 | the six park breaks, Victoria Embankment Gardens, the Kyoto Garden, Richmond Park | **the Diana Memorial Playground** (a children's playground) | **Mostly right.** The playground is a different experience |
| **Views from above** | "Towers, hills and cable cars, with the whole city below" | `tower`, `roof_garden`, `viewpoint` | 4 | Horizon 22, the Sky Garden, the Garden at 120, General Wolfe's hill | — | **Right** |
| **Boats and the river** | "Seeing the city from the water" | `river_bus` | 2 | the Uber Boat by day and by night | — | **Right.** Riverside walks are rightly not included |
| **Street-food markets** | "Busy stalls, food from everywhere, eating as you go" | `market`, `food_street`, `market_hall` | 6 | Borough Market; Greenwich Market and Old Spitalfields (partly: their stalls are food and crafts) | **Portobello Road** (antiques), **eating outside around Oxford Circus** (restaurant terraces), **Leadenhall Market** (a Victorian arcade of shops and pubs) | **Too broad: 3 of 6 aren't street-food markets.** Disliking street food doesn't mean disliking shopping or architecture |
| **Something hands-on** | "Swimming outdoors, cycling through a park, doing rather than looking" | `karting`, `cycling`, `swimming` | 3 | the Lido, the bike loop, karting | — | **Right** |

**Kinds no card maps to** (restaurants, bridges, riverside walks, the arcade, the department store, cafés…) can't be excluded by a kinds-of-places answer at all. That's correct: no card describes them.

## 3. Places that belong to more than one kind

- **The catalogue gives each card one kind.** Several places are more than one: the Sky Garden is a view and a garden; V&A South Kensington is a museum with a garden at its heart; Tate Modern is a gallery with a free view; Leadenhall is a market hall and a piece of architecture.
- **Under the kind mapping:**
  - "Not for me" on parks excludes neither the Sky Garden's garden nor the V&A's;
  - "Not for me" on views above excludes the Sky Garden whole.
- **The proposal handles this directly.** Each card lists its core places, and a place can be core to more than one card.

## 4. Proposed corrections (for Abram's approval; nothing changed)

1. **Each card gets `core:`**, a list of the places clearly within its own words (the "Within its description" column above), **reviewed by Abram.** A "Not for me" excludes only those.
2. **The card's `kinds:` become `related:`.** Places of those kinds outside `core` lose a small penalty, by the same rule as a similar place (`match.similar_cut`, 0.6 × 0.5), and are never excluded.
3. **The reason says what they said, not ODYS's kind.**
   - Exclusion: "You said big museums with famous collections aren't for you."
   - For a related place: "You said big museums aren't for you; this is a smaller one, so it's still a possibility."
4. **The British Library's catalogue kind** ("gallery") is reviewed separately. It's catalogue data, and it also drives the engine's similarity fallback.
5. **Tests:**
   - each card's core places are excluded and its related ones aren't;
   - a place can be core to two cards;
   - a place-specific dislike never excludes a kind (the test exists: `test_one_disliked_museum_no_longer_keeps_every_museum_out`).

**Effect of the proposal (on the cards' own sets):**

| Card | Excluded today | Excluded under the proposal | Moved to a small penalty |
|---|---|---|---|
| Big museums | 15 | 5 | 10 |
| Art galleries | 5 | 4 | 1 (the British Library) |
| Old buildings | 6 | 3 | 3 |
| Parks and gardens | 9 | 8 | 1 (the playground) |
| Views from above | 4 | 4 | 0 |
| Boats | 2 | 2 | 0 |
| Street-food markets | 6 | 1 to 3 (Greenwich and Spitalfields: Abram's call) | 3 to 5 |
| Hands-on | 3 | 3 | 0 |

**What it changes elsewhere:**
- **The gate and the six travellers:** nothing (none of them answers these cards).
- **The preference benchmark's category scenario:** it checks big museums, so its expected exclusion falls from 15 places to 5.

**Hours:** Claude about 1 h after approval, plus about 20 min of Abram's to check the core lists.
