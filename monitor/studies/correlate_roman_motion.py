#!/usr/bin/env python3
"""Pair screened Roman attitude intervals with public WFI01 exposure metadata."""
import argparse,json,statistics
from pathlib import Path
from roman_pointing import sep_arcsec
from attitude import utc

def correlate(events,rows):
    # One WFI detector only. Multiple SCA products of an exposure must not
    # be interpreted as independently timed exposures.
    byid={}
    for r in rows:
        if str(r.get("program"))!="1400" or r.get("detector")!="WFI01":continue
        name=r.get("fileSetName")
        if not name:raise ValueError("missing exposure identity")
        a=utc(r["exposure_start_time"]);b=utc(r["exposure_end_time"])
        if a>=b:raise ValueError("invalid exposure interval")
        if name in byid and (a,b)!=byid[name][:2]:raise ValueError("conflicting duplicate timing")
        byid[name]=(a,b,r)
    exposures=sorted(byid.values(),key=lambda x:x[0])
    pairs=[]
    for event in events:
        a=utc(event["start"]);b=utc(event["end"])
        if b<=a:raise ValueError("invalid event")
        overlaps=[r["fileSetName"] for s,e,r in exposures if s<b and e>a]
        prev=max((x for x in exposures if x[1]<=a),key=lambda x:x[1],default=None)
        nxt=min((x for x in exposures if x[0]>=b),key=lambda x:x[0],default=None)
        p={"start":event["start"],"end":event["end"],"event_net_rotation_deg":event["net_rotation_deg"],"overlapping_exposures":overlaps,
           "between_exposures":bool(prev and nxt and not overlaps)}
        if prev:p.update(previous_exposure=prev[2]["fileSetName"],seconds_after_previous_end=(a-prev[1]).total_seconds())
        if nxt:p.update(next_exposure=nxt[2]["fileSetName"],seconds_before_next_start=(nxt[0]-b).total_seconds())
        if prev and nxt:
            p["exposure_v1_separation_deg"]=sep_arcsec([prev[2]["ra_v1"],prev[2]["dec_v1"]],[nxt[2]["ra_v1"],nxt[2]["dec_v1"]])/3600
        pairs.append(p)
    times=sorted(utc(e["start"]) for e in events)
    cadence=[(b-a).total_seconds() for a,b in zip(times,times[1:])]
    return {"event_count":len(events),"between_exposures_count":sum(x["between_exposures"] for x in pairs),"unique_wfi01_exposures":len(exposures),"median_recurrence_s":statistics.median(cadence) if cadence else None,"dither_primary_names":sorted({str(r.get("dither_primary_name")) for _,_,r in exposures}),"pairs":pairs,"interpretation":"Temporal consistency only; exposure metadata does not identify an individual spacecraft command or prove intent."}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--motion-summary",type=Path,required=True);p.add_argument("--metadata",type=Path,required=True);p.add_argument("--output",type=Path)
    a=p.parse_args();data=json.loads(a.motion_summary.read_text());metadata=json.loads(a.metadata.read_text())
    if data.get("mission")!="Roman":p.error("Roman summary required")
    r=correlate(data["analysis"]["events"],metadata["results"])
    text=json.dumps(r,indent=2,allow_nan=False)+"\n"
    if a.output:a.output.write_text(text)
    print(text)
if __name__=="__main__":main()
