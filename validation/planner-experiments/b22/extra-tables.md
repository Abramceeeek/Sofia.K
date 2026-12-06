# Batch 22: the tables behind report-b22.md that the panel report does not draw

**SYNTHETIC PEOPLE, diagnostic only (m396).** Written by `brain/scripts/panel_b22_tables.py` from the stored runs (`data/b22-panel-<arm>.json.gz`). Intervals are the panel report's own cluster bootstrap (scenarios drawn with replacement), here over the scenarios of one day feel, so they are wide.

## 1. Each bar against `base`, by day feel

### Balanced (85 travellers)

| Measure | 0.50 | 0.57 | 0.65 | 0.75 | 0.85 |
|---|---|---|---|---|---|
| Mean rating of planned places | -0.006 (-0.056 to +0.044) | +0.002 (-0.047 to +0.050) | +0.036 (-0.016 to +0.088) | +0.052 (-0.011 to +0.109) | +0.059 (-0.019 to +0.133) |
| Great or better a day | -0.010 (-0.063 to +0.041) | -0.010 (-0.061 to +0.037) | -0.029 (-0.100 to +0.035) | -0.116 (-0.194 to -0.041) | -0.149 (-0.257 to -0.051) |
| Fine or worse a day | +0.086 (-0.024 to +0.210) | +0.053 (-0.061 to +0.176) | -0.073 (-0.192 to +0.049) | -0.261 (-0.394 to -0.125) | -0.388 (-0.531 to -0.249) |
| The day's best place | -0.006 (-0.082 to +0.051) | -0.002 (-0.078 to +0.053) | -0.012 (-0.088 to +0.047) | -0.033 (-0.118 to +0.037) | -0.055 (-0.147 to +0.024) |
| Places a day | +0.090 (+0.008 to +0.178) | +0.000 (-0.094 to +0.094) | -0.296 (-0.412 to -0.178) | -0.745 (-0.886 to -0.604) | -1.024 (-1.188 to -0.847) |
| Minutes left at the end of the day | +3.761 (-0.351 to +7.512) | +7.404 (+3.335 to +11.545) | +22.731 (+16.369 to +29.214) | +42.331 (+31.584 to +53.482) | +53.551 (+39.659 to +66.916) |
| Minutes travelled a day | +0.406 (-1.220 to +1.988) | -0.773 (-2.604 to +0.965) | -4.710 (-7.396 to -2.137) | -9.971 (-13.014 to -7.092) | -13.673 (-16.788 to -10.547) |

### Full (45 travellers)

| Measure | 0.50 | 0.57 | 0.65 | 0.75 | 0.85 |
|---|---|---|---|---|---|
| Mean rating of planned places | +0.058 (-0.003 to +0.111) | +0.069 (+0.001 to +0.127) | +0.076 (+0.010 to +0.135) | +0.108 (+0.052 to +0.164) | +0.121 (+0.076 to +0.166) |
| Great or better a day | +0.007 (-0.078 to +0.100) | -0.011 (-0.111 to +0.078) | -0.070 (-0.200 to +0.030) | -0.104 (-0.193 to -0.011) | -0.148 (-0.244 to -0.056) |
| Fine or worse a day | -0.170 (-0.341 to +0.019) | -0.222 (-0.400 to -0.022) | -0.326 (-0.504 to -0.111) | -0.607 (-0.848 to -0.352) | -0.733 (-0.956 to -0.511) |
| The day's best place | +0.033 (-0.078 to +0.156) | +0.019 (-0.078 to +0.115) | -0.037 (-0.111 to +0.033) | -0.063 (-0.133 to +0.000) | -0.104 (-0.178 to -0.026) |
| Places a day | -0.048 (-0.170 to +0.111) | -0.133 (-0.256 to +0.022) | -0.444 (-0.667 to -0.267) | -1.011 (-1.333 to -0.711) | -1.304 (-1.626 to -0.993) |
| Minutes left at the end of the day | +10.096 (+2.200 to +18.115) | +13.026 (+3.370 to +23.515) | +26.426 (+11.267 to +45.078) | +50.804 (+31.522 to +72.585) | +61.956 (+40.967 to +85.289) |
| Minutes travelled a day | -0.952 (-5.470 to +3.381) | -2.478 (-7.178 to +2.022) | -7.493 (-12.363 to -2.696) | -13.022 (-18.978 to -6.778) | -15.378 (-21.178 to -8.789) |

