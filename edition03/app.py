"""Public synthetic demonstration, precomputed immutable pipeline snapshot."""
import json
import os
from pathlib import Path
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server,WSGIRequestHandler
from pipeline import run_pipeline,dashboard,aws_bundle,INDUSTRIES,REGIONS

ROOT=Path(__file__).resolve().parent

def application_for(snapshot):
    bundle=aws_bundle(snapshot)
    def app(env,start):
        def send(status,body,kind="application/json; charset=utf-8",extra=()):
            if not isinstance(body,bytes): body=json.dumps(body,allow_nan=False).encode()
            start(status,[("Content-Type",kind),("Content-Length",str(len(body))),("X-Content-Type-Options","nosniff"),("X-Frame-Options","DENY"),("Referrer-Policy","no-referrer"),("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"),*extra])
            return [] if env.get("REQUEST_METHOD")=="HEAD" else [body]
        if env.get("REQUEST_METHOD") not in ("GET","HEAD"): return send("405 Method Not Allowed",{"error":"Read-only demo"})
        path=env.get("PATH_INFO","/")
        try:
            if path in ("/","/ui.js","/style.css"):
                name,kind={"/":("index.html","text/html"),"/ui.js":("ui.js","text/javascript"),"/style.css":("style.css","text/css")}[path]
                return send("200 OK",(ROOT/name).read_bytes(),kind+"; charset=utf-8")
            if path=="/health": return send("200 OK",{"status":"ok","edition":"03","records":snapshot["metadata"]["quality"]["accepted"]})
            if path=="/api/dashboard":
                q=parse_qs(env.get("QUERY_STRING",""),max_num_fields=5)
                return send("200 OK",dashboard(snapshot,q.get("industry",["All"])[0],q.get("region",["All"])[0]))
            if path=="/api/pipeline": return send("200 OK",snapshot["metadata"])
            if path=="/api/model": return send("200 OK",{"metrics":snapshot["metadata"]["model"],"holdout":snapshot["holdout"].to_dict("records"),"future":snapshot["future"].to_dict("records")})
            if path=="/api/dimensions": return send("200 OK",{"industries":INDUSTRIES,"regions":REGIONS})
            if path=="/download/aws-bundle.zip": return send("200 OK",bundle,"application/zip",(("Content-Disposition",'attachment; filename="aws-bundle.zip"'),))
            if path.startswith("/download/"):
                name=path[len("/download/"):]
                if name not in snapshot["files"]: return send("404 Not Found",{"error":"Unknown export"})
                kind="text/csv; charset=utf-8" if name.endswith(".csv") else "application/octet-stream"
                return send("200 OK",snapshot["files"][name],kind,(("Content-Disposition",f'attachment; filename="{name}"'),))
            return send("404 Not Found",{"error":"Not found"})
        except ValueError as exc: return send("400 Bad Request",{"error":str(exc)})
        except Exception: return send("500 Internal Server Error",{"error":"Unexpected server error"})
    return app
class TimeoutHandler(WSGIRequestHandler):
    timeout=10

if __name__=="__main__":
    snapshot=run_pipeline()
    print("PIPELINE",json.dumps(snapshot["metadata"]),flush=True)
    with make_server("0.0.0.0",int(os.environ.get("PORT","8000")),application_for(snapshot),handler_class=TimeoutHandler) as server:
        print("NEXUS 03 ready",flush=True);server.serve_forever()
