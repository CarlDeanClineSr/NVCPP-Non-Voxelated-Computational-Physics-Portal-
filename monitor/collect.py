#!/usr/bin/env python3
"""NVCPP public schedule and ephemeris monitor. Standard library only."""
from __future__ import annotations
import argparse, csv, hashlib, json, math, re, urllib.parse, urllib.request
if __package__:
    from .attitude import collect_attitude
else:
    from attitude import collect_attitude
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path

BASELINE = datetime(2026, 12, 26, tzinfo=timezone.utc)
ACROSS = "https://science.data.nasa.gov/across/api/v1"
HORIZONS = "https://ssd.jpl.nasa.gov/api/horizons.api"
ROMAN = "https://www.stsci.edu/roman-program-info/segments/"
WEBB_REPORT = "https://www.stsci.edu/jwst-program-info/visits/"
ROMAN_FIELDS = {"XMM-LSS": (35.7083333333, -4.75)}
FIELD_SOURCE = "https://roman-docs.stsci.edu/roman-community-defined-surveys/high-latitude-wide-area-survey"
MAX_BYTES = 16 * 1024 * 1024

def iso(t):
    return t.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

def parse_time(value):
    if not value: return None
    try:
        t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        try: t = datetime.strptime(value, "%b %d, %Y %H:%M:%S")
        except ValueError: return None
    return t.replace(tzinfo=timezone.utc) if t.tzinfo is None else t.astimezone(timezone.utc)

def request_url(base, params):
    return base + "?" + urllib.parse.urlencode(params, doseq=True)

class Capture:
    def __init__(self, folder):
        self.folder=folder
        self.records=[]
        self.folder.mkdir(parents=True, exist_ok=False)

    def get(self, name, url):
        rec={"name":name,"url":url,"retrieved_at":iso(datetime.now(timezone.utc))}
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"NVCPP-ScheduleMonitor/0.1 (public metadata research)","Accept":"*/*"})
            with urllib.request.urlopen(req,timeout=35) as response:
                data=response.read(MAX_BYTES+1)
                if len(data)>MAX_BYTES: raise ValueError("response exceeds size limit")
                rec.update(http_status=response.status, final_url=response.geturl(), content_type=response.headers.get("Content-Type"))
            path=self.folder/(name+".raw")
            path.write_bytes(data)
            rec.update(bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),file=path.name)
            return data
        except Exception as exc:
            rec["error"]=str(exc)
            raise
        finally:
            self.records.append(rec)
            (self.folder/"manifest.json").write_text(json.dumps(self.records,indent=2))

class Tables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.tables=[]; self.table=None; self.row=None; self.cell=None
    def handle_starttag(self,tag,attrs):
        if tag=="table": self.table=[]
        elif tag=="tr" and self.table is not None: self.row=[]
        elif tag in ("td","th") and self.row is not None: self.cell=[]
        elif tag=="br" and self.cell is not None: self.cell.append("; ")
    def handle_data(self,data):
        if self.cell is not None: self.cell.append(data)
    def handle_endtag(self,tag):
        if tag in ("td","th") and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()).strip("; ")); self.cell=None
        elif tag=="tr" and self.row is not None:
            if self.table is not None and self.row: self.table.append(self.row)
            self.row=None
        elif tag=="table" and self.table is not None:
            self.tables.append(self.table);self.table=None

def visit_key(value):
    """Canonical program:observation:visit, independent of any schedule times."""
    if not re.fullmatch(r"[0-9]{1,6}:[0-9]{1,4}:[0-9]{1,4}", value):
        raise ValueError("expected a numeric program:observation:visit")
    parts = [int(part) for part in value.split(":")]
    if min(parts) < 1:
        raise ValueError("visit identifiers must be positive")
    return ":".join(map(str, parts))


