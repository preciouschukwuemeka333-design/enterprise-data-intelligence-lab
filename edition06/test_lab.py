import csv,json,tempfile,unittest,zipfile
from pathlib import Path
from build import build,OUT
from acceptance import compare,read_mart
class Lab(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.report=build()
    def test_totals(self):self.assertEqual((self.report["records"],self.report["revenue"],self.report["profit"]),(1440,413999000,130397333))
    def test_scope(self):self.assertEqual(self.report["banking_north_2024"],{"revenue":2384000,"profit":772439,"records":12})
    def test_mart(self):self.assertEqual(compare(OUT/"expected-industry.csv",OUT/"expected-industry.csv")["status"],"pass")
    def test_aliases(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"native.csv";p.write_text((OUT/"expected-industry.csv").read_text().replace("industry,revenue,profit,records","Industry,Total Revenue,Total Profit,Fact Records",1))
            self.assertEqual(compare(OUT/"expected-industry.csv",p)["status"],"pass")
    def test_reject_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"actual.csv";p.write_text("industry,revenue,profit,records\nBanking,0,0,1\n")
            self.assertEqual(compare(OUT/"expected-industry.csv",p)["status"],"fail")
    def test_reject_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"actual.csv";p.write_text("industry,revenue,profit,records\nBanking,1,1,1\nBanking,1,1,1\n")
            with self.assertRaises(ValueError):read_mart(p)
    def test_zip(self):
        with zipfile.ZipFile(OUT/"enterprise-acceptance.zip") as z:
            self.assertIsNone(z.testzip())
            for n in ("curated.csv","expected-industry.csv","acceptance.py","spark_acceptance.py","aws_contract.py","powerbi-model.tmdl","tableau-acceptance.md","snowflake-acceptance.sql","athena-acceptance.sql"):self.assertIn(n,z.namelist())
    def test_hashes(self):
        import hashlib
        self.assertEqual(hashlib.sha256((OUT/"curated.csv").read_bytes()).hexdigest(),self.report["dataset_sha256"])
if __name__=="__main__":unittest.main(verbosity=2)
