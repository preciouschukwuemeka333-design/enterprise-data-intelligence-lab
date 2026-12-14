"""Unified reference portal. Public synthetic labs, gated optional LLM inference."""
import io,json,os,sys,tempfile,threading,urllib.request
from pathlib import Path
from wsgiref.simple_server import make_server,WSGIRequestHandler
from llm import Gateway,ProviderError
ROOT=Path(__file__).resolve().parent
GEN=ROOT/"generated"
ED4=ROOT.parent/"edition04"
sys.path.append(str(ED4))
from analyst import Analyst,build_db

DOWNLOADS={"enterprise-labs.zip":"application/zip","aws-bundle.zip":"application/zip","curated.csv":"text/csv; charset=utf-8","curated.parquet":"application/octet-stream","expected.json":"application/json"}
def application_for(agent,gateway,report,generated=GEN):
    def app(env,start):
        method=env.get("REQUEST_METHOD","GET");path=env.get("PATH_INFO","/")
        def send(status,body,kind="application/json; charset=utf-8",extra=()):
            if not isinstance(body,bytes):body=json.dumps(body,allow_nan=False).encode()
            start(status,[("Content-Type",kind),("Content-Length",str(len(body))),("Cache-Control","no-store"),("X-Content-Type-Options","nosniff"),("X-Frame-Options","DENY"),("Referrer-Policy","no-referrer"),("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"),*extra])
            return [] if method=="HEAD" else [body]
        try:
            if method in ("GET","HEAD"):
                if path in ("/","/ui.js","/style.css"):
                    name,kind={"/":("index.html","text/html"),"/ui.js":("ui.js","text/javascript"),"/style.css":("style.css","text/css")}[path]
                    return send("200 OK",(ROOT/name).read_bytes(),kind+"; charset=utf-8")
                if path=="/health":return send("200 OK",{"status":"ok","edition":"05","dbt_nodes":report["dbt"]["successful"],"llm_configured":gateway.enabled})
                if path=="/api/report":return send("200 OK",report)
                if path=="/api/llm-status":return send("200 OK",{"configured":gateway.enabled,"live_inference_verified":False,"note":"Configuration does not prove provider connectivity."})
                if path.startswith("/download/"):
                    name=path[len("/download/"):]
                    if name not in DOWNLOADS:return send("404 Not Found",{"error":"Unknown export"})
                    return send("200 OK",(generated/name).read_bytes(),DOWNLOADS[name],(("Content-Disposition",'attachment; filename="'+name+'"'),))
                return send("404 Not Found",{"error":"Not found"})
            if method=="POST" and path in ("/api/evidence","/api/generate"):
                if path=="/api/generate" and not gateway.authorized(env.get("HTTP_AUTHORIZATION")):return send("403 Forbidden",{"error":"Generative service disabled or authorization failed."})
                if env.get("CONTENT_TYPE","").split(";")[0].strip().lower()!="application/json":return send("415 Unsupported Media Type",{"error":"Use JSON"})
                try:n=int(env.get("CONTENT_LENGTH","0"))
                except ValueError:n=0
                if not 0<n<=4096:return send("413 Payload Too Large",{"error":"Payload limit 4096 bytes"})
                try:data=json.loads(env["wsgi.input"].read(n))
                except (ValueError,UnicodeError):return send("400 Bad Request",{"error":"Invalid JSON"})
                if not isinstance(data,dict):return send("400 Bad Request",{"error":"Expected object"})
                q=data.get("question");evidence=agent.ask(q)
                if path=="/api/evidence":return send("200 OK",evidence)
                if evidence["status"]!="ok":return send("400 Bad Request",{"error":"Verified evidence required.","evidence":evidence})
                return send("200 OK",{"evidence":evidence,"generation":gateway.complete(env.get("HTTP_AUTHORIZATION"),q,evidence)})
            return send("405 Method Not Allowed",{"error":"Method not allowed"})
        except ValueError as e:return send("400 Bad Request",{"error":str(e)})
        except ProviderError as e:return send("503 Service Unavailable",{"error":str(e)})
        except PermissionError:return send("403 Forbidden",{"error":"Not authorized"})
        except Exception:return send("500 Internal Server Error",{"error":"Unexpected server error"})
    return app
class Handler(WSGIRequestHandler):timeout=35
def smoke(app):
    with make_server("127.0.0.1",0,app,handler_class=Handler) as server:
        t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            base="http://127.0.0.1:"+str(server.server_port)
            for path in ("/","/health","/api/report","/api/llm-status","/download/expected.json","/ui.js","/style.css"):
                with urllib.request.urlopen(base+path,timeout=5) as r:assert r.status==200
            req=urllib.request.Request(base+"/api/evidence",data=b'{"question":"total revenue"}',headers={"Content-Type":"application/json"})
            with urllib.request.urlopen(req,timeout=5) as r:assert json.load(r)["status"]=="ok"
            print("NEXUS05_SMOKE eight loopback HTTP checks passed",flush=True)
        finally:server.shutdown();t.join()
if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="nexus05-") as directory:
        db=Path(directory)/"warehouse.sqlite";build_db(db);agent=Analyst(db);gateway=Gateway()
        report=json.loads((GEN/"report.json").read_text());app=application_for(agent,gateway,report)
        print("NEXUS05_READY_DATA",json.dumps({"dbt":report["dbt"]["successful"],"llm_configured":gateway.enabled,"expected":report["expected"]}),flush=True)
        smoke(app)
        with make_server("0.0.0.0",int(os.environ.get("PORT","8000")),app,handler_class=Handler) as server:server.serve_forever()
