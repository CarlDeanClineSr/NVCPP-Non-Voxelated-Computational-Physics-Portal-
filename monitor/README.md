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

## Follow one Webb visit

For LHS 1140 b, program 12498, observation 005, visit 1, run this from the repository root.

```sh
python monitor/serve.py --webb-visit 12498:5:1
```

Open http://127.0.0.1:8765. The pinned panel appears after the first collection. For a single snapshot use `python monitor/collect.py --webb-visit 12498:5:1`. Omit the option to skip this extra request. The server uses its usual interval of 15 minutes between collections. Browser refresh reads the local snapshot only.

The panel follows the [STScI visit report](https://www.stsci.edu/jwst-program-info/visits/?program=12498) by program, observation and visit, even when the times change. It displays US Central time and UTC. A warning appears when the last check is over 30 minutes old. Raw reports and request metadata stay in the existing evidence directory. The separate `webb_visit` field leaves ACROSS rows, counts and schedule comparisons unchanged. Those weekly plans can differ from the visit report.

- **Scheduled** gives the expected interval. The progress bar measures elapsed calendar time only. Reaching the end leaves execution unconfirmed. The billed Hours field never sets the interval.
- **Executed**, **Collecting** and **Archived** use reported execution times per the [STScI definitions](https://www.stsci.edu/jwst-program-info/visit-help/?program=12498). Confirm public availability separately in MAST.
- Other statuses, ambiguous records and failed lookups have no countdown. Follow the source link for details. A saved snapshot stays fixed until another collection succeeds.

## Archived measured attitude (opt in)
The pilot now retrieves public Roman `SCF_AC_SDR_QBJ_1..4` JSON and JWST `SA_ZATTEST1..4` CSV samples directly from MAST; no API token was required for the tested requests. To sample the latest conservative window (three hours behind the collection time):

```sh
python monitor/collect.py --attitude
# Or opt in when starting the local refresh service:
python monitor/serve.py --interval 900 --attitude
```

To repeat the Dec 27 validation with exactly two ten-second windows:

```sh
python monitor/collect.py --attitude-at 2026-12-26T12:00:00Z --attitude-at 2026-12-27T12:00:00Z
```

All four components must align at identical UTC timestamps inside the requested interval; reject invalid samples or quaternion norms more than 0.001 from unity. Adjacent, out-of-window archive samples are never substituted. The first-to-last and within-window relative rotation magnitudes use normalized sign-invariant quaternion chord distance. These are orientation changes in the archive's quaternion convention, **not absolute RA/Dec, boresight displacement, roll or a maneuver diagnosis**. Public retrieval can lag several hours; data availability is tested, never assumed. A missing or empty response is labeled unavailable.

Verified Dec 27 pilot: Roman 40 + 40 valid aligned samples; JWST 39 + 39. Absolute coordinate transforms and WCS cross-check are the next stage. Data are separate from scheduled targets.

## Data coverage
- NASA ACROSS public `/schedule` query for JWST, latest returned version per schedule name/fidelity/status, and instrument catalog. Not a live command/attitude feed. All older returned versions remain in raw acquisition evidence.
- Roman: STScI public **program 1400** time-tagged segment report; additional program numbers can be supplied individually with `--roman-program 1400 --roman-program 1410`. This is not mission-wide coverage. Timing is segment-level, not WFI exposure telemetry. Executed is a reported status, not independent verification. XMM-LSS is plotted at its published nominal survey center (not the telescope boresight); unknown coordinates stay null.
- JPL Horizons geometric Earth-centered ICRF state vectors for Sun (10), Sun–Earth-Moon barycenter L2 (32), Webb (-170), Roman (-211), sampled at the same UTC minute. Rotate vectors into a Sun–Earth frame: +X anti-Sun, +Z orbital normal, +Y right-handed; all km. Keep the source state vectors and basis. Distances are three-dimensional. The L2 reference is not the location of either telescope; spacecraft ephemerides may be predicted rather than reconstructed. No assumed pointing angle or measured roll.
- Observation overlap is a screening only, using coincident planned intervals and center separation <=2 degrees. This threshold is deliberately broad and not an instrument footprint or independent scientific observation. Scheduled target coordinates may be uncertain for moving targets; possible near-zero placeholders are left unknown.
- This is a pilot of schedules and positional ephemerides, **not** live attitude, safety telemetry, full all-program Roman coverage, nor archive/exposure-level confirmation. Archived quaternion sampling is optional; absolute boresight and roll still require verified convention transforms and science-product WCS.
- Source errors are recorded, not converted into assertions of inactivity. A source can be partial while successfully returning records. Collection continues on other feeds. Snapshots are bounded to a rolling 24-hour lookback (never before the baseline except records overlapping it) and 7-day lookahead, without downloading science images.

## Evidence
Every run produces `evidence/<UTC timestamp>/` containing original HTTP response bytes, source URL, timestamps, status, SHA-256, and normalized snapshot. Output is written atomically; compare successive snapshots by source, mission and stable visit/segment ID. Compare additions and missing records only in the time-window intersection and shared successful source scopes; changes at rolling-window edges or after source errors are not assumed to be cancellations. Change alerts indicate changes in published records, not unexplained spacecraft movements. Keep evidence outside Git (ignored by default), on Drive or local storage, and retain first baseline separately. No automatic data deletion.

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

