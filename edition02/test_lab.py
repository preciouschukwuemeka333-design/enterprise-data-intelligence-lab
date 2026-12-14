import csv,io,json,sqlite3,tempfile,unittest
from pathlib import Path
from warehouse import *
from app import application_for

class Lab(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=Path(self.tmp.name)/"warehouse.sqlite"
        self.report=build(self.db)
    def tearDown(self): self.tmp.cleanup()
    def q(self,sql,limit=200): return run_query(self.db,sql,limit)
    def request(self,path,method="GET",body=b"",content_type="application/json"):
        meta=[]
        env={"REQUEST_METHOD":method,"PATH_INFO":path,"CONTENT_LENGTH":str(len(body)),"CONTENT_TYPE":content_type,"wsgi.input":io.BytesIO(body)}
        response=b"".join(application_for(self.db)(env,lambda status,headers:meta.extend([status,dict(headers)])))
        return meta[0],meta[1],response
    def test_counts(self): self.assertEqual(self.report,{"raw":483,"accepted":480,"rejected":3})
    def test_source_deterministic(self): self.assertEqual(source_csv(),source_csv())
    def test_duplicate(self): self.assertEqual(self.q("SELECT COUNT(*) FROM etl_rejects WHERE reason='duplicate'")["rows"],[(1,)])
    def test_invalid(self): self.assertEqual(self.q("SELECT COUNT(*) FROM etl_rejects WHERE reason='invalid'")["rows"],[(2,)])
    def test_dimension_counts(self):
        for table,n in [("dim_industry",10),("dim_region",4),("dim_month",12)]: self.assertEqual(self.q("SELECT COUNT(*) FROM "+table)["rows"],[(n,)])
    def test_fk(self):
        with sqlite3.connect(self.db) as c: self.assertEqual(c.execute("PRAGMA foreign_key_check").fetchall(),[])
    def test_reconcile(self):
        rows,_=transform(source_csv());s=summary(self.db)
        self.assertEqual(s["revenue"],sum(r[4] for r in rows))
        self.assertEqual(s["profit"],sum(r[4]-r[5] for r in rows))
        self.assertEqual(sum(m[1] for m in s["monthly"]),s["revenue"])
    def test_examples(self):
        for name,sql in EXAMPLES.items():
            with self.subTest(name=name): self.assertTrue(self.q(sql)["rows"])
    def test_lag(self): self.assertIsNone(self.q(EXAMPLES["Monthly growth / LAG"])["rows"][0][2])
    def test_rank(self): self.assertEqual(self.q(EXAMPLES["CTE and ranking"])["rows"][0][2],1)
    def test_grain(self): self.assertEqual(self.q("SELECT COUNT(*) FROM (SELECT industry_id,region_id,month_id FROM fact_performance GROUP BY 1,2,3)")["rows"],[(480,)])
    def test_export(self):
        for name in EXPORTS:
            self.assertTrue(list(csv.reader(io.StringIO(export_csv(self.db,name)))))
        self.assertEqual(len(list(csv.DictReader(io.StringIO(export_csv(self.db,"analytics"))))),480)
    def test_limit(self):
        r=self.q("SELECT * FROM analytics",10);self.assertEqual(len(r["rows"]),10);self.assertTrue(r["truncated"])
    def test_mutation_blocked(self):
        for sql in ["DELETE FROM fact_performance","DROP TABLE fact_performance","UPDATE fact_performance SET revenue=0","INSERT INTO etl_runs VALUES(2,0,0,0)","CREATE TABLE x(a)"]:
            with self.subTest(sql=sql),self.assertRaises(ValueError): self.q(sql)
        self.assertEqual(summary(self.db)["records"],480)
    def test_attach_and_pragma_blocked(self):
        for sql in ["ATTACH DATABASE ':memory:' AS x","PRAGMA query_only=OFF","SELECT * FROM sqlite_master","SELECT load_extension('x')","SELECT randomblob(1000000)","SELECT 1; SELECT 2"]:
            with self.subTest(sql=sql),self.assertRaises(ValueError): self.q(sql)
    def test_recursive_blocked(self):
        with self.assertRaises(ValueError): self.q("WITH RECURSIVE x(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM x) SELECT * FROM x")
    def test_query_length(self):
        with self.assertRaises(ValueError): self.q("x"*4001)
    def test_invalid_header_preserves_db(self):
        with self.assertRaises(ValueError): build(self.db,"bad,header\n1,2")
        self.assertEqual(summary(self.db)["records"],480)
    def test_idempotent_rebuild(self): self.assertEqual(build(self.db),self.report);self.assertEqual(summary(self.db)["records"],480)
    def test_http_health(self):
        status,headers,body=self.request("/health");self.assertEqual(status,"200 OK");self.assertEqual(json.loads(body)["records"],480);self.assertEqual(headers["X-Content-Type-Options"],"nosniff")
    def test_http_page(self):
        status,headers,body=self.request("/");self.assertEqual(status,"200 OK");self.assertIn(b"Advanced SQL",body);self.assertIn("script-src 'self'",headers["Content-Security-Policy"])
    def test_http_assets(self):
        for p in ["/ui.js","/style.css"]: self.assertEqual(self.request(p)[0],"200 OK")
    def test_http_query(self):
        status,_,body=self.request("/api/query","POST",b'{"sql":"SELECT COUNT(*) FROM analytics"}');self.assertEqual(status,"200 OK");self.assertEqual(json.loads(body)["rows"],[[480]])
    def test_http_bad_query(self): self.assertEqual(self.request("/api/query","POST",b'{"sql":"DROP TABLE analytics"}')[0],"400 Bad Request")
    def test_http_invalid_payload(self):
        for payload in [b'[]',b'{',b'{"sql":null}']: self.assertEqual(self.request("/api/query","POST",payload)[0],"400 Bad Request")
        self.assertEqual(self.request("/api/query","POST",b'{"sql":"SELECT 1"}',"text/plain")[0],"415 Unsupported Media Type")
        self.assertEqual(self.request("/api/query","POST",b'x'*8193)[0],"413 Payload Too Large")
    def test_http_csv(self):
        status,headers,body=self.request("/bi/analytics.csv");self.assertEqual(status,"200 OK");self.assertEqual(len(list(csv.DictReader(io.StringIO(body.decode())))),480);self.assertIn("attachment",headers["Content-Disposition"])
    def test_http_unknown(self): self.assertEqual(self.request("/bi/unknown.csv")[0],"404 Not Found")

if __name__=="__main__": unittest.main(verbosity=2)
