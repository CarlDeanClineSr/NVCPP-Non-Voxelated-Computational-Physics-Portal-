# Joint fitting on fresh synthetic fields

V1 recovered **217/432** companions and V2 recovered **259/432** (+9.7 percentage points). V1 made **10/1512** false calls and V2 made **3/1512**. The primary comparison uses one free optical fit per field.

## Confirmed companions within one pixel

| Truth | Fields | V1 | V2 | Both | V2 only | V1 only | Neither |
|---|---:|---:|---:|---:|---:|---:|---:|
| sky | 216 | 116 | 135 | 115 | 20 | 1 | 80 |
| mixed | 216 | 101 | 124 | 101 | 23 | 0 | 92 |
| Total | 432 | 217 | 259 | 216 | 43 | 1 | 172 |

Misses include abstentions and confirmed calls outside one pixel. V1 had 0 such off-target calls and V2 had 0.

## False companions on controls

| Truth | Fields | V1 | V2 | Both | V2 only | V1 only | Neither |
|---|---:|---:|---:|---:|---:|---:|---:|
| single | 216 | 0 | 0 | 0 | 0 | 0 | 216 |
| fixed | 216 | 0 | 0 | 0 | 0 | 0 | 216 |
| blank | 216 | 0 | 0 | 0 | 0 | 0 | 216 |
| transient_A | 216 | 3 | 0 | 0 | 0 | 3 | 213 |
| transient_B | 216 | 5 | 2 | 2 | 0 | 3 | 211 |
| transient_C | 216 | 0 | 0 | 0 | 0 | 0 | 216 |
| vanished | 216 | 2 | 1 | 1 | 0 | 1 | 214 |
| Total | 1512 | 10 | 3 | 3 | 0 | 7 | 1502 |

Any confirmed companion on these controls counts as false. The vanished group challenges whether a source seen in A and B persists in C.

**V1 recoveries lost by V2** — 603.

**New V2 false calls** — none.

## How exposure C changed the proposals

| Truth | V1 proposed | V1 vetoed | V2 proposed | Single failed only | Fixed failed only | Both failed | V2 passed |
|---|---:|---:|---:|---:|---:|---:|---:|
| Injected | 227 | 10 | 274 | 3 | 2 | 10 | 259 |
| Controls | 186 | 176 | 220 | 9 | 1 | 207 | 3 |

The last four columns partition the V2 proposals. Each gain must exceed 10. Both comparisons use the same C pixels and are statistically dependent.

## A+B evidence for a persistent fixed artifact

| Truth | Yes | No | Uncertain |
|---|---:|---:|---:|
| sky | 0 | 158 | 58 |
| mixed | 131 | 22 | 63 |
| fixed | 138 | 22 | 56 |
| single | 0 | 200 | 16 |

These A+B labels describe the four steady, nonblank source types. An uncertain artifact label can coexist with a confirmed companion.

## Recovery by injected conditions

| Factor | Level | Fields | V1 hits | V2 hits | Gained | Lost |
|---|---:|---:|---:|---:|---:|---:|
| ratio | 3 | 144 | 111 | 129 | 18 | 0 |
| ratio | 8 | 144 | 69 | 83 | 14 | 0 |
| ratio | 12 | 144 | 37 | 47 | 11 | 1 |
| gap | 3 | 144 | 45 | 57 | 13 | 1 |
| gap | 5 | 144 | 76 | 88 | 12 | 0 |
| gap | 8 | 144 | 96 | 114 | 18 | 0 |
| angle | 10 | 144 | 53 | 61 | 8 | 0 |
| angle | 20 | 144 | 71 | 88 | 17 | 0 |
| angle | 40 | 144 | 93 | 110 | 18 | 1 |
| noise | 6 | 216 | 111 | 134 | 23 | 0 |
| noise | 12 | 216 | 106 | 125 | 20 | 1 |
| flux | 4000 | 216 | 84 | 102 | 18 | 0 |
| flux | 8000 | 216 | 133 | 157 | 25 | 1 |
| beta | 1.9 | 216 | 87 | 116 | 30 | 1 |
| beta | 3.0 | 216 | 130 | 143 | 13 | 0 |

These are marginal counts. Each field contributes to several rows.

## Optical width sensitivity on matched fields

| Mode | Injected | V1 hits | V2 hits | Controls | V1 false | V2 false |
|---|---:|---:|---:|---:|---:|---:|
| free | 108 | 59 | 67 | 378 | 3 | 0 |
| exact | 108 | 55 | 68 | 378 | 6 | 0 |
| wide | 108 | 56 | 65 | 378 | 5 | 0 |
| narrow | 108 | 55 | 70 | 378 | 2 | 3 |

All four rows reuse the same subset. Exact refers to injected width and ellipse. The fitted wing profile may still differ. These replays add no independent fields.

## Scope

The counts describe this synthetic grid. Sparse errors cannot certify a false-positive rate. Any subsequent tuning needs fresh checks. This comparison cannot establish flight sensitivity or performance on the reserved study.
