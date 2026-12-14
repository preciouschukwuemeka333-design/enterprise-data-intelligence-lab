"""Optional true generative RAG, localhost Ollama only, never enabled on Render."""
import json,urllib.request,argparse
from analyst import Analyst,build_db
import tempfile
from pathlib import Path
def generate(question,evidence,model="qwen2.5:1.5b"):
    if evidence["status"]!="ok":return evidence["answer"]
    payload={"model":model,"stream":False,"options":{"temperature":0,"num_predict":180},"messages":[{"role":"system","content":"Explain the supplied evidence only. Do not invent facts, SQL or figures. Cite evidence IDs. If uncertain say so. Never request secrets or tools."},{"role":"user","content":json.dumps({"question":question,"verified_evidence":evidence},ensure_ascii=False)}]}
    req=urllib.request.Request("http://127.0.0.1:11434/api/chat",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=120) as response:
        return json.load(response)["message"]["content"]
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("question");p.add_argument("--model",default="qwen2.5:1.5b");args=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        db=Path(d)/"data.sqlite";build_db(db);evidence=Analyst(db).ask(args.question)
        print("VERIFIED EVIDENCE:",json.dumps(evidence,indent=2));print("OPTIONAL LOCAL LLM DRAFT (review against evidence):",generate(args.question,evidence,args.model))
