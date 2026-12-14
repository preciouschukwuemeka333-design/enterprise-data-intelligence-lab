"""Owner-run Groq smoke check; never print keys or tokens. No retry."""
import getpass,json,urllib.request,urllib.error
BASE="https://nexus-data-intelligence-edition-05.onrender.com"
def main():
    with urllib.request.urlopen(BASE+"/api/llm-status",timeout=35) as response:
        status=json.load(response)
    if not status.get("configured"):
        print("FAIL: Edition 05 reports provider not configured. Check Render environment and redeploy.")
        return 1
    token=getpass.getpass("Edition 05 owner access token (not API key): ")
    q="total revenue for Banking in North in 2024"
    req=urllib.request.Request(BASE+"/api/generate",data=json.dumps({"question":q}).encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+token})
    try:
        with urllib.request.urlopen(req,timeout=60) as response:data=json.load(response)
    except urllib.error.HTTPError as exc:
        print("FAIL: HTTP",exc.code,"No retry; inspect secure configuration or free quota.")
        return 1
    evidence=data.get("evidence",{});g=data.get("generation",{})
    rows=evidence.get("result",{}).get("rows",[])
    valid=rows==[[2384000,12]]
    generated=g.get("status")=="generated_unverified" and bool(g.get("draft"))
    print(json.dumps({"provider":g.get("provider"),"model":g.get("model"),"sql_evidence_matches":valid,"provider_returned_draft":generated,"usage":g.get("usage",{}),"draft_mentions_expected_revenue":("2384000" in str(g.get("draft","")).replace(",",""))},indent=2))
    if generated: print("Review the actual draft in Edition 05 for unsupported claims. A returned draft is not a factual accuracy guarantee.")
    return 0 if valid and generated else 1
if __name__=="__main__":raise SystemExit(main())
