# Observatory attitude study — 2026-12-27

One-off public-archive pilot, not a live alert or a command-intent detector.
The previous observatory-watch dashboard stays unchanged.

* Four 35-minute windows from 2026-12-26 and 27, 11:43–12:18 UTC.
  33,206 exact-time near-unit quaternion samples; no excluded timing intervals.
* Webb: 32.365° net rotation on Dec 26, consistent with archived visit
  10406:10:1 ending and 9969:3:1 starting. The visit report is not command telemetry.
  Dec 27 quiet comparison: net 0.0000364°.
* Roman: six screened events per window; all 12 in gaps between program 1400 WFI01
  exposures. This is consistent with routine survey motion, not an identification
  of the individual commands. The 0.01°/s, two-second gate is an exploratory
  selection, not an anomaly threshold or instrument specification.
* Separate exposure-level calculations: Roman (romancal 1.2.0, velocity
  aberration correction) three cases; Webb (JWST pipeline 3.0.0 TRACK_TR_202111,
  PRDOPSSOC-075) one fixed guided exposure. These checks reproduce archived
  pointing that may derive from the same engineering measurements, not independent
  astrometric accuracy. One Webb parallel-slew case was explicitly excluded
  because guide-star XY samples were all zero.
* No new science-pixel downloads, new recurring jobs, or workflow changes.

See `results_20261227.json` for numerical results and source references.
The separately preserved evidence ZIP contains original engineering responses,
retrieved visit reports, Roman metadata and FITS header ranges, exact checksums,
plus the code and a self-contained seven-chart HTML report.

## Run

From repository root (Python 3.9+; stdlib only):

```sh
cd monitor
python -m unittest discover -v
python -m unittest discover -s studies -v
python studies/attitude_motion.py --mission JWST --start 2026-12-26T11:43:00Z --duration 2100
```

The final command makes four bounded network requests; archived coverage and
availability may change. The default observatory-watch ten-second request is
unchanged; the study allows explicit requests up to 2700 seconds.

The evidence ZIP is structured so that the offline validation can be replayed
after extraction in a new directory. Follow the included REPLAY.md. The
JWST study script requires the matching jwst_attitude_data folder from that ZIP;
we intentionally do not commit raw telemetry in Git.

Future work: derive mission-specific empirical baselines on a larger sample;
time-align with visit status, attitude, exposure metadata, and planned revisions;
label a residual as unresolved only after these checks. No motive is inferred
from a timing difference, unclassified interval, or missing record.