### The recommended setting as one arm (Balanced 0.65, Full 0.5), all 160 travellers

| Measure | `vc_mixed` minus `base` | `rec_vc_mixed` (with `loved_value`) minus `base` |
|---|---|---|
| Mean rating of planned places | +0.037 (+0.002 to +0.071) | +0.056 (+0.017 to +0.094) |
| Great or better a day | -0.009 (-0.055 to +0.034) | +0.048 (-0.019 to +0.119) |
| Fine or worse a day | -0.084 (-0.171 to +0.000) | -0.097 (-0.189 to -0.005) |
| The day's best place | +0.013 (-0.041 to +0.061) | +0.021 (-0.034 to +0.075) |
| Places a day | -0.171 (-0.259 to -0.085) | -0.145 (-0.232 to -0.058) |
| Minutes left at the end of the day | +13.501 (+7.157 to +19.508) | +11.859 (+5.533 to +17.933) |
| Minutes travelled a day | -2.535 (-4.623 to -0.506) | -2.139 (-4.107 to -0.228) |

## 2. The model's chance of Good against the hidden ratings

Every card each traveller's model scored (`base`; the model is the same in every `value_choice` arm). The chance is the one the bar is set in: the logistic of the rating scale times the appeal over the floor.

| The model's chance of Good | Traveller-cards | Mean chance | Good or better by the hidden rating | Great or better | Mean rating |
|---|---|---|---|---|---|
| under 0.5 | 3480 | 0.35 | 27% | 7% | 2.09 |
| 0.5 to 0.57 | 1372 | 0.54 | 39% | 10% | 2.35 |
| 0.57 to 0.65 | 2047 | 0.61 | 43% | 12% | 2.40 |
| 0.65 to 0.75 | 2775 | 0.70 | 50% | 17% | 2.56 |
| 0.75 to 0.85 | 1532 | 0.79 | 67% | 30% | 2.95 |
| 0.85 and over | 276 | 0.88 | 88% | 55% | 3.54 |
| all | 11482 | 0.58 | 43% | 15% | 2.44 |

## 3. The main places in the plans that are not in the plans at 0.85

Sets of main places over the whole trip, traveller by traveller (not a meal, a coffee, their own time or the seated rest). At 0.85 a fuller day is kept on 7 of 340 stretches, so its plans are close to the days as asked. The places counted here are the ones that differ from those plans: the extra places, and places swapped for others. No interval: a description.

| Arm | Main places not in the plans at 0.85 | Great or better | Fine or worse | Mean rating | Of them, under the arm's own bar by the model | Main places in both | Their mean rating |
|---|---|---|---|---|---|---|---|
| vc_075 | 103 | 18% | 48% | 2.70 | 36% | 1027 | 2.97 |
| vc_065 | 250 | 18% | 46% | 2.67 | 11% | 987 | 2.99 |
| vc_057 | 341 | 18% | 43% | 2.70 | 3% | 967 | 2.99 |
| vc_050 | 369 | 17% | 43% | 2.69 | 0% | 959 | 2.99 |
| base | 378 | 17% | 46% | 2.63 | 30% | 908 | 3.00 |
| *every main place in the plans at 0.85* | *1065* | *33%* | *34%* | *2.95* | | | |

The places under the bar are of three kinds: a place asked for that was swapped in, a place that took the seated rest's stop (both are places asked for, which may be under the bar), and an extra the count allowed. The solver's rule (m335) is a count: at most as many places under the bar as the number asked for, so a day with one place more holds at least one place over it, not necessarily the one that was added. `base` is measured against the 0.65 line it uses.

