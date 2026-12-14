import json,os,tempfile,threading,urllib.request
from pathlib import Path
from wsgiref.simple_server import make_server,WSGIRequestHandler
from analyst import Analyst,build_db
from quiz import public_questions,grade
ROOT=Path(__file__).resolve().parent
def application_for(agent,report):
    def app(env,start):
        method=env.get("REQUEST_METHOD","GET");path=env.get("PATH_INFO","/")
        def send(status,body,kind="application/json; charset=utf-8"):
            if not isinstance(body,bytes):body=json.dumps(body,allow_nan=False).encode()
            start(status,[("Content-Type",kind),("Content-Length",str(len(body))),("Cache-Control","no-store"),("X-Content-Type-Options","nosniff"),("Referrer-Policy","no-referrer"),("X-Frame-Options","DENY"),("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")])
            return [] if method=="HEAD" else [body]
        try:
            if method in ("GET","HEAD"):
                if path in ("/","/ui.js","/style.css"):
                    name,kind={"/":("index.html","text/html"),"/ui.js":("ui.js","text/javascript"),"/style.css":("style.css","text/css")}[path]
                    return send("200 OK",(ROOT/name).read_bytes(),kind+"; charset=utf-8")
                if path=="/health":return send("200 OK",{"status":"ok","edition":"04","records":report["accepted"],"model":"TF-IDF + logistic regression","generation":"extractive"})
                if path=="/api/overview":return send("200 OK",{"data":report,"evaluation":agent.evaluate(),"knowledge_documents":10,"model":"Locally trained NLP; no generative LLM connected"})
                if path=="/api/quiz":return send("200 OK",public_questions())
                return send("404 Not Found",{"error":"Not found"})
            if method=="POST" and path in ("/api/ask","/api/grade"):
                if env.get("CONTENT_TYPE","").split(";")[0].strip().lower()!="application/json":return send("415 Unsupported Media Type",{"error":"Expected JSON"})
                try:n=int(env.get("CONTENT_LENGTH","0"))
                except ValueError:n=0
                if not 0<n<=4096:return send("413 Payload Too Large",{"error":"Payload limit 4096 bytes"})
                try:data=json.loads(env["wsgi.input"].read(n))
                except (ValueError,UnicodeError):return send("400 Bad Request",{"error":"Invalid JSON"})
                if not isinstance(data,dict):return send("400 Bad Request",{"error":"Expected object"})
                result=agent.ask(data.get("question")) if path=="/api/ask" else grade(data.get("answers"))
                return send("200 OK",result)
            return send("405 Method Not Allowed",{"error":"Method not allowed"})
        except ValueError as e:return send("400 Bad Request",{"error":str(e)})
        except Exception:return send("500 Internal Server Error",{"error":"Unexpected server error"})
    return app
class TimeoutHandler(WSGIRequestHandler):
    timeout=10
def smoke(app):
    with make_server("127.0.0.1",0,app,handler_class=TimeoutHandler) as server:
        t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            root="http://127.0.0.1:"+str(server.server_port)
            for route in ("/","/health","/api/overview","/api/quiz","/ui.js","/style.css"):
                with urllib.request.urlopen(root+route,timeout=5) as r:assert r.status==200
            for route,payload in [("/api/ask",{"question":"total revenue"}),("/api/grade",{"answers":{"0":1}})]:
                req=urllib.request.Request(root+route,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"})
                with urllib.request.urlopen(req,timeout=5) as r:
                    data=json.load(r);assert r.status==200
                    assert (data.get("status")=="ok" if route.endswith("ask") else data["correct"]==1)
            print("STARTUP_SMOKE eight loopback HTTP endpoints passed",flush=True)
        finally:server.shutdown();t.join()
if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="nexus04-") as d:
        db=Path(d)/"analytics.sqlite";report=build_db(db);agent=Analyst(db);app=application_for(agent,report)
        print("NEXUS04_EVALUATION",json.dumps(agent.evaluate()),flush=True);smoke(app)
        with make_server("0.0.0.0",int(os.environ.get("PORT","8000")),app,handler_class=TimeoutHandler) as server:
            print("NEXUS04 ready",flush=True);server.serve_forever()
