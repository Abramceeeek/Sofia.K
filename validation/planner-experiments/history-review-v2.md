# History experiences: the review, version 2 (batch 15, m380)

**For Abram's decision, about 20 minutes.**

**What changed since version 1:**
- **Two levels instead of one** (your rule: "discourage repetition, not automatically prohibit every same-category
  pairing").
  - **Broad kinds** describe what an experience is about. They are used to report variety, and they never block a
    pair.
  - **Near-copy groups** hold experiences that feel the same to do. Only these are held to one a day.
- **The two splits are applied** to the broad kinds.
- **The Greenwich pair is allowed.**

Both versions are experiments, off by default: `history_kinds` (version 1) and `history_similar` (version 2).

## 1. Broad kinds (14, after the two splits): every card

| Broad kind | Definition | Cards |
|---|---|---|
| Paintings | Galleries of paintings and portraits | Courtauld · National Gallery · National Portrait Gallery · Tate Modern · Wallace Collection |
| World antiquities | Ancient objects from other civilisations | British Museum (Egypt galleries, Great Court, King's Library) |
| Books and archives | Manuscripts, books and documents | British Library Treasures |
| Historic houses | A person's or an institution's rooms and story | Dickens Museum · Dr Johnson's House · Sir John Soane's Museum · Foundling Museum |
| **Natural history** (split) | Specimens and the natural world | Natural History Museum whale hall |
| **Science and technology** (split) | Engines, inventions, hands-on science | Science Museum |
| **Medicine** (split) | The history of surgery and the body | Hunterian Museum |
| Design | Applied art and design | V&A South Kensington · Young V&A |
| **Ships and the river** (split) | Vessels, voyages, docks | Cutty Sark · National Maritime Museum · London Museum Docklands |
| **Transport** (split) | How London moved | London Transport Museum |
| Architecture and interiors | The building's interior is the experience | The Painted Hall · Queen's House |
| Streets and landmarks | Historic places walked through outdoors | Millennium Bridge towards St Paul's · Leadenhall Market · St Dunstan-in-the-East · Somerset House terrace |
| Living tradition | A ritual or performance in a historic place | Choral evensong at St Paul's |
| Money and trade | The history of money | Bank of England Museum |

## 2. Near-copy groups (one a day): `brain/data/history_similar.yaml`

| Group | Cards | Why they feel the same |
|---|---|---|
| **Painting galleries** | National Gallery · Courtauld · National Portrait Gallery · Wallace Collection | Each is standing before framed paintings in quiet rooms. Two in a day was the repetition you named. |
| **Writers' houses** | Dickens Museum · Dr Johnson's House | Each is a Georgian townhouse room by room, ending in a writer's study. |
| **Design museums** | V&A South Kensington · Young V&A | Each is galleries of objects and design. |

**Deliberately not grouped:**
- **Tate Modern** (modern art in the Turbine Hall, unlike old masters).
- **The Soane** (an architect's curiosities, not a writer's rooms).
- **The Foundling Museum** (a children's hospital's story).
- **The Natural History Museum, the Science Museum and the Hunterian:** three different experiences, though
  neighbours.
- **The Cutty Sark and the National Maritime Museum:** a ship's decks against galleries of maps.
- **The Painted Hall and the Queen's House.**

## 3. The six questions from version 1, answered with the two levels

1. **The Wallace Collection:** in Paintings and in the painting-galleries group. The armour at the end doesn't change
   what most of the visit is.
2. **The Soane and the Queen's House:** the Soane is a historic house and the Queen's House an interior. Neither is
   in a near-copy group.
3. **Split science and nature:** **done** (natural history, science and technology, medicine). The Natural History
   Museum and the Science Museum, next door to each other, may share a day.
4. **Split ships and transport:** **done.** The Transport Museum stands alone.
5. **Modern art apart from paintings:** Tate Modern stays in broad Paintings for variety reporting, but outside the
   painting-galleries group, so it may share a day with the National Gallery.
6. **The Foundling Museum:** kept in Historic houses, still the weakest fit; no group.

## 4. The Painted Hall and the Queen's House

**Allowed together.**
- **Different experiences:** looking up at a vast painted ceiling, against climbing the Tulip Stairs to a house's
  paintings.
- **One coherent visit:** they are neighbours in Greenwich.
- **Version 1** held them to one a day because they shared a broad kind. **Version 2** doesn't, because they share
  no near-copy group.

The same holds for the other coherent pairs: Greenwich's Cutty Sark and Maritime Museum, South Kensington's Natural
History and Science Museums, Lincoln's Inn Fields' Soane and Hunterian, and St Paul's bridge walk and evensong.

## 5. Results

**The runs:**
- All at Brain commit b4bb545, through the real API with a 1 s search, 3 repeats each.
- Data: `data/b15-*.json.gz`. Comparisons: `compare-b15.md` (the gate's 8 travellers) and
  `compare-b15-with-request.md` (plus Priya asking for a history-heavy day).
- **Synthetic travellers and predicted utility.** These measure what the planner does, not whether real people
  enjoy it (Abram: "Do not assume synthetic enjoyment scores establish real-user satisfaction").

**Today's planner against the two versions** (A is today; v1 and v2 add the history experiments: v1 enforces the broad
kinds, v2 only the near-copy groups):

| | A (today) | v1: one of each broad kind | v2: near-copies only |
|---|---|---|---|
| Gate failures per repeat (8 travellers) | 14.7 | 13.0 | 13.0 |
| G2b / G11 / G12 | 6.7 / 7.3 / 0.7 | 5.0 / 7.3 / 0.7 | 5.0 / 7.0 / 1.0 |
| Predicted utility a day (8) | 1.30 | 1.47 | 1.44 |
| Priya: failures · utility over the trip | 2.0 · 7.20 | 0.0 · 9.77 | 0.0 · 9.77 |
| Priya asking for a history day | 2.0 · 7.20 | 0.0 · 12.52 | 0.0 · 12.20 |
| History stops a day (Priya asking) | 2 | 4 | 4 |

- **The official gate, three runs each:**
  - A: 15, 16 and 15 failures.
  - v2: 12, 13 and 12 failures.
  - Files: `gate-baseline-b15.md` and `gate-history+history_heavy+history_similar.md`.
- **The gain is Priya's:**
  - Her two G2b failures go.
  - No other traveller changes beyond the runs' own range. The friends move between 1.44 and 1.85; the experiments
    don't touch them, so this is the search varying.
- **Margaret** (history as a field, Relaxed) is unchanged: 3.65 to 3.72, all within noise.

**Repetition on the history days** (Priya, Priya asking for a history day, and Margaret: 27 days per version):

| | A | v1 | v2 |
|---|---|---|---|
| History stops | 75 | 78 | 102 |
| Days with two near-copies (one near-copy group twice) | 0 | 0 | **0** |
| Days with a repeated broad kind (the 14 kinds) | 1 | 0 | 7 |

**The 7 repeated-kind days in v2:**
- **Margaret, Friday (1 of 3 repeats):** the National Gallery and Tate Modern. This happens today too.
- **Priya's history Friday (3 of 3):** the Millennium Bridge walk towards St Paul's and the walk through Somerset House
  to the river terrace. Both are Streets and landmarks.
- **Priya's history Sunday:**
  - **The Soane and the Dickens Museum (2 of 3):** both Historic houses.
  - **The Painted Hall and the Queen's House (1 of 3):** the Greenwich pair, with the Maritime Museum between them.

- **The Greenwich pair:**
  - Appears in v2, as intended.
  - v1 could never plan it.
  - Today's planner didn't plan it either, because it caps history at two.
- **No near-copy pair was planned in any version.**

## 6. What I recommend

1. **Keep v2's structure, behind the flag.**
   - Near-copy groups are enforced; broad kinds are only reported.
   - It matches v1 on the gate (13.0 against 13.0) and for Priya (9.77 each; 12.20 against 12.52 when she asks
     for a history day, within the range of the runs).
   - Unlike v1, it allows the coherent pairs: Greenwich, South Kensington, Lincoln's Inn Fields and St Paul's.
   - v1 (`history_kinds` enforcement) can be retired once you agree.
2. **One question for you: the two riverside walks.**
   - The Millennium Bridge walk and the Somerset House terrace were planned together on Priya's history Friday in
     every run.
   - They are a bridge crossing towards a dome, and a courtyard opening onto a terrace.
   - **I'd leave them ungrouped.** But if a "walk to the river" twice in a day feels like repetition to you, a fourth
     group ("riverside walks") is one line in `data/history_similar.yaml`.
3. **The Soane and the Dickens Museum together** (2 of 3 runs): a house of curiosities against a writer's rooms. **Not
   near-copies**, as in section 2.
4. **What would change before adoption:**
   - your approval of the groups and kinds;
   - then the day-focus control (`design/day-focus.md`).
   - Nothing is live. The flags stay off by default.