class VisitTables(Tables):
    def __init__(self):
        super().__init__()
        self.heading = []
        self.in_heading = False

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        if tag in ("title", "h1", "h2", "h3"):
            self.in_heading = True

    def handle_data(self, data):
        super().handle_data(data)
        if self.in_heading:
            self.heading.append(data)

    def handle_endtag(self, tag):
        super().handle_endtag(tag)
        if tag in ("title", "h1", "h2", "h3"):
            self.in_heading = False


def webb_visit(raw, visit_id):
    """Read one STScI report row. Never infer execution from the clock or Hours."""
    key = visit_key(visit_id)
    program, obs, visit = map(int, key.split(":"))
    parser = VisitTables()
    parser.feed(raw.decode("utf-8", errors="replace"))
    parser.close()
    programs = re.findall(r"\bJWST\s+([0-9]+)\b", " ".join(parser.heading), re.I)
    if set(map(int, programs)) != {program}:
        raise ValueError("missing or inconsistent STScI program heading")

    matches = []
    required = {"Observation", "Visit", "Status", "Target(s)", "Templates"}
    for table in parser.tables:
        if not table or not required.issubset(table[0]):
            continue
        headers = table[0]
        for cells in table[1:]:
            row = dict(zip(headers, cells))
            pair = (row.get("Observation", ""), row.get("Visit", ""))
            if all(s.isdecimal() for s in pair) and tuple(map(int, pair)) == (obs, visit):
                if len(headers) != len(cells) or len(headers) != len(set(headers)):
                    raise ValueError("malformed STScI visit row")
                matches.append(row)
    if len(matches) != 1 or not matches[0]["Status"]:
        raise ValueError(f"expected one unambiguous STScI status for {key}")
    row = matches[0]
    status = row["Status"].casefold()
    kind = "unavailable"
    if status == "scheduled":
        kind = "scheduled"
    elif status in ("executed", "collecting", "archived"):
        kind = "actual"
    start = end = None
    if kind != "unavailable":
        start, end = (parse_time(row.get(f"{field} Time (UT)")) for field in ("Start", "End"))
        if not start or not end or end <= start:
            raise ValueError("missing or invalid STScI visit interval")
    return {"id": key, "target": row["Target(s)"], "instrument": row["Templates"],
            "status": row["Status"], "timing_kind": kind,
            "start": iso(start) if start else None, "end": iso(end) if end else None}


def capture_webb_visit(cap, visit_id):
    key = visit_key(visit_id)
    program = key.split(":")[0]
    url = request_url(WEBB_REPORT, {"program": program})
    record = {"id": key, "url": url, "checked_at": iso(datetime.now(timezone.utc))}
    try:
        record.update(webb_visit(cap.get("jwst_visits_" + program, url), key))
    except Exception as exc:
        record["error"] = str(exc) or "STScI visit lookup failed"
    return record


def roman_rows(raw,program,lo,hi,url):
    parser=Tables();parser.feed(raw.decode("utf-8",errors="replace"))
    output=[];found=False
    for table in parser.tables:
        if not table: continue
        headers=table[0]
        required={"ID","Status","Target(s)","Templates","Start Time (UT)","End Time (UT)"}
        if not required.issubset(headers): continue
        found=True
        for cells in table[1:]:
            if len(cells)!=len(headers): continue
            row=dict(zip(headers,cells)); a=parse_time(row["Start Time (UT)"]);b=parse_time(row["End Time (UT)"])
            if not a or not b or b<=a or b<=lo or a>=hi: continue
            state=row["Status"].strip().lower()
            target=row["Target(s)"]
            coords=ROMAN_FIELDS.get(target,(None,None))
            output.append({"mission":"Roman","id":row["ID"],"target":target or "Not listed","instrument":row["Templates"] or "Not listed","start":iso(a),"end":iso(b),"ra_deg":coords[0],"dec_deg":coords[1],"coordinate_kind":"nominal survey field center, not attitude" if coords[0] is not None else "unavailable","coordinate_source":FIELD_SOURCE if coords[0] is not None else None,"status":state,"source":"STScI segment status","url":url,"program_id":str(program),"timing_kind":"segment report; not exposure telemetry"})
    if not found: raise ValueError("Roman time-tagged segment table not found (source schema changed or no timed table)")
    return output