## 4. The seated rest (`m_rfh_foyers_rest`, the one card with the feeling word "Resting")

Hidden rating over all 160 travellers: mean 2.58; Great or better 17, Good 69, Fine or worse 74. The model's chance of Good for it: mean 0.68; 0.65 or more for 77% of travellers.

| Arm | Days it is planned on | Travellers given it | Their mean hidden rating of it | Days short of the places asked | of which it is in the day |
|---|---|---|---|---|---|
| base | 87 | 87 | 2.60 | 39 | 34 |
| vc_050 | 61 | 61 | 2.52 | 6 | 2 |
| vc_065 | 40 | 40 | 2.40 | 6 | 1 |
| vc_075 | 13 | 13 | 2.23 | 6 | 1 |
| vc_085 | 0 | 0 | – | 6 | 0 |
| lvl_vc | 37 | 37 | 2.43 | 0 | 0 |

## 5. Against `value_choice` at 0.65 directly

| Measure | `rec_vc` (with `loved_value`) | `lvl_vc` (with `level_free`) | `lvl_vc_top13` |
|---|---|---|---|
| Mean rating of planned places | +0.018 (-0.009 to +0.046) | +0.016 (-0.024 to +0.058) | +0.020 (-0.018 to +0.060) |
| Great or better a day | +0.060 (+0.003 to +0.128) | -0.017 (-0.093 to +0.057) | -0.014 (-0.092 to +0.059) |
| Fine or worse a day | -0.016 (-0.060 to +0.028) | +0.002 (-0.148 to +0.151) | -0.010 (-0.158 to +0.135) |
| The day's best place | +0.011 (-0.011 to +0.036) | -0.018 (-0.072 to +0.035) | -0.011 (-0.069 to +0.045) |
| Places a day | +0.029 (-0.002 to +0.065) | -0.122 (-0.333 to +0.091) | -0.124 (-0.328 to +0.085) |
| Minutes left at the end of the day | -1.120 (-3.856 to +1.506) | +6.803 (-2.456 to +15.765) | +7.435 (-1.223 to +15.615) |
| Minutes travelled a day | +0.416 (-0.335 to +1.250) | -2.208 (-4.506 to +0.053) | -2.143 (-4.292 to +0.042) |

`rec_vc`: on the mean rating of their places 14 travellers are higher, 137 the same and 9 lower (line 0.10).

`lvl_vc`: on the mean rating of their places 57 travellers are higher, 56 the same and 47 lower (line 0.10).

## 6. Days that end early, by the gate's own lines

m347's G2b: a Full day ends no more than 45 minutes early and a Balanced day no more than 90, from the last stop's end to the day's end. Counted day by day (the report's "minutes left" is a mean).

| Arm | Full days ending more than 45 min early | Balanced days ending more than 90 min early |
|---|---|---|
| base | 36 of 95 | 48 of 180 |
| vc_050 | 48 of 95 | 55 of 180 |
| vc_057 | 50 of 95 | 59 of 180 |
| vc_065 | 65 of 95 | 77 of 180 |
| vc_075 | 79 of 95 | 101 of 180 |
| vc_085 | 85 of 95 | 118 of 180 |
| vc_mixed | 48 of 95 | 77 of 180 |
| rec_vc | 65 of 95 | 71 of 180 |
| rec_vc_mixed | 47 of 95 | 71 of 180 |

## 7. Three counts the report quotes

- At 0.65, 25 stretches kept a later try, with more stops, that held exactly the places asked for: in 18 the first try had fallen short of them (a stop spent on the rest), in 7 the later try was worth more.
- `lvl_vc` and `vc_065` give 149 of 160 travellers a different plan (any stop or time).
- Planning time for the 160 travellers (three workers, 100 solutions a second; the sweep shared the machine with gate runs, so these are rough): `base` 214 s, `vc_050` 290 s, `vc_065` 281 s, `vc_075` 283 s, `vc_085` 303 s.
  With `value_choice` every try of a stretch is searched (without it the tries stop once no minutes are wrong), and a short stretch may be planned once more without the rest.
