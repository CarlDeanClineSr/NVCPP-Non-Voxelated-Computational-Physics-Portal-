# Which rule changed the results?

All rows use the same 432 injected fields and 1,512 controls. Only the two decision rules change. A control with a moving source that vanishes in C tests persistence.

| A+B rule | C rule | Recovered | Gained vs V1 | Lost vs V1 | False calls |
|---|---|---:|---:|---:|---:|
| V1 | One | 217 | 0 | 0 | 10 |
| V2 | One | 261 | 44 | 0 | 12 |
| V1 | Both | 216 | 0 | 1 | 3 |
| V2 | Both | 259 | 43 | 1 | 3 |

## Every full V2 loss and control error

The table includes all missed V1 recoveries and all control calls by either method, including the width replays. Gains compare the same A+B prediction against two benchmarks on exposure C.

| Field | Mode | Group | V1 call | V2 call | V1 reference | C vs single | C vs fixed |
|---|---|---|---:|---:|---|---:|---:|
| 233 | exact | vanished | 1 | 0 | fixed | -6.40 | 11.98 |
| 233 | wide | vanished | 1 | 0 | fixed | -3.22 | 12.70 |
| 269 | free | vanished | 1 | 1 | fixed | 16.54 | 11.83 |
| 312 | free | transient_B | 1 | 1 | single | 13.04 | 29.98 |
| 447 | free | transient_B | 1 | 1 | single | 12.54 | 14.75 |
| 502 | narrow | transient_C | 0 | 1 | fixed | 98.02 | 47.48 |
| 519 | exact | transient_B | 1 | 0 | fixed | 6.45 | 13.91 |
| 521 | exact | vanished | 1 | 0 | fixed | -3.24 | 13.10 |
| 521 | wide | vanished | 1 | 0 | fixed | -5.84 | 10.04 |
| 603 | free | sky | 1 | 0 | fixed | 6.25 | 11.86 |
| 827 | free | vanished | 1 | 0 | fixed | -10.32 | 17.45 |
| 1032 | narrow | transient_B | 0 | 1 | fixed | 23.64 | 10.84 |
| 1253 | narrow | single | 0 | 1 | fixed | 36.03 | 38.39 |
| 1535 | free | transient_A | 1 | 0 | fixed | -97.35 | 14.24 |
| 1545 | free | transient_B | 1 | 0 | fixed | -50.34 | 32.93 |
| 1545 | exact | transient_B | 1 | 0 | fixed | -47.95 | 30.48 |
| 1545 | wide | transient_B | 1 | 0 | fixed | -50.45 | 32.83 |
| 1545 | narrow | transient_B | 1 | 0 | fixed | -45.54 | 27.12 |
| 1553 | free | transient_A | 1 | 0 | fixed | -55.47 | 10.93 |
| 1553 | exact | transient_A | 1 | 0 | fixed | -55.01 | 10.93 |
| 1553 | wide | transient_A | 1 | 0 | fixed | -54.12 | 12.28 |
| 1580 | free | transient_A | 1 | 0 | fixed | -138.13 | 41.89 |
| 1734 | free | transient_B | 1 | 0 | fixed | -25.80 | 30.03 |
| 1734 | exact | transient_B | 1 | 0 | fixed | -33.04 | 24.71 |
| 1734 | wide | transient_B | 1 | 0 | fixed | -33.36 | 26.77 |
| 1734 | narrow | transient_B | 1 | 0 | fixed | -32.30 | 21.98 |
| 1761 | free | transient_B | 1 | 0 | fixed | -50.92 | 41.64 |
