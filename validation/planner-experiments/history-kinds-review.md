# History kinds: for Abram's review (batch 14, m378)

**What this is:** the 11 kinds of history experience that the `history_kinds` experiment uses
(`brain/data/history_kinds.yaml`). When a history lover's cap rises above two, the rule allows **one card of a kind
a day**, so two painting galleries never count as two different experiences. It is an experiment, off by default,
and changes nothing live.

**How the cards were classified:** by Claude, from each card's own title and "what happens" line. This is a judgement
about kinds of experience, not a venue fact. A test keeps every history card (all 28 the planner treats as history)
in exactly one kind.

**Your time:** about 20 minutes. Approve as is, or mark changes against the questions in §2.

## 1. The 11 kinds

| Kind | Definition | Cards | Why grouped |
|---|---|---|---|
| **paintings** | Galleries where you stand before paintings and portraits | Courtauld · National Gallery · National Portrait Gallery · Tate Modern · Wallace Collection | Each is a walk among framed works on walls. Two in a day feel alike. |
| **world antiquities** | Ancient objects from other civilisations | British Museum (Egypt galleries, Great Court, King's Library) | The only card of its kind. |
| **books and archives** | Manuscripts, books and documents | British Library Treasures | The only card of its kind. |
| **historic houses** | A person's or an institution's home, room by room | Dickens Museum · Dr Johnson's House · Sir John Soane's Museum · Foundling Museum | You walk through domestic rooms and a life story. |
| **science and nature** | Natural history, science and medicine | Natural History Museum whale hall · Science Museum · Hunterian Museum | Specimens and inventions. *See question 3: this may be too broad.* |
| **design** | Applied art and design | V&A South Kensington · Young V&A | Objects of design, not paintings. |
| **ships and transport** | Vessels, voyages and how London moved | Cutty Sark · National Maritime Museum · London Transport Museum · London Museum Docklands | Boats, docks and vehicles. *See question 4.* |
| **architecture and interiors** | A building's interior is the experience | The Painted Hall · Queen's House | You look up and around, not at the exhibits. |
| **streets and landmarks** | Walking through or past historic places outdoors | Millennium Bridge towards St Paul's · Leadenhall Market · St Dunstan-in-the-East · Somerset House courtyard and terrace | Outdoors, on foot, heritage around you. |
| **living tradition** | A living ritual or performance in a historic place | Choral evensong at St Paul's | You attend, seated, rather than look at things. |
| **money and trade** | The history of money and commerce | Bank of England Museum | The only card of its kind. |

## 2. Questions for you (each with Claude's recommendation)

1. **Wallace Collection: paintings, or historic houses?** It is a grand house with paintings, furniture and armour
   ("ending in the Armouries").
   - *Recommendation:* keep it in **paintings**. The paintings are what most people go for, and the card ends in
     the armour, which no other card offers.
2. **Sir John Soane's Museum and the Queen's House: houses or interiors?**
   - The Soane is an architect's house "kept exactly as he left it… lit from skylights".
   - The Queen's House is the Tulip Stairs and the Armada Portrait.
   - *Recommendation:* keep the Soane in **historic houses** and the Queen's House in **architecture and
     interiors**.
3. **Science and nature: split into natural history, science and technology, and medicine?** As one kind, the
   Natural History Museum and the Science Museum, next door to each other in South Kensington, can't share a day.
   - *Recommendation:* **split it**. A whale hall, hands-on engines and the history of surgery are different
     experiences.
4. **Ships and transport: split the London Transport Museum out?** The Cutty Sark and the National Maritime Museum
   (both maritime, both in Greenwich) belong together. Buses and Tube trains in Covent Garden are a different
   experience.
   - *Recommendation:* **split** into "ships and the river" (Cutty Sark, Maritime Museum, Museum Docklands) and
     "transport" (Transport Museum).
5. **Paintings: separate modern art (Tate Modern)?** The Turbine Hall and modern galleries feel unlike old
   masters.
   - *Recommendation:* **keep together for now**. Two big painting galleries in a day is the repetition you named.
6. **The Foundling Museum in historic houses?** It is the story of a children's hospital, told through its art and
   objects, not a person's home.
   - *Recommendation:* keep it; it is the closest fit. Flagged as the weakest assignment.

## 3. Venues with more than one experience

| Venue | Cards | Kinds | What the rule does |
|---|---|---|---|
| **Somerset House** | The Courtauld · the courtyard and river terrace | paintings · streets and landmarks | Both may share a day: a gallery, then a walk out to the river |
| **St Paul's** | Millennium Bridge towards the dome · choral evensong | streets and landmarks · living tradition | Both may share a day (they make a natural evening) |
| **Greenwich** | Painted Hall and Queen's House · Cutty Sark and Maritime Museum | architecture and interiors (two) · ships and transport (two) | **Only one of each pair a day.** The Painted Hall and the Queen's House are neighbours, and many visitors see both. *Your call:* keep the rule (no two interiors in a day), or let a pair at one site count once. |
| **British Museum** | One card covering three spaces (Egypt galleries, Great Court, King's Library) | world antiquities | One card, so no change. A future King's Library card would be **books and archives**. |
| **V&A South Kensington** | One card: galleries, then sitting in the John Madejski Garden | design | The garden sit is part of the visit. It isn't a scheduled break under the new gate measure: the card is a visit. |
| **Lincoln's Inn Fields** | Soane Museum · Hunterian Museum | historic houses · science and nature | Both may share a day (neighbours, different experiences) |

**One related item for the break measure:** choral evensong is spent seated ("You sit under the dome for about 45
minutes"). It is an experience, not rest, so it isn't in `data/breaks.yaml`. Say if you'd count it as a break.
