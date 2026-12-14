"""Small, dependency-free WSGI demo; not a production server."""
import json
import os
import tempfile
from pathlib import Path
from wsgiref.simple_server import make_server, WSGIRequestHandler
from warehouse import build,run_query,summary,EXAMPLES,EXPORTS,export_csv,source_csv

ROOT=Path(__file__).resolve().parent

def application_for(db):
    def app(env,start):
        method=env.get("REQUEST_METHOD","GET")
        path=env.get("PATH_INFO","/")
        def send(status,body,kind="application/json; charset=utf-8",extra=()):
            if not isinstance(body,bytes):
                body=(json.dumps(body,ensure_ascii=False) if kind.startswith("application/json") else body).encode("utf-8")
            start(status,[("Content-Type",kind),("Content-Length",str(len(body))),("X-Content-Type-Options","nosniff"),("Referrer-Policy","no-referrer"),("X-Frame-Options","DENY"),("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"),*extra])
            return [body]
        try:
            if method=="GET":
                if path in ("/","/ui.js","/style.css"):
                    file,kind={"/":("index.html","text/html"),"/ui.js":("ui.js","text/javascript"),"/style.css":("style.css","text/css")}[path]
                    return send("200 OK",(ROOT/file).read_bytes(),kind+"; charset=utf-8")
                if path=="/health":
                    return send("200 OK",{"status":"ok","edition":"02","records":summary(db)["records"]})
                if path=="/api/summary": return send("200 OK",summary(db))
                if path=="/api/examples": return send("200 OK",EXAMPLES)
                if path=="/bi/source.csv": return send("200 OK",source_csv(),"text/csv; charset=utf-8")
                if path.startswith("/bi/") and path.endswith(".csv"):
                    name=path[4:-4]
                    if name not in EXPORTS: return send("404 Not Found",{"error":"Unknown export"})
                    return send("200 OK",export_csv(db,name),"text/csv; charset=utf-8",(("Content-Disposition",f'attachment; filename="{name}.csv"'),))
                return send("404 Not Found",{"error":"Not found"})
            if method=="POST" and path=="/api/query":
                if env.get("CONTENT_TYPE","").split(";")[0].strip().lower()!="application/json":
                    return send("415 Unsupported Media Type",{"error":"Use application/json"})
                try: size=int(env.get("CONTENT_LENGTH","0"))
                except ValueError: size=0
                if size<1 or size>8192: return send("413 Payload Too Large",{"error":"Payload must be 1–8192 bytes"})
                try: payload=json.loads(env["wsgi.input"].read(size))
                except (ValueError,UnicodeError): return send("400 Bad Request",{"error":"Invalid JSON"})
                if not isinstance(payload,dict): return send("400 Bad Request",{"error":"Expected JSON object"})
                return send("200 OK",run_query(db,payload.get("sql")),extra=(("Cache-Control","no-store"),))
            return send("405 Method Not Allowed",{"error":"Method not allowed"})
        except ValueError as exc:
            return send("400 Bad Request",{"error":str(exc)})
        except Exception:
            return send("500 Internal Server Error",{"error":"Unexpected server error"})
    return app

class TimeoutHandler(WSGIRequestHandler):
    timeout=10

if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="nexus-") as directory:
        db=Path(directory)/"warehouse.sqlite"
        print("ETL",build(db),flush=True)
        with make_server("0.0.0.0",int(os.environ.get("PORT","8000")),application_for(db),handler_class=TimeoutHandler) as server:
            print("NEXUS Edition 02 ready",flush=True)
            server.serve_forever()
