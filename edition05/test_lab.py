import csv,io,json,unittest,zipfile,tempfile
from pathlib import Path
from llm import Gateway,generate,ProviderError
from app import application_for,smoke,GEN
from analyst import Analyst,build_db
class FakeResponse(io.BytesIO):
    pass
class Lab(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();db=Path(cls.temp.name)/"lab.sqlite";build_db(db);cls.agent=Analyst(db)
        cls.report=json.loads((GEN/"report.json").read_text())
        cls.env={"NEXUS_LLM_ENABLED":"yes","NEXUS_LLM_TOKEN":"x"*32,"GROQ_API_KEY":"test-only","GROQ_MODEL":"test-model"}
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def fake(self,req,timeout):
        self.assertEqual(req.full_url,"https://api.groq.com/openai/v1/chat/completions")
        self.assertEqual(req.get_header("Authorization"),"Bearer test-only")
        payload=json.loads(req.data);self.assertIn("verified_evidence",payload["messages"][1]["content"]);self.assertNotIn("test-only",str(payload))
        self.assertEqual(payload["max_completion_tokens"],400);self.assertNotIn("tools",payload)
        return FakeResponse(b'{"model":"test-model","choices":[{"message":{"content":"Mock provider draft"}}],"usage":{"total_tokens":20}}')
    def req(self,path,method="GET",payload=None,header="",gateway=None):
        raw=json.dumps(payload).encode() if payload is not None else b"";meta=[]
        env={"PATH_INFO":path,"REQUEST_METHOD":method,"CONTENT_TYPE":"application/json","CONTENT_LENGTH":str(len(raw)),"wsgi.input":io.BytesIO(raw),"HTTP_AUTHORIZATION":header}
        body=b"".join(application_for(self.agent,gateway or Gateway({}),self.report)(env,lambda s,h:meta.extend([s,dict(h)])))
        return meta[0],meta[1],body
    def test_counts(self):
        e=self.report["expected"];self.assertEqual((e["records"],e["unique_records"],e["industries"],e["months"]),(1440,1440,10,36))
    def test_dbt_build(self):
        d=self.report["dbt"];self.assertEqual(d["successful"],d["nodes"]);self.assertGreaterEqual(d["tests"],9)
    def test_reconcile(self):
        e=self.report["expected"];self.assertEqual(sum(x["revenue"] for x in self.report["industries"]),e["revenue"]);self.assertEqual(sum(x["profit"] for x in self.report["months"]),e["profit"])
    def test_csv(self):
        with open(GEN/"curated.csv",newline="") as f:r=list(csv.DictReader(f))
        self.assertEqual(len(r),1440);self.assertEqual(sum(int(x["revenue"]) for x in r),self.report["expected"]["revenue"])
    def test_scope(self):
        e=self.agent.ask("total revenue for Banking in North in 2024");self.assertEqual(e["status"],"ok")
        self.assertEqual(e["result"]["rows"][0],(self.report["expected"]["banking_north_2024"]["revenue"],12))
    def test_zip(self):
        with zipfile.ZipFile(GEN/"enterprise-labs.zip") as z:
            self.assertIsNone(z.testzip())
            for n in ("curated.csv","curated.parquet","expected.json","powerquery.m","measures.dax","tableau-calculations.txt","snowflake.sql","spark_lab.py","dbt_lab/seeds/curated.csv","dbt_lab/models/mart_month.sql","aws-bundle.zip"):self.assertIn(n,z.namelist())
    def test_disabled(self):
        g=Gateway({});self.assertFalse(g.enabled);self.assertFalse(g.authorized("Bearer anything"))
        self.assertEqual(self.req("/api/generate","POST",{"question":"total revenue"})[0],"403 Forbidden")
    def test_token(self):
        g=Gateway(self.env,self.fake);self.assertTrue(g.enabled);self.assertFalse(g.authorized("Bearer bad"));self.assertTrue(g.authorized("Bearer "+"x"*32))
    def test_adapter_mock(self):
        r=generate("total revenue",self.agent.ask("total revenue"),"test-only","test-model",self.fake);self.assertEqual(r["status"],"generated_unverified");self.assertEqual(r["usage"]["total_tokens"],20)
    def test_limit(self):
        g=Gateway(self.env,self.fake);e=self.agent.ask("total revenue")
        for _ in range(5):g.complete("Bearer "+"x"*32,"total revenue",e)
        with self.assertRaises(ProviderError):g.complete("Bearer "+"x"*32,"total revenue",e)
    def test_no_evidence(self):
        with self.assertRaises(ValueError):generate("drop table",{"status":"blocked"},"test-only","test-model",self.fake)
    def test_provider_error(self):
        def malformed(*args,**kwargs):return FakeResponse(b'{}')
        with self.assertRaises(ProviderError):generate("total revenue",self.agent.ask("total revenue"),"test-only","test-model",malformed)
    def test_generate_mock_http(self):
        g=Gateway(self.env,self.fake);s,h,b=self.req("/api/generate","POST",{"question":"total revenue"},"Bearer "+"x"*32,g);self.assertEqual(s,"200 OK");self.assertEqual(json.loads(b)["generation"]["status"],"generated_unverified")
    def test_blocked_generate(self):
        g=Gateway(self.env,self.fake);self.assertEqual(self.req("/api/generate","POST",{"question":"drop table analytics"},"Bearer "+"x"*32,g)[0],"400 Bad Request");self.assertEqual(g.count,0)
    def test_api(self):
        for path in ("/","/health","/api/report","/api/llm-status","/download/expected.json","/ui.js","/style.css"):self.assertEqual(self.req(path)[0],"200 OK")
        self.assertEqual(self.req("/download/unknown")[0],"404 Not Found")
        self.assertEqual(self.req("/","HEAD")[2],b"")
    def test_evidence(self):
        s,h,b=self.req("/api/evidence","POST",{"question":"total revenue"});self.assertEqual(s,"200 OK");self.assertEqual(json.loads(b)["status"],"ok");self.assertIn("script-src 'self'",h["Content-Security-Policy"])
    def test_invalid(self):self.assertEqual(self.req("/api/evidence","POST",{"question":None})[0],"400 Bad Request")
    def test_http_smoke(self):smoke(application_for(self.agent,Gateway({}),self.report))
if __name__=="__main__":unittest.main(verbosity=2)
