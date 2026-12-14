"""Real PostgreSQL integration in an isolated CI container, no external service or paid DB."""
import csv,json,os,sys
from pathlib import Path
import psycopg
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"edition06"))
from acceptance import compare
base=ROOT/"edition06/public/download"
with psycopg.connect(os.environ["NEXUS_TEST_DSN"]) as conn:
    with conn.cursor() as cur:
        cur.execute("CREATE TEMP TABLE performance(record_id text PRIMARY KEY, industry text NOT NULL, region text NOT NULL, period int NOT NULL, revenue bigint NOT NULL, cost bigint NOT NULL, profit bigint NOT NULL, year int NOT NULL, UNIQUE(industry,region,period), CHECK(profit=revenue-cost))")
        with cur.copy("COPY performance FROM STDIN") as cp:
            with (base/"curated.csv").open() as f:
                for r in csv.DictReader(f):cp.write_row((r["record_id"],r["industry"],r["region"],int(r["period"]),int(r["revenue"]),int(r["cost"]),int(r["profit"]),int(r["year"])))
        cur.execute("SELECT COUNT(*), COUNT(DISTINCT record_id),SUM(revenue),SUM(profit) FROM performance")
        assert cur.fetchone()==(1440,1440,413999000,130397333)
        cur.execute("SELECT industry,SUM(revenue),SUM(profit),COUNT(*) FROM performance GROUP BY industry ORDER BY industry")
        rows=cur.fetchall()
        out=ROOT/"postgres-mart.csv"
        with out.open("w",newline="") as f:
            w=csv.writer(f);w.writerow(["industry","revenue","profit","records"]);w.writerows(rows)
        result=compare(base/"expected-industry.csv",out);assert result["status"]=="pass",result
        cur.execute("SELECT SUM(revenue),SUM(profit),COUNT(*) FROM performance WHERE industry=%s AND region=%s AND year=%s",("Banking","North",2024))
        assert cur.fetchone()==(2384000,772439,12)
        print("NEXUS07_POSTGRES "+json.dumps(result))
