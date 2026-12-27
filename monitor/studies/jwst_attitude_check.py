"""Offline, fixed-exposure JWST pointing consistency check. Python 3.9+, no packages.

Run python jwst_attitude_check.py to print the report. Use --verify to also
check a saved report. All 45 responses are in jwst_attitude_data, with the
public GET URLs, byte ranges and SHA-256 digests in manifest.json. No science
pixels are needed. The method follows JWST pipeline 3.0.0 TRACK_TR_202111,
JWST-STScI-003222 rev C and the PRDOPSSOC-075 FGS apertures. This is a
bounded replay for one fixed observation and a rejected slew calibration.
"""
import csv
import hashlib
import io
import json
import math
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from math import asin, atan2, cos, degrees, radians, sin, sqrt, tau
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "jwst_attitude_data"
MANIFEST_SHA = "259f352fe0ddec3908234f1d2bcb086037f93a779a8d1fbb0d516152bee643bf"
FIXED = "jw12537026001_05101_00006_nrcalong_cal.fits"
SLEW = "jw12554032001_01202_00001_nrs2_rate.fits"
QUAT = ["SA_ZATTEST" + i for i in "1234"]
MATRIX = ["SA_ZRFGS2J" + i + j for i in "123" for j in "123"]
FSM = ["SA_ZADUCMDX", "SA_ZADUCMDY"]
CMD = ["SA_ZFGGSCMDX", "SA_ZFGGSCMDY"]
MEAS = ["SA_ZFGGSPOSX", "SA_ZFGGSPOSY", "SA_ZFGDETID"]
ARC = radians(1 / 3600)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_data():
    raw = (DATA / "manifest.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == MANIFEST_SHA, "Unexpected manifest")
    sources = json.loads(raw)["sources"]
    data = {}
    for name, item in sources.items():
        content = (DATA / name).read_bytes()
        require(len(content) == item["bytes"] and hashlib.sha256(content).hexdigest()
                == item["sha256"], "Input changed: " + name)
        data[name] = content
    return sources, data


def header(raw):
    """Read the two complete FITS header blocks for these two named products."""
    h, offset = {}, 0
    for first in ("SIMPLE", "XTENSION"):
        require(raw[offset:offset + 8].decode().strip() == first, "Bad FITS block")
        while True:
            card = raw[offset:offset + 80].decode("ascii")
            offset += 80
            require(len(card) == 80, "Truncated FITS card")
            key = card[:8].strip()
            if key == "END":
                offset = (offset + 2879) // 2880 * 2880
                break
            if card[8:10] != "= ":
                continue
            value = card[10:].strip()
            if value.startswith("'"):
                value = value.split("'")[1].strip()
            else:
                value = value.split("/")[0].strip()
                if value not in ("T", "F"):
                    value = float(value)
                    require(math.isfinite(value), "Nonfinite FITS value")
            h[key] = value
    require(offset == len(raw) and h["EXTNAME"] == "SCI", "Expected primary + SCI headers only")
    return h


def telemetry(data, start, end):
    t = lambda x: x.strftime("%Y%m%dT%H%M%S")
    suffix = "_" + t(start) + "_" + t(end + timedelta(seconds=1)) + ".csv"
    result = {}
    for group in (QUAT, MATRIX, FSM, CMD, MEAS):
        stamps = None
        for key in group:
            rows = csv.DictReader(io.StringIO(data[key + suffix].decode("ascii")))
            pairs = [(datetime.fromisoformat(r["theTime"]), float(r["euvalue"])) for r in rows]
            points = [(time, v) for time, v in pairs if start <= time <= end]
            require(len(points) >= 2, "Missing telemetry in exposure: " + key)
            ts, values = zip(*points)
            require(all(math.isfinite(v) for v in values), "Nonfinite telemetry: " + key)
            require(all(a < b for a, b in zip(ts, ts[1:])), "Unordered timestamps")
            require(stamps is None or ts == stamps, "Misaligned channels: " + key)
            stamps = ts
            if key == "SA_ZFGDETID":
                require(len(set(values)) == 1 and values[0] in (1, 2), "Invalid or varying FGS ID")
            # Pipeline excludes exact zeros only for the 13 required channels.
            use = [x for x in values if x != 0] if key in QUAT + MATRIX else values
            require(use, "No usable values: " + key)
            result[key] = dict(samples=len(values), used=len(use), zeros=values.count(0),
                               mean=math.fsum(use) / len(use),
                               first=ts[0].isoformat() + "Z", last=ts[-1].isoformat() + "Z")
    return result


def dot(a, b):
    return math.fsum(i * j for i, j in zip(a, b))


def tr(m):
    return list(zip(*m))


def mv(m, v):
    return [dot(row, v) for row in m]


def mm(a, b):
    return [[dot(row, col) for col in tr(b)] for row in a]


def skew(x, y, z):
    return [[0, -z, y], [z, 0, -x], [-y, x, 0]]


def poly(k, a, b, elementwise=False):
    k2 = [[v*v for v in row] for row in k] if elementwise else mm(k, k)
    return [[(i == j) + a*k[i][j] + b*k2[i][j] for j in range(3)] for i in range(3)]


def triad(ra, dec, pa=0):
    forward = [cos(ra)*cos(dec), sin(ra)*cos(dec), sin(dec)]
    east = [-sin(ra), cos(ra), 0]
    north = mv(skew(*forward), east)
    return [forward, [cos(pa)*x - sin(pa)*y for x, y in zip(east, north)],
            [sin(pa)*x + cos(pa)*y for x, y in zip(east, north)]]


def angles(v):
    return atan2(v[1], v[0]) % tau, asin(v[2])


def sky(m):
    ra, dec = angles(m[0])
    v3 = triad(*angles(m[2]))[0]
    _, east, north = triad(ra, dec)
    return [degrees(ra), degrees(dec), degrees(atan2(dot(v3, east), dot(v3, north)) % tau)]


def solve(h, channels, siaf):
    """Inputs exclude the reference RA_V1, DEC_V1, PA_V3 and GS_V3_PA values."""
    get = lambda keys: [channels[k]["mean"] for k in keys]
    q = get(QUAT)
    require(abs(dot(q, q) - 1) < 1e-5, "Unstable quaternion average")
    eci_j = poly(skew(*q[:3]), -2*q[3], 2)  # scalar last, ECI J2000 to J
    j_fgs1 = tr([get(MATRIX[i:i+3]) for i in (0, 3, 6)])
    x, y = (a*ARC for a in get(CMD))  # commands always refer to FGS1
    mx = [[cos(x), 0, sin(x)], [0, 1, 0], [-sin(x), 0, cos(x)]]
    my = [[1, 0, 0], [0, cos(y), sin(y)], [0, -sin(y), cos(y)]]
    ics = mm(tr(mm(my, mx)), mm(j_fgs1, eci_j))
    # Remove aberration using the FITS barycentric velocity in km/s.
    u = ics[2]
    beta = [-h["JWST_D" + k] / 299792.458 for k in "XYZ"]
    g, ub = sqrt(1 - dot(beta, beta)), dot(u, beta)
    true = [(g*a + b*(1 + ub/(1+g))) / (1+ub) for a, b in zip(u, beta)]
    cross = mv(skew(0, 0, 1), mv(ics, true))
    s = sqrt(dot(cross, cross))
    require(0 < s < 1, "Undefined aberration correction")
    # Reproduce calc_gs2gsapp's elementwise second-order term in pipeline 3.0.0.
    app = poly(skew(*(v/s for v in cross)), -s, 2*sin(asin(s)/2)**2, elementwise=True)
    gs = mm(app, ics)
    gs_pa = sky([gs[2], gs[0], gs[1]])[2] - siaf[1][2]
    x, y, detector = get(MEAS)
    x, y = x*ARC, y*ARC
    v2, v3, angle, parity = siaf[int(detector)]
    v = mv(tr(triad(v2*ARC, v3*ARC, radians(angle))), [sqrt(1-x*x-y*y), parity*x, y])
    w = triad(radians(h["GS_RA"]), radians(h["GS_DEC"]), radians(gs_pa))
    return sky(mm(tr(triad(*angles(v))), w))


def evaluate(name, sources, data, siaf):
    meta = sources[name + ".hdr"]
    h = header(data[name + ".hdr"])
    rows = json.loads(data[name + ".archive.json"])["data"]
    require(len(rows) == 1 and h["FILENAME"] == name, "Wrong exposure")
    expected = f"bytes 0-{meta['bytes'] - 1}/{rows[0]['fileSize']}"
    require(meta["content_range"] == expected and meta["http_status"] == 206, "Wrong FITS range")
    for k in "FILENAME VISITYPE EXPSTART EXPEND PRD_VER CAL_VER ENGQLPTG GS_RA GS_DEC".split():
        require(rows[0][k.lower()] == h[k], "Metadata mismatch: " + k)
    required = dict(TELESCOP="JWST", TIMESYS="UTC", PRD_VER="PRDOPSSOC-075",
                    CAL_VER="3.0.0", PCS_MODE="FINEGUIDE", ENGQLPTG="CALCULATED_TRACK_TR_202111")
    for k, value in required.items():
        require(h[k] == value, "Unsupported convention: " + k)
    start, end = [datetime(1858, 11, 17) + timedelta(days=h[k]) for k in ("EXPSTART", "EXPEND")]
    channels = telemetry(data, start, end)
    fields = "INSTRUME APERNAME EXP_TYPE VISITYPE TARGPROP EXPSTART EXPEND".split()
    report = dict(filename=name, start_utc=start.isoformat(timespec="milliseconds") + "Z",
                  end_utc=end.isoformat(timespec="milliseconds") + "Z",
                  header={k:h[k] for k in list(required) + fields},
                  header_range=meta["content_range"], header_sha256=meta["sha256"],
                  telemetry=channels)
    reasons = []
    if h["VISITYPE"] != "PRIME_TARGETED_FIXED" or h["EXP_TYPE"] != "NRC_IMAGE":
        reasons.append("Outside the fixed-target NIRCam pilot: " + h["VISITYPE"])
    if any(channels[k]["zeros"] == channels[k]["samples"] for k in MEAS[:2]):
        reasons.append("Missing guide-star position signal (all zero)")
    if reasons:
        return dict(report, status="EXCLUDED", reasons=reasons)
    inputs = {k:h[k] for k in "GS_RA GS_DEC JWST_DX JWST_DY JWST_DZ".split()}
    result = solve(inputs, channels, siaf)
    keys = ["RA_V1", "DEC_V1", "PA_V3"]
    ref = [h[k] for k in keys]
    dra, ddec, dpa = [radians(a-b) for a, b in zip(result, ref)]
    hav = sin(ddec/2)**2 + cos(radians(result[1]))*cos(radians(ref[1]))*sin(dra/2)**2
    sep, angle = 2*asin(sqrt(hav))/ARC, math.remainder(dpa, tau)/ARC
    status = "CONSISTENT" if max(sep, abs(angle)) < 0.01 else "MISMATCH"
    return dict(report, status=status, inputs=inputs, reconstructed_deg=dict(zip(keys, result)),
                fits_deg=dict(zip(keys, ref)), separation_arcsec=sep, delta_pa_arcsec=angle)


def main():
    sources, data = read_data()
    root = ET.fromstring(data["FGS_SIAF.xml"])
    siaf = {}
    for i in (1, 2):
        records = root.findall(f"./SiafEntry[AperName='FGS{i}_FULL_OSS']")
        require(len(records) == 1, "Missing or ambiguous FGS geometry")
        siaf[i] = [float(records[0].findtext(k)) for k in ("V2Ref","V3Ref","V3IdlYAngle","VIdlParity")]
    results = [evaluate(name, sources, data, siaf) for name in (FIXED, SLEW)]
    report = dict(method="JWST 3.0.0 TRACK_TR_202111, PRDOPSSOC-075",
                  scope="Exposure-average consistency with FITS pointing derived from the same engineering data. No external accuracy or instantaneous pointing is established.",
                  frame="ECI J2000 to telescope V1 RA and Dec, V3 position angle east of north at V1. All angles in degrees unless specified.",
                  gate="Both absolute differences must be below 0.01 arcsec for this software replay. This is a local numerical test threshold.",
                  fsm="SA_ZADUCMDX/Y are audited. The TRACK_TR_202111 transform does not add an FSM rotation.",
                  manifest_sha256=MANIFEST_SHA, exposures=results)
    require(results[0]["status"] == "CONSISTENT" and results[1]["status"] == "EXCLUDED",
            "Unexpected replay result: " + str([r["status"] for r in results]))
    if sys.argv[1:] == ["--verify"]:
        saved = json.loads((ROOT / "jwst_attitude_report.json").read_bytes())
        def compare(a, b):
            if isinstance(a, dict):
                return a.keys() == b.keys() and all(compare(v,b[k]) for k,v in a.items())
            if isinstance(a, list):
                return len(a) == len(b) and all(compare(x,y) for x,y in zip(a,b))
            return math.isclose(a,b,rel_tol=1e-13,abs_tol=1e-8) if isinstance(a,float) else a == b
        require(compare(report, saved), "Report changed")
        print("Verified 45 source hashes, one fixed-target replay and one excluded slew.")
    else:
        require(not sys.argv[1:], "Usage: python jwst_attitude_check.py [--verify]")
        print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