def jwst_rows(doc,instruments,lo,hi):
    # ACROSS may return multiple schedule versions. Keep the most recent per name
    # and fidelity/status; raw response retains all versions for later inspection.
    latest={}
    for s in doc["items"]:
        key=(s["name"],s.get("fidelity"),s.get("status"))
        if key not in latest or s.get("created_on","")>latest[key].get("created_on",""):latest[key]=s
    rows=[]
    for s in latest.values():
        for o in s.get("observations",[]):
            dr=o.get("date_range") or {};a=parse_time(dr.get("begin")); b=parse_time(dr.get("end"))
            if not a or not b or b<=a or b<=lo or a>=hi:continue
            p=o.get("pointing_position") or {};ra=p.get("ra");dec=p.get("dec")
            # ACROSS moving-target coordinates can be near-zero placeholders,
            # not reliable ephemerides. Omit these conservatively.
            if (ra is None or dec is None or not 0<=ra<360 or not -90<=dec<=90 or (abs(ra)<.01 and abs(dec)<.01)):
                ra=dec=None
            obsid=o.get("external_observation_id") or o["id"]
            rows.append({"mission":"JWST","id":obsid,"target":o.get("object_name") or "Not listed","instrument":instruments.get(o.get("instrument_id"),o.get("instrument_id") or "Not listed"),"start":iso(a),"end":iso(b),"ra_deg":ra,"dec_deg":dec,"coordinate_kind":"published schedule pointing coordinate; not attitude" if ra is not None else "unavailable/possible placeholder","status":o.get("status") or s.get("status") or "unknown","source":"NASA ACROSS","url":"https://science.data.nasa.gov/across/app/observations?schedule_ids="+s["id"],"program_id":obsid.split(":")[0],"schedule_id":s["id"],"source_version":s.get("created_on"),"fidelity":s.get("fidelity"),"timing_kind":"published schedule"})
    return rows

def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def norm(a):return math.sqrt(dot(a,a))
def unit(a):return [x/norm(a) for x in a]
def project(r,axes):return [round(dot(r,axis),3) for axis in axes]

def horizons_state(raw):
    doc=json.loads(raw)
    result=doc.get("result","")
    if doc.get("error") or "$$SOE" not in result or "$$EOE" not in result:
        raise ValueError(str(doc.get("error") or result[:250] or "No Horizons state vector"))
    lines=result.split("$$SOE",1)[1].split("$$EOE",1)[0].strip().splitlines()
    row=next(csv.reader([lines[0]],skipinitialspace=True))
    v=[float(x) for x in row[2:8]]
    if len(v)!=6 or not all(math.isfinite(x) for x in v):raise ValueError("invalid state vector")
    return {"epoch_jd_ut":float(row[0]),"position":v[:3],"velocity":v[3:],"target_header":next((line.strip() for line in result.splitlines() if "Target body name:" in line),"")}

