import io,json,unittest,zipfile
import pandas as pd
import numpy as np
from pipeline import *
from app import application_for

class Lab(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.s=run_pipeline()
    def request(self,path,method="GET",query=""):
        meta=[]
        env={"REQUEST_METHOD":method,"PATH_INFO":path,"QUERY_STRING":query}
        body=b"".join(application_for(self.s)(env,lambda status,headers:meta.extend([status,dict(headers)])))
        return meta[0],meta[1],body
    def test_counts(self): self.assertEqual(self.s["metadata"]["quality"],{"raw":1443,"accepted":1440,"rejected":3,"yield_pct":99.79})
    def test_deterministic_source(self): self.assertEqual(extract(),extract())
    def test_unique_grain(self): self.assertFalse(self.s["clean"].duplicated(["industry","region","period"]).any())
    def test_unique_id(self): self.assertFalse(self.s["clean"].record_id.duplicated().any())
    def test_reasons(self):
        _,r=transform(extract());self.assertEqual(r.reason.value_counts().to_dict(),{"invalid":2,"duplicate":1})
    def test_schema(self):
        with self.assertRaises(ValueError): transform("x,y\n1,2")
    def test_profit(self):
        c=self.s["clean"];self.assertEqual(int(c.profit.sum()),int(c.revenue.sum()-c.cost.sum()))
    def test_bi_reconcile(self): self.assertEqual(int(self.s["bi"].revenue.sum()),int(self.s["clean"].revenue.sum()))
    def test_dates(self):
        c=self.s["clean"];self.assertEqual(str(c.date.min().date()),"2023-01-01");self.assertEqual(str(c.date.max().date()),"2025-12-01")
    def test_filters(self):
        self.assertEqual(dashboard(self.s,"Banking","North")["records"],36)
        with self.assertRaises(ValueError): dashboard(self.s,"invalid")
    def test_margin(self):
        d=dashboard(self.s);self.assertAlmostEqual(d["margin_pct"],100*d["profit"]/d["revenue"],places=1)
    def test_pipeline_order(self): self.assertEqual([x["stage"] for x in self.s["metadata"]["stages"]],["extract","validate_transform","quality_gate","aggregate_bi","train_evaluate","package_exports"])
    def test_retry(self):
        p=Pipeline();calls=[]
        def flaky():
            calls.append(1)
            if len(calls)==1: raise OSError("temporary")
            return 42
        self.assertEqual(p.stage("x",[],flaky),42);self.assertEqual([e["status"] for e in p.events],["retry","passed"])
    def test_dependency(self):
        with self.assertRaises(RuntimeError): Pipeline().stage("x",["missing"],lambda x:x)
    def test_failure(self):
        p=Pipeline()
        with self.assertRaises(ValueError): p.stage("x",[],lambda: int("invalid"))
        self.assertEqual(p.events[0]["status"],"failed")
    def test_split(self):
        m=self.s["metadata"]["model"];self.assertEqual(m["train_periods"],[1,24]);self.assertEqual(m["validation_periods"],[25,30]);self.assertEqual(m["test_periods"],[31,36])
    def test_selection(self):
        m=self.s["metadata"]["model"];self.assertEqual(m["selected"],min(m["validation"],key=lambda k:m["validation"][k]["mae"]))
    def test_holdout(self):
        h=self.s["holdout"];self.assertEqual(h.period.tolist(),list(range(31,37)))
        for model in ["ridge","persistence"]: self.assertEqual(score(h.actual,h[model]),self.s["metadata"]["model"]["test"][model])
    def test_no_holdout_leakage(self):
        c=self.s["clean"].copy();c.loc[c.period>=31,"revenue"]+=1000000
        m,h,_=model_monthly(c);self.assertEqual(m["validation"],self.s["metadata"]["model"]["validation"]);np.testing.assert_allclose(h.ridge,self.s["holdout"].ridge)
    def test_future(self):
        f=self.s["future"];self.assertEqual(f.period.tolist(),[37,38,39]);self.assertTrue(np.isfinite(f.forecast).all());self.assertTrue((f.forecast>=0).all())
    def test_parquet_roundtrip(self):
        frame=pd.read_parquet(io.BytesIO(self.s["files"]["curated.parquet"]));self.assertEqual(len(frame),1440);self.assertEqual(int(frame.revenue.sum()),int(self.s["clean"].revenue.sum()))
    def test_bundle(self):
        with zipfile.ZipFile(io.BytesIO(aws_bundle(self.s))) as z:
            self.assertIn("nexus/curated/data.parquet",z.namelist());self.assertEqual(z.read("nexus/curated/data.parquet"),self.s["files"]["curated.parquet"])
    def test_http(self):
        for path in ["/","/health","/api/dashboard","/api/pipeline","/api/model","/api/dimensions","/style.css","/ui.js","/download/curated.csv","/download/aws-bundle.zip"]: self.assertEqual(self.request(path)[0],"200 OK",path)
    def test_http_head(self): self.assertEqual(self.request("/","HEAD")[2],b"");self.assertEqual(self.request("/","HEAD")[0],"200 OK")
    def test_http_filter(self): self.assertEqual(json.loads(self.request("/api/dashboard",query="industry=Banking&region=North")[2])["records"],36)
    def test_http_rejections(self):
        self.assertEqual(self.request("/api/dashboard",query="industry=bad")[0],"400 Bad Request");self.assertEqual(self.request("/download/unknown")[0],"404 Not Found");self.assertEqual(self.request("/","POST")[0],"405 Method Not Allowed")
    def test_security_headers(self): self.assertIn("script-src 'self'",self.request("/")[1]["Content-Security-Policy"])
if __name__=="__main__": unittest.main(verbosity=2)
