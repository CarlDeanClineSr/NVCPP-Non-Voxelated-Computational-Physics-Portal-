"""Exploratory source separation on synthetic arrays; no flight-data inference."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re

import numpy as np

from observatory.roman.synthetic_fixture import generate_fixture, load_fixture
from observatory.roman.truth_benchmark import detection_catalog, match_detections

SEEDS = (20260830, 2026121001, 2026121002, 2026121003)
SETTINGS = dict(psf_sigma=1.35, threshold=8.0, max_sources=64)
QUERY = dict(program=1018, optical_element="F146", detector="WFI01", limit=10,
             select_cols=["fileSetName", "detector", "productLevel", "dataset_category",
                          "optical_element", "program", "exposure_start_time",
                          "instrument_name", "s_region"])


def separate(science, dq, psf_sigma=1.35, threshold=8.0, max_sources=64):
    """Fixed Gaussian residual pursuit. No truth positions or source count as input."""
    if science.ndim != 2 or dq.shape != science.shape:
        raise ValueError("SCI and DQ shapes must match")
    if not 0 < psf_sigma <= 5 or threshold <= 0 or not 1 <= max_sources <= 64:
        raise ValueError("invalid separation settings")
    good = (dq == 0) & np.isfinite(science)
    if not good.any():
        raise ValueError("no usable pixels")
    b = float(np.median(science[good]))
    n = 1.4826 * float(np.median(np.abs(science[good] - b)))
    if not np.isfinite(n) or n <= 0:
        raise ValueError("invalid background noise")
    residual = np.where(good, science - b, 0.0)
    radius = int(np.ceil(4 * psf_sigma))
    yy, xx = np.mgrid[-radius:radius+1, -radius:radius+1]
    k = np.exp(-(xx**2 + yy**2) / (2 * psf_sigma**2))
    k /= k.sum()

    def corr(a, kernel):
        out = np.zeros_like(a, dtype=float)
        p = np.pad(a, radius)
        for i, j in np.ndindex(kernel.shape):
            out += kernel[i,j] * p[i:i+a.shape[0], j:j+a.shape[1]]
        return out

    norm = corr(good.astype(float), k*k)
    eligible = norm >= .75 * np.sum(k*k)
    detections = []
    stop = "SOURCE_CAP"
    for _ in range(max_sources):
        snr = np.divide(corr(residual, k), n*np.sqrt(norm),
                        out=np.zeros_like(residual), where=eligible)
        y, x = np.unravel_index(np.argmax(snr), snr.shape)
        if snr[y,x] < threshold:
            stop = "BELOW_THRESHOLD"
            break
        y0, y1 = max(0,y-radius), min(science.shape[0],y+radius+1)
        x0, x1 = max(0,x-radius), min(science.shape[1],x+radius+1)
        py, px = np.mgrid[y0:y1,x0:x1]
        g = good[y0:y1,x0:x1]
        z = residual[y0:y1,x0:x1]
        best = None
        for dy in (-.5,-.25,0,.25,.5):
            for dx in (-.5,-.25,0,.25,.5):
                model = np.exp(-((px-x-dx)**2+(py-y-dy)**2)/(2*psf_sigma**2))
                model /= 2*np.pi*psf_sigma**2
                denom = np.sum(model[g]**2)
                if denom <= 0:
                    continue
                amp = max(0., np.sum(model[g]*z[g])/denom)
                score = amp*amp*denom
                if best is None or score > best[0]:
                    best = (score,x+dx,y+dy,amp,model)
        if best is None:
            stop = "FIT_FAILED"
            break
        _, fx, fy, amp, model = best
        if any(np.hypot(fx-a["centroid_x_pixel"],fy-a["centroid_y_pixel"])<1.5
               for a in detections):
            stop = "NEAR_REPEAT"
            break
        detections.append(dict(detection_id=len(detections), centroid_x_pixel=float(fx),
                               centroid_y_pixel=float(fy), signal_sum_electrons=float(amp)))
        z[g] -= amp*model[g]
    return detections, stop


def score(truth, detections):
    matches, missing, unmatched = match_detections(truth, detections, match_radius_pixels=4.)
    distances = [x["distance_pixels"] for x in matches]
    return dict(injected=len(truth), detected=len(detections), matched=len(matches),
                completeness=len(matches)/len(truth) if truth else None,
                purity=len(matches)/len(detections) if detections else None,
                unmatched_source_ids=missing, unmatched_detection_ids=unmatched,
                median_error_pixels=float(np.median(distances)) if distances else None,
                rms_error_pixels=float(np.sqrt(np.mean(np.square(distances)))) if distances else None,
                matches=matches, detections=detections)


def benchmark(outdir, contract):
    config = json.loads(contract.read_text())["synthetic_fixture"]
    report = dict(method="fixed Gaussian residual pursuit", settings=SETTINGS,
                  use_limit="Exploratory synthetic comparison; all scenes share simplified PSF/noise.",
                  results=[])
    for seed in SEEDS:
        p = generate_fixture(config={**config, "seed":seed}, outdir=outdir/str(seed))
        science, _, dq = load_fixture(p.data_path)
        truth = json.loads(p.truth_path.read_text())["sources"]
        baseline, _, _ = detection_catalog(science, dq, detection_sigma=5., minimum_pixels=2)
        alternative, stop = separate(science, dq, **SETTINGS)
        report["results"].append(dict(seed=seed, array_sha256=p.metrics["array_sha256"],
            baseline=score(truth, baseline), alternative=score(truth, alternative), stop=stop))
    (outdir/"resolution_benchmark.json").write_text(json.dumps(report,indent=2)+"\n")
    return report


def footprint_query(region):
    """Use actual ICRS detector polygon; no unverified field-center crossmatch."""
    if not isinstance(region,str) or not region.upper().startswith("POLYGON ICRS "):
        raise ValueError("missing ICRS detector polygon")
    coords = [float(v) for v in region.split()[2:]]
    if len(coords)<6 or len(coords)%2 or len(coords)>40 or not np.isfinite(coords).all():
        raise ValueError("invalid polygon")
    if any(not 0<=v<360 for v in coords[::2]) or any(not -90<=v<=90 for v in coords[1::2]):
        raise ValueError("polygon outside coordinate range")
    if any(not 78<=v<=83 for v in coords[::2]) or any(not -72<=v<=-67 for v in coords[1::2]):
        raise ValueError("polygon outside bounded LMC target")
    polygon = ", ".join(format(v,".10f") for v in coords)
    return ("SELECT TOP 200 source_id, ref_epoch, ra, dec, ra_error, dec_error, "
            "parallax, parallax_error, pmra, pmdec, pmra_error, pmdec_error, "
            "phot_g_mean_mag, ruwe, ipd_frac_multi_peak "
            "FROM gaiadr4.gaia_source WHERE 1=CONTAINS(POINT('ICRS',ra,dec), "
            "POLYGON('ICRS',"+polygon+")) ORDER BY source_id")


def discover(outdir):
    """Metadata-only MAST request, save provider response and proposed Gaia ADQL."""
    from astroquery.mast import MastMissions
    from observatory.roman.collector import capture_responses
    records=[]
    report=dict(query=QUERY, responses=records, candidates=[], status="INCOMPLETE")
    try:
        responses=capture_responses(MastMissions(mission="roman_wfi").query_criteria_async(**QUERY),
                                    "mast_1018",outdir,records)
        for response in responses:
            rows=response.get("results")
            if not isinstance(rows,list):
                raise ValueError("unexpected result schema")
            for row in rows:
                if (str(row.get("program"))!="1018" or row.get("detector")!="WFI01"
                    or str(row.get("optical_element","")).upper()!="F146"
                    or row.get("dataset_category")!="detector"
                    or str(row.get("exposure_start_time",""))[:10] not in
                    ("2026-11-17","2026-11-29","2026-11-30")):
                    continue
                name=row.get("fileSetName","")
                if not re.fullmatch(r"r01018[A-Za-z0-9_]+_f146",name):
                    continue
                try:
                    adql=footprint_query(row.get("s_region"))
                except ValueError:
                    continue
                report["candidates"].append(dict(dataset=name, row=row, gaia_adql=adql))
        report["candidates"].sort(key=lambda x:x["dataset"])
        report["status"]="FOOTPRINT_CANDIDATES" if report["candidates"] else "NO_ELIGIBLE_FOOTPRINT"
        if report["candidates"]:
            (outdir/"gaia_candidate_query.adql").write_text(report["candidates"][0]["gaia_adql"]+"\n")
    except Exception as exc:
        report["error_type"]=type(exc).__name__
    (outdir/"discovery_manifest.json").write_text(json.dumps(report,indent=2)+"\n")
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("benchmark","discover"))
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--contract",type=Path,default=Path("config/roman_prelaunch.v1.json"))
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=False)
    if a.mode=="benchmark":
        r=benchmark(a.output,a.contract)
        for row in r["results"]:
            print(json.dumps(dict(seed=row["seed"], baseline={k:row["baseline"][k] for k in ("matched","detected","purity")},
                alternative={k:row["alternative"][k] for k in ("matched","detected","purity")},stop=row["stop"])))
    else:
        r=discover(a.output)
        print(json.dumps(dict(status=r["status"], candidates=len(r["candidates"]),error_type=r.get("error_type"))))
        if r["status"]!="FOOTPRINT_CANDIDATES":
            raise SystemExit(2)


if __name__=="__main__":
    main()