def geometry(cap,now,source_status):
    # Same UTC sample time, Earth-centered geometric ICRF, then rotate to
    # anti-Sun +X; +Z normal to instantaneous Sun-Earth orbital plane.
    # Requests sequential: Horizons API is not intended for parallel calls.
    t=now.replace(second=0,microsecond=0); states={}
    for name,target in (("Sun","10"),("L2","32"),("JWST","-170"),("Roman","-211")):
        q={"format":"json","COMMAND":"'"+target+"'","CENTER":"'500@399'","EPHEM_TYPE":"'VECTORS'","REF_SYSTEM":"'ICRF'","REF_PLANE":"'FRAME'","VEC_CORR":"'NONE'","OUT_UNITS":"'KM-S'","VEC_TABLE":"'2'","CSV_FORMAT":"'YES'","TIME_TYPE":"'UT'","START_TIME":"'"+t.strftime("%Y-%m-%d %H:%M")+"'","STOP_TIME":"'"+(t+timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M")+"'","STEP_SIZE":"'1 m'"}
        url=request_url(HORIZONS,q)
        try:
            state=horizons_state(cap.get("horizons_"+name.lower(),url))
            expected={"Sun":"Sun","L2":"L2","JWST":"Webb","Roman":"Roman"}[name]
            if expected.lower() not in state["target_header"].lower():raise ValueError("unexpected target: "+state["target_header"])
            states[name]=state
            source_status.append({"mission":name,"source":"JPL Horizons","url":url,"status":"ok","detail":state["target_header"]+"; calculated ephemeris, not live telemetry"})
        except Exception as exc:
            source_status.append({"mission":name,"source":"JPL Horizons","url":url,"status":"error","detail":str(exc)})
    result={"mode":"unavailable","as_of":iso(t),"positions":{},"frame":"Sun–Earth rotating, geocentric km","states_icrf":states,"position_kind":"JPL ephemerides (may be predicted); L2 is a reference point"}
    if "Sun" not in states:return result
    sun=states["Sun"];axes=[unit([-x for x in sun["position"]]),None,unit(cross(sun["position"],sun["velocity"]))];axes[1]=unit(cross(axes[2],axes[0]))
    result.update(mode="horizons",positions={name:project(state["position"],axes) for name,state in states.items()},distances_km={name:round(norm(state["position"]),1) for name,state in states.items()},axes_icrf=axes)
    if "Roman" in states and "JWST" in states:
        result["separation_km"]=round(norm([a-b for a,b in zip(states["Roman"]["position"],states["JWST"]["position"])]),1)
    return result

def angular(a,b):
    ra1,dec1,ra2,dec2=map(math.radians,[a["ra_deg"],a["dec_deg"],b["ra_deg"],b["dec_deg"]])
    x=math.sin((dec2-dec1)/2)**2+math.cos(dec1)*math.cos(dec2)*math.sin((ra2-ra1)/2)**2
    return math.degrees(2*math.asin(math.sqrt(min(1,max(0,x)))))

def alerts_for(rows,previous,lo,hi):
    alerts=[]
    previous_rows={(r["mission"],r["id"],r["source"]):r for r in (previous or {}).get("observations",[])}
    for row in rows:
        old=previous_rows.get((row["mission"],row["id"],row["source"]))
        if old:
            changed=[k for k in ("start","end","target","status","instrument") if old.get(k)!=row.get(k)]
            if changed:alerts.append({"type":"schedule revision","severity":"review","detail":f'{row["mission"]} {row["id"]}: '+", ".join(f"{k}: {old.get(k)} → {row.get(k)}" for k in changed)})
    a=[r for r in rows if r["mission"]=="JWST" and r["ra_deg"] is not None and r["status"] in ("planned","scheduled")]
    b=[r for r in rows if r["mission"]=="Roman" and r["ra_deg"] is not None and r["status"] in ("planned","scheduled")]
    for x in a:
        for y in b:
            start=max(parse_time(x["start"]),parse_time(y["start"]));end=min(parse_time(x["end"]),parse_time(y["end"]))
            if start<end and angular(x,y)<=2:
                alerts.append({"type":"nearby planned targets","severity":"review","detail":f'{x["target"]} / {y["target"]}: {angular(x,y):.2f}° center separation, {(end-start).total_seconds()/60:.1f} min timing overlap. Not a shared footprint or executed observation.'})
    return alerts

def schedule_comparison(previous,current):
    """Only compare the shared time window and successfully collected source scopes."""
    if not previous:return {"status":"baseline_only"}
    try:
        begin=max(parse_time(previous["window_start"]),parse_time(current["window_start"]))
        end=min(parse_time(previous["window_end"]),parse_time(current["window_end"]))
    except (KeyError,TypeError,ValueError):return {"status":"unavailable","detail":"Missing comparable window bounds"}
    if end<=begin:return {"status":"unavailable","detail":"No shared time window"}
    def scopes(doc):
        out=set()
        for x in doc.get("source_status",[]):
            if x.get("source")=="NASA ACROSS" and x.get("mission")=="JWST" and x.get("status")=="ok":
                out.add(("JWST","NASA ACROSS",""))
            if x.get("source")=="STScI segment status" and x.get("mission")=="Roman" and x.get("status") in ("ok","partial"):
                pid=urllib.parse.parse_qs(urllib.parse.urlparse(x.get("url","")).query).get("program",[])
                if pid:out.add(("Roman","STScI segment status",pid[0]))
        return out
    shared=scopes(previous)&scopes(current)
    def index(doc):
        result={};duplicates=set()
        for r in doc.get("observations",[]):
            scope=(r["mission"],r["source"],str(r.get("program_id","")) if r["mission"]=="Roman" else "")
            a,b=parse_time(r.get("start")),parse_time(r.get("end"))
            if scope not in shared or not a or not b or not (a<end and b>begin):continue
            key=(scope,r["id"])
            if key in result:duplicates.add(key)
            result[key]=r
        return result,duplicates
    old,dupa=index(previous);new,dupb=index(current); ambiguous=dupa|dupb
    for k in ambiguous:old.pop(k,None);new.pop(k,None)
    added=sorted(new.keys()-old.keys());missing=sorted(old.keys()-new.keys())
    common=old.keys()&new.keys()
    fields=("start","end","target","status","instrument","ra_deg","dec_deg")
    modified=[k for k in sorted(common) if any(old[k].get(f)!=new[k].get(f) for f in fields)]
    def short(r):return {k:r.get(k) for k in ("mission","id","source","program_id","target","start","end","status")}
    return {"status":"comparable" if shared else "unavailable","previous_capture":previous.get("captured_at"),"common_start":iso(begin),"common_end":iso(end),"shared_scopes":[list(x) for x in sorted(shared)],"unchanged":len(common)-len(modified),"modified":len(modified),"newly_returned":[short(new[k]) for k in added],"not_returned":[short(old[k]) for k in missing],"ambiguous_duplicate_keys":len(ambiguous),"detail":"Only the overlapping reporting window and successful matching source scopes are compared. Newly returned or missing records are archive/report differences, not verified additions/cancellations or maneuvers."}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,default=Path(__file__).parent);p.add_argument("--roman-program",action="append",default=[]);p.add_argument("--days",type=int,default=7,choices=range(1,15));p.add_argument("--attitude",action="store_true",help="Opt in to bounded archived JWST/Roman quaternion sampling (default lag: 3h)");p.add_argument("--attitude-at",action="append",default=[],help="Explicit UTC window start; implies --attitude; maximum two 10-second windows")
    p.add_argument("--webb-visit", type=visit_key, metavar="PROGRAM:OBS:VISIT",
                   help="Pin one STScI Webb visit independently of ACROSS (e.g. 12498:5:1)")
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    now=datetime.now(timezone.utc);lo=max(BASELINE,now-timedelta(hours=24));hi=now+timedelta(days=args.days)
    if hi<=BASELINE:raise SystemExit("Monitor baseline is 2026-12-26 UTC")
    starts=[parse_time(t) for t in args.attitude_at]
    if len(starts)>2 or any(t is None or t<BASELINE or t>=now or t.microsecond for t in starts):p.error("attitude windows: at most two whole-second UTC start times from the baseline to now")
    if args.attitude and not starts:starts=[(now-timedelta(hours=3)).replace(microsecond=0)]
    prev_path=args.out/"snapshot.json"
    try: previous=json.loads(prev_path.read_text())
    except (OSError,ValueError):previous=None
    folder=args.out/"evidence"/now.strftime("%Y%m%dT%H%M%S%fZ")
    cap=Capture(folder); status=[];rows=[]
    q={"observatory_names":"JWST","date_range_begin":iso(lo),"date_range_end":iso(hi),"include_observations":"true","page_limit":100}
    url=request_url(ACROSS+"/schedule",q)
    try:
        doc=json.loads(cap.get("jwst_schedules",url));items=doc["items"]
        if doc.get("total_number",len(items))>len(items):raise ValueError("schedule pagination required; refusing incomplete result")
        names={}
        for tel in sorted({s["telescope_id"] for s in items}):
            iu=request_url(ACROSS+"/instrument",{"telescope_id":tel})
            try:
                instr=json.loads(cap.get("jwst_instruments_"+tel,iu)); names.update({i["id"]:i["name"] for i in instr if isinstance(i,dict) and "id" in i and "name" in i})
            except Exception as exc:status.append({"mission":"JWST","source":"ACROSS instrument catalog","url":iu,"status":"partial","detail":str(exc)})
        result=jwst_rows(doc,names,lo,hi);rows.extend(result)
        status.append({"mission":"JWST","source":"NASA ACROSS","url":url,"status":"ok","detail":f"{len(result)} time-tagged records from newest returned schedule versions; actual execution unverified."})
    except Exception as exc:
        status.append({"mission":"JWST","source":"NASA ACROSS","url":url,"status":"error","detail":str(exc)})
    for program in (args.roman_program or ["1400"]):
        if not re.fullmatch(r"\d+",program):raise ValueError("Roman program must be numeric")
        url=request_url(ROMAN,{"program":program})
        try:
            result=roman_rows(cap.get("roman_"+program,url),program,lo,hi,url);rows.extend(result)
            status.append({"mission":"Roman","source":"STScI segment status","url":url,"status":"partial","detail":f"Program {program} only: {len(result)} time-tagged segment records; not full mission coverage."})
        except Exception as exc:status.append({"mission":"Roman","source":"STScI segment status","url":url,"status":"error","detail":f"Program {program}: {exc}"})
    g=geometry(cap,now,status)
    att={"status":"not_collected","detail":"Scheduled target is not measured orientation or roll. Use --attitude to sample archived quaternion data."}
    if starts:
        att=collect_attitude(cap,starts,now)
        for mission in ("Roman","JWST"):
            windows=att[mission.lower()];valid=[w for w in windows if w["status"]=="available"]
            status.append({"mission":mission,"source":"MAST archived attitude","url":windows[0]["url"],"status":"ok" if len(valid)==len(windows) else "partial" if valid else "error","detail":f"{len(valid)}/{len(windows)} windows returned exact-time near-unit quaternions; {sum(w.get('sample_count',0) for w in valid)} samples. Frame/boresight unresolved."})
    rows.sort(key=lambda r:(r["start"],r["mission"],r["id"]))
    data={"schema_version":1,"captured_at":iso(now),"baseline":"2026-12-26","window_start":iso(lo),"window_end":iso(hi),"source_status":status,"observations":rows,"geometry":g,"alerts":alerts_for(rows,previous,lo,hi),"capture_records":cap.records,"attitude":att}
    if args.webb_visit:
        pin = capture_webb_visit(cap, args.webb_visit)
        data["webb_visit"] = pin
        status.append({"mission": "JWST", "source": "STScI visit report", "url": pin["url"],
                       "status": "error" if "error" in pin else "ok",
                       "detail": f'{pin["id"]} · {pin.get("status") or pin.get("error")}'})
    data["schedule_comparison"]=schedule_comparison(previous,data)
    for key,label in (("newly_returned","newly returned schedule record"),("not_returned","schedule record not returned")):
        for r in data["schedule_comparison"].get(key,[]):
            data["alerts"].append({"type":label,"severity":"review","detail":f'{r["mission"]} {r["id"]} {r["target"]} within the shared reporting window; not a verified observation or cancellation.'})
    out=json.dumps(data,indent=2,allow_nan=False)+"\n"
    (folder/"snapshot.json").write_text(out)
    tmp=args.out/"snapshot.tmp";tmp.write_text(out);tmp.replace(prev_path)
    print(f"Snapshot: {prev_path}; {len(rows)} schedule records; {len(g['positions'])} ephemeris targets")
    print(f"Raw source evidence: {folder}; {len(cap.records)} acquisition records")
    print(json.dumps(status,indent=2))
if __name__=="__main__":main()

