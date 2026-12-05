# The history model, version 2: complete definitions and assignments (batch 16, m382)

**Status:** approved by Abram behind a flag (m382). It is off unless `BRAIN_PLANNER_EXPERIMENTS` names `history_v2`,
which is never set in Render. Version 1 (`history_v1`) is kept whole as the rollback. Data:
`brain/data/history_similar.yaml` (`similar` and `broad`); version 1's kinds stay in `brain/data/history_kinds.yaml`.

## The rules

| Who | History stops a day | What is held to one a day |
|---|---|---|
| Everyone else | 2 (D127), never two in a row | nothing new |
| A stated interest in history and culture | up to 3, never two in a row (D127) | one card of each near-copy group |
| An explicitly requested history-heavy day (that day only) | up to 4 different experiences; two in a row allowed | one card of each near-copy group |

Every other rule is unchanged:
- opening hours, journeys and the travel budget;
- money budget, dislikes, age and booking rules;
- loved places and the places asked for.

The **broad kinds describe; they never block a pair.**

## Near-copy groups (enforced: at most one card of a group a day)

A near-copy is an experience that feels the same to do as another. **A shared broad kind is not enough.**

| Group | Definition | Cards |
|---|---|---|
| **Painting galleries** | Standing before framed paintings and portraits in quiet gallery rooms | National Gallery · Courtauld Gallery · National Portrait Gallery · Wallace Collection |
| **Writers' houses** | A writer's Georgian townhouse, room by room, ending in the study | Dickens Museum · Dr Johnson's House |
| **Design museums** | Galleries of objects, applied art and design | V&A South Kensington · Young V&A |

**Not near-copies** (they may share a day):
- **The Millennium Bridge walk and the Somerset House terrace** (Abram, m382: "Their geographical proximity is a
  reason to recommend them together, not a reason to prevent it").
- **The Painted Hall and the Queen's House** (Greenwich neighbours).
- **The Cutty Sark and the National Maritime Museum.**
- **The Natural History Museum and the Science Museum.**
- **The Soane and the Hunterian.**
- **The Soane and the Dickens Museum.**
- **Tate Modern and the National Gallery.**

## The 14 broad kinds (descriptive)

| Broad kind | Definition |
|---|---|
| Paintings | Galleries of paintings and portraits |
| World antiquities | Ancient objects from other civilisations |
| Books and archives | Manuscripts, books and documents |
| Historic houses | A person's or an institution's rooms and story |
| Natural history | Specimens and the natural world |
| Science and technology | Engines, inventions, hands-on science |
| Medicine | The history of surgery and the body |
| Design | Applied art and design |
| Ships and the river | Vessels, voyages, docks |
| Transport | How London moved |
| Architecture and interiors | The building's interior is the experience |
| Streets and landmarks | Historic places walked through outdoors |
| Living tradition | A ritual or performance in a historic place |
| Money and trade | The history of money |

## Every history card (28), generated from the data

| Card | Title | Broad kind (describes) | Near-copy group (one a day) | Version 1 kind (rollback) |
|---|---|---|---|---|
| `m_courtauld_gallery` | Van Gogh's bandaged ear and Manet's barmaid at the Courtauld | Paintings | Painting galleries | paintings |
| `m_national_gallery` | From Trafalgar Square into the quiet of the National Gallery | Paintings | Painting galleries | paintings |
| `m_national_portrait_gallery` | Centuries of British faces at the National Portrait Gallery | Paintings | Painting galleries | paintings |
| `m_tate_modern` | Into the Turbine Hall and the free galleries of Tate Modern | Paintings | — | paintings |
| `m_wallace_collection` | A quiet hour among the Wallace Collection's armour and paintings | Paintings | Painting galleries | paintings |
| `m_bm_great_court` | Egypt galleries, the Great Court, then the King's Library | World antiquities | — | world antiquities |
| `m_british_library_treasures` | Quiet treasures in the British Library | Books and archives | — | books archives |
| `m_dickens_museum` | Charles Dickens's house on Doughty Street | Historic houses | Writers' houses | historic houses |
| `m_dr_johnsons_house` | Through the courts off Fleet Street to Dr Johnson's House | Historic houses | Writers' houses | historic houses |
| `m_foundling_museum` | The Foundling Museum on Brunswick Square | Historic houses | — | historic houses |
| `m_soane_museum` | Sir John Soane's house of curiosities, top-lit and full of mirrors | Historic houses | — | historic houses |
| `m_nhm_whale_hall` | Into the whale hall | Natural history | — | science nature |
| `m_science_museum` | Hands-on and wide-eyed at the Science Museum | Science and technology | — | science nature |
| `m_hunterian_museum` | The Hunterian: the art and science of surgery | Medicine | — | science nature |
| `m_va_south_kensington` | The V&A's galleries and the garden at its heart | Design | Design museums | design |
| `m_young_va` | Play, design and stories at Young V&A, Bethnal Green | Design | Design museums | design |
| `m_cutty_sark` | On deck and under the hull of the Cutty Sark | Ships and the river | — | ships transport |
| `m_museum_docklands` | The river's story at London Museum Docklands | Ships and the river | — | ships transport |
| `m_national_maritime_museum` | Ships, maps and great voyages at the National Maritime Museum | Ships and the river | — | ships transport |
| `m_transport_museum` | Climb aboard old buses and Tube trains at the London Transport Museum | Transport | — | ships transport |
| `m_painted_hall` | Under the ceiling of the Painted Hall, Greenwich | Architecture and interiors | — | architecture interiors |
| `m_queens_house` | The Tulip Stairs at the Queen's House, Greenwich | Architecture and interiors | — | architecture interiors |
| `m_leadenhall_market` | Leadenhall Market: Victorian arches on the site of Roman London | Streets and landmarks | — | streets landmarks |
| `m_millennium_bridge_dome` | Across the Millennium Bridge towards St Paul's dome | Streets and landmarks | — | streets landmarks |
| `m_st_dunstan_garden` | A ruined church garden hidden in the City | Streets and landmarks | — | streets landmarks |
| `m_to_river_somerset` | Through Somerset House to the river terrace | Streets and landmarks | — | streets landmarks |
| `m_evensong_st_pauls` | Choral evensong under St Paul's dome | Living tradition | — | living tradition |
| `m_bank_of_england_gold` | Lift a real gold bar at the Bank of England Museum | Money and trade | — | money trade |

**Checked by tests** (`brain/tests/test_experiments.py`):
- every card the planner treats as history has one broad kind;
- each near-copy group sits inside one broad kind;
- the named pairs above are not grouped;
- `history_v1` and `history_v2` can't be switched on together.
