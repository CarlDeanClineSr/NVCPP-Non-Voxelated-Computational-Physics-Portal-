#!/usr/bin/env python3
"""Roman romancal 1.2.0 exposure-level V1/PA reconstruction pilot.

Reimplements the documented vector transformations; cross-checks the archive's
CALCULATED metadata, which may use the same telemetry. Not external astrometric
accuracy, nor an instantaneous absolute pointing estimator.
"""
from __future__ import annotations
import argparse,json,math,sys
from pathlib import Path
from statistics import fmean
MONITOR=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(MONITOR))
from attitude import scalar_series,utc,NORM_TOL
from collect import cross,dot,norm,unit

ROMANCAL_WCS="https://raw.githubusercontent.com/spacetelescope/romancal/1.2.0/romancal/orientation/_wcs.py"
ROMANCAL_POINTING="https://raw.githubusercontent.com/spacetelescope/romancal/1.2.0/romancal/orientation/_pointing.py"
C=299792.458

def rotate(q,v):
    """Active rotation, vector first / scalar last. q must be near unit."""
    n=norm(q)
    if not math.isfinite(n) or abs(n-1)>NORM_TOL:raise ValueError("nonunit rotation quaternion")
    u=[x/n for x in q[:3]];w=q[3]/n
    uv=cross(u,v);uuv=cross(u,uv)
    return [a+2*w*b+2*c for a,b,c in zip(v,uv,uuv)]

def deaberrate(vec,velocity):
    """Inverse special-relativistic aberration; velocity ICRS/BCRS in km/s."""
    beta=[-x/C for x in velocity];b2=dot(beta,beta)
    if not math.isfinite(b2) or b2>=1:raise ValueError("invalid spacecraft velocity")
    u=unit(vec)
    if b2==0:return u
    d=dot(u,beta);k=math.sqrt(1-b2)
    # (1-k)/b2 == 1/(1+k), stable at small v/c.
    return unit([(k*x+y*(1+d/(1+k)))/(1+d) for x,y in zip(u,beta)])

def sky(v):
    x,y,z=unit(v)
    return math.degrees(math.atan2(y,x))%360, math.degrees(math.atan2(z,math.hypot(x,y)))

def pa(v,t):
    a,d=map(math.radians,sky(v))
    east=[-math.sin(a),math.cos(a),0]
    north=[-math.cos(a)*math.sin(d),-math.sin(a)*math.sin(d),math.cos(d)]
    return math.degrees(math.atan2(dot(t,east),dot(t,north)))%360

def solve(q,velocity):
    v1=rotate(q,[1,0,0]);v3=rotate(q,[0,0,1])
    step=math.radians(1/3600)
    neighbour=[math.cos(step)*a+math.sin(step)*b for a,b in zip(v1,v3)]
    u=deaberrate(v1,velocity);t=deaberrate(neighbour,velocity)
    return [*sky(u),pa(u,t)],[*sky(v1),pa(v1,neighbour)]

def vector(ra,dec):
    a,d=map(math.radians,(ra,dec))
    return [math.cos(d)*math.cos(a),math.cos(d)*math.sin(a),math.sin(d)]

def sep_arcsec(a,b):
    u,v=vector(*a[:2]),vector(*b[:2])
    return math.degrees(math.atan2(norm(cross(u,v)),dot(u,v)))*3600

def validate_exposure(meta,directory):
    if str(meta.get("calibration_software_version"))!="1.2.0":
        raise ValueError("unvalidated romancal version")
    if meta.get("ephemeris_reference_frame")!="ICRS/BCRS":
        raise ValueError("unvalidated ephemeris frame")
    if meta.get("pointing_engineering_source")!="CALCULATED":
        raise ValueError("archive pointing source not CALCULATED")
    start=utc(meta["exposure_start_time"]);end=utc(meta["exposure_end_time"])
    if start>=end:raise ValueError("invalid exposure interval")
    name=meta["fileSetName"]
    if Path(name).name!=name:raise ValueError("invalid file-set name")
    series=[]
    for i in range(1,5):
        m=f"SCF_AC_SDR_QBJ_{i}"
        data,_=scalar_series((directory/f"{name}_Q{i}.json").read_bytes(),m,start,end)
        series.append(data)
    times=sorted(set.intersection(*(set(s) for s in series)))
    if not times:raise ValueError("no exact common exposure samples")
    qs=[[s[t] for s in series] for t in times]
    norms=[norm(q) for q in qs]
    if any(abs(x-1)>NORM_TOL for x in norms):raise ValueError("invalid sample norm")
    if min(dot(q,qs[0]) for q in qs)<=0:raise ValueError("quaternion sign continuity not verified")
    mean_q=[fmean(q[i] for q in qs) for i in range(4)]
    velocity=[float(meta["velocity_"+x]) for x in "xyz"]
    if any(not math.isfinite(x) for x in velocity):raise ValueError("invalid velocity")
    ref=[float(meta[k]) for k in ("ra_v1","dec_v1","pa_v3")]
    true,apparent=solve(mean_q,velocity)
    return {"file_set":name,"archive_file_id":meta.get("ArchiveFileID"),"calibration_version":"1.2.0","exposure_start":meta["exposure_start_time"],"exposure_end":meta["exposure_end_time"],"exact_common_samples":len(qs),"first_sample":times[0].isoformat(),"last_sample":times[-1].isoformat(),"norm_minmax":[min(norms),max(norms)],"reference_ra_dec_pa":ref,"reconstructed_ra_dec_pa":true,"apparent_ra_dec_pa":apparent,"sky_delta_arcsec":sep_arcsec(true,ref),"pa_delta_arcsec":((true[2]-ref[2]+180)%360-180)*3600,"apparent_sky_delta_arcsec":sep_arcsec(apparent,ref),"velocity_km_s":velocity,"average_quaternion":mean_q,"guide_mode":meta.get("guide_mode"),"interpretation":"Pipeline-consistency check against archived CALCULATED metadata, not independent pointing accuracy."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence-dir",type=Path,required=True)
    p.add_argument("--metadata",type=Path,action="append",required=True,help="Preserved MAST metadata response(s)")
    p.add_argument("--file-set",action="append",required=True)
    p.add_argument("--output",type=Path)
    a=p.parse_args();rows={}
    for path in a.metadata:
        for r in json.loads(path.read_text())["results"]:rows[r["fileSetName"]]=r
    results=[validate_exposure(rows[name],a.evidence_dir) for name in a.file_set]
    result={"schema_version":1,"pipeline_source":ROMANCAL_WCS,"pointing_source":ROMANCAL_POINTING,"results":results}
    data=json.dumps(result,indent=2,allow_nan=False)+"\n"
    if a.output:a.output.write_text(data)
    print(data)
if __name__=="__main__":main()
