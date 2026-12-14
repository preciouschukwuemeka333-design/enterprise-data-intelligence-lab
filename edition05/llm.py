"""Real Groq API adapter, disabled unless explicitly configured; drafts are not trusted."""
import json,os,urllib.request,urllib.error,hmac,threading,time
from datetime import date,timezone,datetime
from pathlib import Path

URL="https://api.groq.com/openai/v1/chat/completions"
class ProviderError(Exception):pass

def generate(question,evidence,key,model,transport=None):
    if evidence.get("status")!="ok":raise ValueError("Verified evidence required before generation.")
    if not key or not model:raise ValueError("Provider configuration missing.")
    # Grounded evidence is deliberately bounded. No secrets or model-generated tools/SQL.
    context={"answer":evidence["answer"],"sources":evidence.get("sources",[])[:2],"result":evidence.get("result"),"intent":evidence.get("intent")}
    payload={"model":model,"temperature":0,"max_completion_tokens":400,"messages":[{"role":"system","content":"You are an educational analytics assistant. Explain only the supplied evidence. Cite source IDs when present. Do not invent figures, facts, or SQL. If uncertain state it. Your response is an untrusted draft. No tools are available."},{"role":"user","content":json.dumps({"question":question,"verified_evidence":context},ensure_ascii=False)}]}
    req=urllib.request.Request(URL,data=json.dumps(payload).encode(),headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"})
    try:
        with (transport or urllib.request.urlopen)(req,timeout=25) as r:
            data=json.loads(r.read(200000))
        draft=data["choices"][0]["message"]["content"]
        if not isinstance(draft,str) or not draft.strip():raise ProviderError("Provider returned no text.")
        usage=data.get("usage") or {}
        return {"draft":draft[:12000],"model":data.get("model",model),"usage":{k:v for k,v in usage.items() if k in ("prompt_tokens","completion_tokens","total_tokens") and isinstance(v,int)},"provider":"Groq","status":"generated_unverified"}
    except urllib.error.HTTPError as e:
        raise ProviderError("Provider HTTP "+str(e.code)+"; no automatic retry.") from None
    except (OSError,ValueError,KeyError,IndexError,TypeError) as e:
        raise ProviderError("Provider unavailable or malformed response; no automatic retry.") from None

class Gateway:
    def __init__(self,env=None,transport=None):
        self.env=os.environ if env is None else env;self.transport=transport
        self.lock=threading.Lock();self.day=None;self.count=0
    @property
    def enabled(self):
        return self.env.get("NEXUS_LLM_ENABLED")=="yes" and bool(self.env.get("GROQ_API_KEY")) and len(self.env.get("NEXUS_LLM_TOKEN",""))>=24 and bool(self.env.get("GROQ_MODEL"))
    def authorized(self,header):
        if not self.enabled or not isinstance(header,str) or len(header)>512:return False
        return hmac.compare_digest(header.encode(),("Bearer "+self.env["NEXUS_LLM_TOKEN"]).encode())
    def complete(self,header,question,evidence):
        if not self.authorized(header):raise PermissionError("LLM is disabled or authorization failed.")
        if evidence.get("status")!="ok":raise ValueError("No verified evidence.")
        with self.lock:
            today=datetime.now(timezone.utc).date()
            if self.day!=today:self.day=today;self.count=0
            if self.count>=5:raise ProviderError("Demo limit: five attempted calls per UTC day per process.")
            self.count+=1
        return generate(question,evidence,self.env["GROQ_API_KEY"],self.env["GROQ_MODEL"],self.transport)
