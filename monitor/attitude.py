"""Bounded JWST and Roman attitude telemetry sampling from public MAST archives.

No absolute boresight or roll is inferred: the frame and axis conventions are
not yet validated. Quaternion rotation magnitudes are sign-invariant.
"""
import csv
import io
import json
import math
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

EDP = "https://mast.stsci.edu/edp/api/v0.1/mnemonics/spa/roman/data"
JWST_EDB = "https://mast.stsci.edu/api/v0.1/Download/file"
JWST_COMPONENTS = [f"SA_ZATTEST{i}" for i in range(1,5)]
COMPONENTS = [f"SCF_AC_SDR_QBJ_{i}" for i in range(1,5)]
DURATION_S = 10
NORM_TOL = 1e-3

def utc(text):
    t=datetime.fromisoformat(text.replace("Z","+00:00"))
    if t.tzinfo is None:t=t.replace(tzinfo=timezone.utc)
    return t.astimezone(timezone.utc)

def iso(t):
    return t.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00","Z")

def qangle(a,b):
    """Shortest relative quaternion rotation angle, in degrees."""
    a=[float(x) for x in a];b=[float(x) for x in b]
    na=math.sqrt(sum(x*x for x in a));nb=math.sqrt(sum(x*x for x in b))
    if not na or not nb:raise ValueError("zero quaternion")
    # q and -q are equivalent. Chord distance avoids cancellation in acos
    # for very small rotations.
    a=[x/na for x in a];b=[x/nb for x in b]
    if sum(x*y for x,y in zip(a,b))<0:b=[-y for y in b]
    chord=math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))
    return math.degrees(4*math.asin(min(1.0,chord/2)))

def bounded_series(records,start,end,time_key,value_key):
    out={};before=after=invalid=0
    for r in records:
        try:
            t=utc(str(r[time_key]));v=float(r[value_key])
            if not math.isfinite(v):raise ValueError("nonfinite sample")
        except (KeyError,TypeError,ValueError):invalid+=1;continue
        if t<start:before+=1;continue
        if t>=end:after+=1;continue
        if t in out and out[t]!=v:raise ValueError("conflicting duplicate sample timestamp")
        out[t]=v
    return out,{"returned":len(records),"in_window":len(out),"before":before,"after":after,"invalid":invalid}

def scalar_series(raw,mnemonic,start,end):
    doc=json.loads(raw)
    if doc.get("TlmMnemonic")!=mnemonic:raise ValueError("unexpected mnemonic in response")
    records=doc.get("Data")
    if not isinstance(records,list):raise ValueError("missing telemetry data array")
    return bounded_series(records,start,end,"ObsTime","EUValue")

def jwst_series(raw,start,end):
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    if not {"theTime","euvalue"}.issubset(reader.fieldnames or []):
        raise ValueError("unexpected JWST engineering CSV header")
    return bounded_series(list(reader),start,end,"theTime","euvalue")

def sample_attitude(cap,mission,start,label,duration_s=DURATION_S):
    if mission not in ("Roman","JWST"):raise ValueError("unsupported attitude mission")
    if not 1<=duration_s<=2700:raise ValueError("attitude request must be between 1 and 2700 seconds")
    end=start+timedelta(seconds=duration_s)
    components=COMPONENTS if mission=="Roman" else JWST_COMPONENTS
    endpoint=EDP if mission=="Roman" else JWST_EDB
    source="MAST EDP" if mission=="Roman" else "MAST JWST engineering archive"
    out={"mission":mission,"requested_start":iso(start),"requested_end":iso(end),"mnemonics":components,"status":"unavailable","samples":[],"component_counts":{},"source":source,"url":endpoint,"frame_status":"absolute frame/boresight/roll convention not validated"}
    series=[]
    for i,m in enumerate(components,1):
        if mission=="Roman":
            q={"mnemonic":m,"result_format":"json","s_time":iso(start).rstrip("Z"),"e_time":iso(end).rstrip("Z")}
            url=endpoint+"?"+urlencode(q)
        else:
            uri="mast:jwstedb/"+m+"-"+start.strftime("%Y%m%dT%H%M%S")+"-"+end.strftime("%Y%m%dT%H%M%S")+".csv"
            url=endpoint+"?"+urlencode({"uri":uri})
        try:
            raw=cap.get(f"attitude_{mission.lower()}_{label}_q{i}",url)
            data,counts=scalar_series(raw,m,start,end) if mission=="Roman" else jwst_series(raw,start,end)
            series.append(data);out["component_counts"][m]=counts
            if not data:
                out["detail"]="Archive returned no in-window samples. Adjacent samples are not substituted."
                return out
        except Exception as e:
            out["detail"]=str(e);return out
    times=sorted(set.intersection(*(set(s) for s in series)))
    norms=[];bad=0
    for t in times:
        q=[s[t] for s in series];norm=math.sqrt(sum(x*x for x in q))
        if abs(norm-1)>NORM_TOL:bad+=1;continue
        norms.append(norm);out["samples"].append({"time":iso(t),"q":q,"norm":norm})
    out.update(common_timestamps=len(times),invalid_norm_count=bad,sample_count=len(norms))
    if not norms:
        out["detail"]="No exact-time, near-unit quaternion samples.";return out
    samples=out["samples"];first=samples[0]["q"]
    angles=[qangle(first,s["q"]) for s in samples]
    out.update(status="available",first_sample=samples[0]["time"],last_sample=samples[-1]["time"],norm_range=[min(norms),max(norms)],max_relative_rotation_deg=max(angles),end_relative_rotation_deg=angles[-1],detail="Measured quaternion components aligned by exact UTC timestamp; no absolute pointing or roll inferred.")
    for s,angle in zip(samples,angles):s["relative_rotation_deg"]=angle
    return out

def collect_attitude(cap,starts,now):
    result={"status":"unavailable","detail":"Archived measured attitude components, not instantaneous spacecraft telemetry. Frame and axis conventions are not validated."}
    for mission in ("Roman","JWST"):
        windows=[sample_attitude(cap,mission,t,str(i)) for i,t in enumerate(starts,1)]
        valid=sorted([w for w in windows if w["status"]=="available"],key=lambda w:w["first_sample"])
        for w in valid:w["sample_age_seconds_at_capture"]=round((now-utc(w["last_sample"])).total_seconds(),3)
        result[mission.lower()]=windows
        if valid:result["status"]="available"
        if len(valid)>=2:
            first,last=valid[0],valid[-1]
            result[mission.lower()+"_relative_comparison"]={"first_time":first["first_sample"],"last_time":last["first_sample"],"degrees":qangle(first["samples"][0]["q"],last["samples"][0]["q"]),"detail":"Shortest unsigned relative orientation change between two measured quaternions, in the archive's convention. Not a boresight displacement or roll angle."}
    return result
