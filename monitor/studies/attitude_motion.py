#!/usr/bin/env python3
"""One-off, bounded archived attitude-motion study; no live commands or automation.

Compare relative quaternion behavior without assuming celestial boresight or
roll. All results are exploratory and conditional on archive conventions.
"""
from __future__ import annotations
import argparse, csv, json, math, statistics, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

MONITOR=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(MONITOR))
from attitude import sample_attitude, qangle, utc
from collect import Capture, BASELINE, iso

def motion(samples,threshold=0.01,min_duration=2.0):
    """Unsigned rotation rates; consecutive timestamps only.
    threshold is a user-set screening level, not a scientific anomaly bound.
    """
    if not math.isfinite(threshold) or threshold<=0:raise ValueError("threshold must be positive")
    if not math.isfinite(min_duration) or min_duration<=0:raise ValueError("duration must be positive")
    if len(samples)<2:return {"status":"insufficient_samples","trace":[],"events":[]}
    ts=[utc(s["time"]) for s in samples]
    dt=[(b-a).total_seconds() for a,b in zip(ts,ts[1:])]
    positive=[x for x in dt if x>0]
    if not positive:return {"status":"insufficient_samples","trace":[],"events":[]}
    cadence=statistics.median(positive)
    gap_limit=cadence*2.5
    angles=[qangle(samples[0]["q"],s["q"]) for s in samples]
    rates=[];gaps=0;trace=[{"time":samples[0]["time"],"seconds":0.0,"angle_deg":0.0,"rate_deg_s":None}]
    runs=[];run=[]
    def close():
        if run:
            start,end=run[0]["i"],run[-1]["i"]+1
            duration=(ts[end]-ts[start]).total_seconds()
            if duration>=min_duration:
                values=[r["rate"] for r in run]
                runs.append({"start":samples[start]["time"],"end":samples[end]["time"],"duration_s":duration,"net_rotation_deg":qangle(samples[start]["q"],samples[end]["q"]),"peak_rate_deg_s":max(values),"median_rate_deg_s":statistics.median(values),"intervals":len(values)})
            run.clear()
    for i,d in enumerate(dt):
        if not 0<d<=gap_limit:
            close();rate=None;gaps+=1
        else:
            rate=qangle(samples[i]["q"],samples[i+1]["q"])/d
            rates.append(rate)
            if rate>=threshold:run.append({"i":i,"rate":rate})
            else:close()
        trace.append({"time":samples[i+1]["time"],"seconds":(ts[i+1]-ts[0]).total_seconds(),"angle_deg":angles[i+1],"rate_deg_s":rate})
    close()
    # Quantiles use a sorted finite series. No interpolation across missing time.
    ordered=sorted(rates)
    def pct(f):
        return ordered[min(len(ordered)-1,math.ceil(f*len(ordered))-1)] if ordered else None
    return {"status":"available" if rates else "insufficient_contiguous_data",
        "sample_count":len(samples),"cadence_s":cadence,"gap_limit_s":gap_limit,
        "excluded_interval_count":gaps,"valid_interval_count":len(rates),
        "median_rate_deg_s":statistics.median(rates) if rates else None,"p95_rate_deg_s":pct(.95),
        "peak_rate_deg_s":max(rates) if rates else None,"end_rotation_deg":angles[-1],
        "max_rotation_from_first_deg":max(angles),"screen_threshold_deg_s":threshold,
        "minimum_event_duration_s":min_duration,"events":runs,"trace":trace}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mission",choices=("JWST","Roman"),required=True)
    p.add_argument("--start",required=True,help="UTC ISO timestamp (whole seconds)")
    p.add_argument("--duration",type=int,required=True,help="seconds, maximum 2700")
    p.add_argument("--threshold",type=float,default=.01,help="exploratory relative rotation rate gate, degrees/second")
    p.add_argument("--min-duration",type=float,default=2)
    p.add_argument("--out",type=Path,default=MONITOR/"evidence")
    a=p.parse_args();start=utc(a.start);now=datetime.now(timezone.utc)
    if start.microsecond or start<BASELINE or not 1<=a.duration<=2700 or start+timedelta(seconds=a.duration)>now:
        p.error("whole-second UTC interval from baseline through now, up to 2700s")
    label=a.mission.lower()+"_"+start.strftime("%Y%m%dT%H%M%SZ")
    folder=a.out/(now.strftime("%Y%m%dT%H%M%S%fZ")+"_motion_"+label)
    cap=Capture(folder)
    window=sample_attitude(cap,a.mission,start,"study",a.duration)
    result=motion(window["samples"],a.threshold,a.min_duration)
    full={"schema_version":1,"captured_at":iso(now),"mission":a.mission,"window":window,"analysis":result,
          "interpretation":"Relative archived quaternion rotations only. No absolute boresight, roll, unexpected pointing or maneuver is inferred. Screening threshold is exploratory."}
    (folder/"motion.json").write_text(json.dumps(full,indent=2,allow_nan=False)+"\n")
    with (folder/"motion.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=("time","seconds","angle_deg","rate_deg_s"));writer.writeheader();writer.writerows(result["trace"])
    summary={"evidence_path":str(folder),"mission":a.mission,"window":{k:v for k,v in window.items() if k!="samples"},"analysis":{k:v for k,v in result.items() if k!="trace"}}
    (folder/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
    print(json.dumps(summary,indent=2,allow_nan=False))
if __name__=="__main__":main()
