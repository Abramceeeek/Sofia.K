# What could explain a traveller's ratings beyond today's tags (m404, step 4)

**SYNTHETIC PEOPLE, diagnostic only (m396).** Written by `brain/scripts/panel_reach.py` from the panel's hidden ratings: 160 invented travellers, each with a rating of the 74 ready cards. The assessors never saw a tag, but their idea of a place overlaps with the tags' author's, so every number here flatters the tags. R² is the share of one traveller's ratings explained with each card left out of its own fit; the median over the travellers.

## 1. Today's columns

The 16 tag and price columns: 0.298 by least squares (the panel report's 30%), and 0.376 with shrinkage (best at strength 20; 0.5: 0.308, 1: 0.317, 2: 0.329, 5: 0.350, 10: 0.371, 20: 0.376, 40: 0.365, 80: 0.334). Shrinkage is the fairer line: 16 weights from 74 cards overfit without it, and the Brain's own prior shrinks.

## 2. The catalogue's own category and type, as columns beside the tags

One column added at a time (least squares, change in the left-out median R²). A category or type is a column when 3 or more cards carry it.

| Column added | Cards | Left-out R² | Change |
|---|---|---|---|
| category: shopping | 6 | 0.323 | +0.025 |
| type: market | 4 | 0.311 | +0.014 |
| category: culture | 28 | 0.309 | +0.012 |
| category: nature | 10 | 0.300 | +0.002 |
| type: riverside | 3 | 0.299 | +0.001 |
| type: park | 6 | 0.299 | +0.001 |
| category: activity | 3 | 0.288 | -0.010 |
| type: historic_site | 6 | 0.284 | -0.014 |
| type: restaurant | 7 | 0.282 | -0.016 |

The table shows the six largest and the three smallest of 14 columns. With shrinkage, the best strength for each set:

| Columns | Left-out R² | at strength |
|---|---|---|
| today's columns | 0.376 | 20 |
| + the best single column | 0.382 | 10 |
| + every category (7) | 0.382 | 20 |
| + every category and type (14) | 0.372 | 40 |

The best single column (`category: shopping`) at strength 20: 34 travellers gain more than 0.02 and 7 lose more than 0.02. By scenario (a mean of five travellers), the largest: shops_and_streets +0.064, on_the_water +0.045, young_children +0.035; the smallest: special_and_bookable -0.009, recharge -0.010.

## 2b. Two columns made by hand from facts already on file

**Chosen after reading the errors in section 3, on the same data, so these gains are optimistic.** A column is 1 for the cards named and 0 for the rest; shrinkage at strength 20; the interval is for the change in the median, scenarios drawn with replacement.

| Column added | Cards | Left-out R² | Change (95% interval) | Travellers who gain over 0.02 | who lose over 0.02 |
|---|---|---|---|---|---|
| made for children, by the card's own text | m_diana_playground, m_young_va | 0.403 | +0.027 (+0.007 to +0.046) | 88 | 4 |
| listed under "Finance & tech" | a_kings_cross_canal, m_bank_of_england_gold, m_canary_wharf_towers, m_city_towers_walk, m_garden_at_120, m_horizon_22 | 0.392 | +0.016 (-0.001 to +0.039) | 48 | 7 |
| both | the two above | 0.416 | +0.041 (+0.022 to +0.067) | 105 | 5 |

How much of the cards' own mean rating (their general appeal, section 3) these columns describe, each card left out: today's columns 0.40; with the two columns 0.59.

Neither is a taste. "Made for children" is a fact about who a card is for: a rule (plan it for families only), not a weight. For "Finance & tech", the 30 travellers who picked that interest rate its cards 3.1 to 3.6; the 130 who did not rate `m_canary_wharf_towers` 1.7 and `m_city_towers_walk` 2.1 (the average card: 2.4). Today's model adds for those who picked the interest and takes nothing from those who did not.

## 3. A card's own general appeal, and travellers like this one

Neither is a tag. The first is the mean rating every other traveller gives the card; the second, the mean of the four other travellers in the same scenario (the panel's own grouping: an upper bound on what "people like you" could find, since real groups are not given). Each is one more column beside today's, with shrinkage at strength 20.

| Columns | Left-out R² (median) |
|---|---|
| Today's 16 | 0.376 |
| + what everyone else rates the card | 0.453 |
| + what the travellers of the other scenarios rate it (none of their own) | 0.451 |
| + what everyone else rates it, and also what the four others like them rate it | 0.532 |
| Today's 16 and the two hand-made columns of 2b | 0.416 |
| + what everyone else rates the card | 0.465 |

The left-out card's own rating by the other travellers is used: that is the point (a card's appeal is learned from other people's ratings of that card), and it is why no tag can stand in for it.

**This is an upper bound.** The column is a noise-free mean from 159 raters who rated every card, all written by one language model, so they share its view of each place. Real ratings of a card will be few and uneven, and real people may agree less; an effect learned from them recovers less than this. The third row shows the gain is not the four near-copies in the traveller's own scenario.

### The cards everyone rates above or below what their tags say

The mean left-out error over the 160 travellers (their rating minus the fit on today's columns, strength 20); the mean hidden rating of a card runs from 1.24 to 3.09.

| Rated higher than the tags say | by | Rated lower than the tags say | by |
|---|---|---|---|
| a_kings_cross_canal | +0.46 | m_young_va | -0.99 |
| m_soane_museum | +0.41 | m_diana_playground | -0.81 |
| m_waterloo_bridge_sunset | +0.38 | m_canary_wharf_towers | -0.61 |
| m_padella_borough | +0.34 | a_west_end_outdoor_dining | -0.52 |
| m_park_break_holland_kyoto | +0.32 | m_open_kitchen_steakhouse | -0.50 |
| m_dishoom_covent_garden | +0.31 | m_burlington_arcade | -0.43 |
| m_greenwich_wolfe_view | +0.30 | m_national_portrait_gallery | -0.30 |
| m_uber_boat_west_day | +0.30 | m_city_towers_walk | -0.25 |

## 4. The planned cards that the travellers given them rate lowest

The development planner's stored run (`b23-panel-base.json.gz`, commit 6d90144); cards given to 5 or more travellers.

| Card | Travellers given it | Their mean hidden rating | Fine or worse | Its mean rating over all travellers | Of them, parties with a child (ages) |
|---|---|---|---|---|---|
| m_canary_wharf_towers | 7 | 1.14 | 7 | 1.96 | 0 |
| m_young_va | 5 | 1.20 | 5 | 1.24 | 1 (13, 16) |
| m_dr_johnsons_house | 12 | 1.67 | 10 | 2.11 | 1 (13, 16) |
| m_burlington_arcade | 35 | 1.91 | 25 | 2.04 | 8 (9, 12; 9, 12; 4, 7; 4, 7; 4, 7; 4, 7; 13, 16; 13, 16) |
| m_park_break_embankment | 31 | 2.23 | 22 | 2.35 | 4 (9, 12; 9, 12; 4, 7; 13, 16) |
| m_hunterian_museum | 84 | 2.27 | 53 | 2.16 | 7 (9, 12; 9, 12; 4, 7; 4, 7; 4, 7; 13, 16; 13, 16) |
