# NVCPP Observatory Watch — JWST + Roman
Prospective public-data monitoring beginning 2026-12-26 UTC. Independent of the Roman image collector, notebooks and existing Actions workflows.

## Start
Python 3.10+; standard library only. From the repository root:

```sh
python monitor/collect.py
python monitor/serve.py --no-collect
```

Open http://127.0.0.1:8765. For continued acquisition instead, use:

```sh
python monitor/serve.py --interval 900
```

This **opt-in**, local-only service collects at startup and subsequently after the chosen interval (minimum 300 seconds), while it remains running. The display checks `snapshot.json` every minute and its UTC clock/ticker updates locally. Ctrl+C stops the service. No GitHub Actions, cloud jobs, tokens, subscriptions or data-product downloads are required. The server exposes only the dashboard and normalized snapshot, never raw evidence files. For Colab, clone/download this branch, run `collect.py` manually, and use the notebook's local HTTP port-display facility or download/open the generated JSON in the dashboard. Colab lifetimes limit unattended service.

## Data coverage
- NASA ACROSS public `/schedule` query for JWST, latest returned version per schedule name/fidelity/status, and instrument catalog. Not a live command/attitude feed. All older returned versions remain in raw acquisition evidence.
- Roman: STScI public **program 1400** time-tagged segment report; additional program numbers can be supplied individually with `--roman-program 1400 --roman-program 1410`. This is not mission-wide coverage. Timing is segment-level, not WFI exposure telemetry. Executed is a reported status, not independent verification. XMM-LSS is plotted at its published nominal survey center (not the telescope boresight); unknown coordinates stay null.
- JPL Horizons geometric Earth-centered ICRF state vectors for Sun (10), Sun–Earth-Moon barycenter L2 (32), Webb (-170), Roman (-211), sampled at the same UTC minute. Rotate vectors into a Sun–Earth frame: +X anti-Sun, +Z orbital normal, +Y right-handed; all km. Keep the source state vectors and basis. Distances are three-dimensional. The L2 reference is not the location of either telescope; spacecraft ephemerides may be predicted rather than reconstructed. No assumed pointing angle or measured roll.
- Observation overlap is a screening only, using coincident planned intervals and center separation <=2 degrees. This threshold is deliberately broad and not an instrument footprint or independent scientific observation. Scheduled target coordinates may be uncertain for moving targets; possible near-zero placeholders are left unknown.
- This is a pilot of schedules and positional ephemerides, **not** live attitude, safety telemetry, full all-program Roman coverage, nor archive/exposure-level confirmation. Next stage: MAST EDP quaternions for JWST and Roman, documented conventions and time alignment, and actual WCS/MAST metadata.
- Source errors are recorded, not converted into assertions of inactivity. A source can be partial while successfully returning records. Collection continues on other feeds. Snapshots are bounded to a rolling 24-hour lookback (never before the baseline except records overlapping it) and 7-day lookahead, without downloading science images.

## Evidence
Every run produces `evidence/<UTC timestamp>/` containing original HTTP response bytes, source URL, timestamps, status, SHA-256, and normalized snapshot. Output is written atomically; compare successive snapshots by source, mission and stable visit/segment ID. Change alerts indicate changes in published records, not unexplained spacecraft movements. Keep evidence outside Git (ignored by default), on Drive or local storage, and retain first baseline separately. No automatic data deletion.

## Public sources
- [NASA ACROSS API](https://science.data.nasa.gov/across/api/v1/docs)
- [JWST official schedules](https://www.stsci.edu/jwst/science-execution/observing-schedules)
- [Roman program 1400](https://www.stsci.edu/roman-program-info/segments/?program=1400)
- [Roman survey field coordinates](https://roman-docs.stsci.edu/roman-community-defined-surveys/high-latitude-wide-area-survey)
- [JPL Horizons API](https://ssd-api.jpl.nasa.gov/doc/horizons.html)
- [MAST engineering data API](https://mast.stsci.edu/edp/docs/)

## Tests
```sh
cd monitor
python -m unittest -v test_monitor
```
