#!/usr/bin/env python3
"""Local read-only dashboard server; refreshes metadata while explicitly running."""
import argparse
import http.server
from pathlib import Path
import subprocess
import sys
import threading
import time

if __package__:
    from .collect import visit_key
else:
    from collect import visit_key

ROOT = Path(__file__).resolve().parent
class DashboardHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(ROOT),**kwargs)
    def do_GET(self):
        if self.path.split("?",1)[0] not in ("/","/index.html","/snapshot.json"):
            self.send_error(404);return
        super().do_GET()
    def end_headers(self):
        self.send_header("Cache-Control","no-store")
        super().end_headers()
    def do_HEAD(self):
        if self.path.split("?",1)[0] not in ("/","/index.html","/snapshot.json"):
            self.send_error(404);return
        super().do_HEAD()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--interval",type=int,default=900,help="Collector interval in seconds (minimum 300)")
    p.add_argument("--no-collect",action="store_true",help="Serve saved snapshot without network requests")
    p.add_argument("--roman-program",action="append",default=[])
    p.add_argument("--webb-visit", type=visit_key, metavar="PROGRAM:OBS:VISIT",
                   help="Pin a Webb visit with each collection (e.g. 12498:5:1)")
    p.add_argument("--attitude",action="store_true",help="Also collect a small archived attitude window from each mission")
    a=p.parse_args()
    if a.interval<300:p.error("minimum poll interval: 300 s")
    stop=threading.Event()
    def refresh():
        cmd=[sys.executable,str(ROOT/"collect.py")]
        if a.attitude:cmd.append("--attitude")
        if a.webb_visit:cmd.extend(["--webb-visit",a.webb_visit])
        for program in a.roman_program:cmd.extend(["--roman-program",program])
        while not stop.is_set():
            try:
                result=subprocess.run(cmd,timeout=300,check=False)
                if result.returncode:print(f"Collector failed (exit {result.returncode}); existing snapshot unchanged if no new snapshot published.",flush=True)
            except subprocess.TimeoutExpired:print("Collector timed out; next attempt at the configured interval",flush=True)
            if stop.wait(a.interval):return
    server=http.server.ThreadingHTTPServer(("127.0.0.1",a.port),DashboardHandler)
    if not a.no_collect:threading.Thread(target=refresh,daemon=True).start()
    print(f"NVCPP live dashboard: http://127.0.0.1:{a.port} (Ctrl+C stops service; collector {'disabled' if a.no_collect else 'enabled'})",flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:stop.set();server.server_close()
if __name__=="__main__":main()

