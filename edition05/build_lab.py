"""Build real dbt/DuckDB marts, reconciliation results and portable lab ZIP."""
import csv,io,json,os,subprocess,sys,zipfile,shutil
from pathlib import Path
import duckdb
ROOT=Path(__file__).resolve().parent
sys.path.append(str(ROOT.parent/"edition03"))
from pipeline import run_pipeline,aws_bundle

def prepare():
    out=ROOT/"generated";out.mkdir(exist_ok=True)
    snap=run_pipeline();c=snap["clean"]
    seed=ROOT/"dbt_lab"/"seeds";seed.mkdir(exist_ok=True)
    c[["record_id","industry","region","period","revenue","cost","profit"]].to_csv(seed/"curated.csv",index=False)
    lab=ROOT/"dbt_lab"
    subprocess.run([shutil.which("dbt") or "dbt","build","--profiles-dir",".","--project-dir","."],cwd=lab,check=True)
    results=json.loads((lab/"target"/"run_results.json").read_text())["results"]
    if not results or any(x["status"] not in ("success","pass") for x in results):raise RuntimeError("dbt gate failed")
    with duckdb.connect(str(lab/"nexus.duckdb"),read_only=True) as db:
        rows=db.execute("SELECT * FROM mart_industry ORDER BY revenue DESC").fetchall()
        cols=[x[0] for x in db.description]
        months=db.execute("SELECT * FROM mart_month ORDER BY period").fetchall()
        mc=[x[0] for x in db.description]
        counts=db.execute("SELECT COUNT(*), COUNT(DISTINCT record_id), SUM(revenue), SUM(profit) FROM stg_performance").fetchone()
        scoped=db.execute("SELECT COUNT(*), SUM(revenue), SUM(profit) FROM stg_performance WHERE industry='Banking' AND region='North' AND period BETWEEN 13 AND 24").fetchone()
    expected={"records":int(counts[0]),"unique_records":int(counts[1]),"revenue":int(counts[2]),"profit":int(counts[3]),"margin_pct":round(100*counts[3]/counts[2],2),"industries":len(rows),"months":len(months),"banking_north_2024":{"records":int(scoped[0]),"revenue":int(scoped[1]),"profit":int(scoped[2])}}
    assert expected["records"]==len(c)==1440 and expected["unique_records"]==1440
    assert expected["revenue"]==int(c.revenue.sum()) and expected["profit"]==int(c.profit.sum())
    assert len(rows)==10 and len(months)==36 and scoped[0]==12
    report={"expected":expected,"dbt":{"nodes":len(results),"tests":sum(x["status"]=="pass" for x in results),"successful":sum(x["status"] in ("success","pass") for x in results),"results":[{"name":x["unique_id"],"status":x["status"]} for x in results]},"industries":[dict(zip(cols,r)) for r in rows],"months":[dict(zip(mc,r)) for r in months]}
    (out/"report.json").write_text(json.dumps(report,indent=2))
    for key in ("curated.csv","curated.parquet"):(out/key).write_bytes(snap["files"][key])
    (out/"aws-bundle.zip").write_bytes(aws_bundle(snap))
    (out/"expected.json").write_text(json.dumps(expected,indent=2))
    with zipfile.ZipFile(out/"enterprise-labs.zip","w",zipfile.ZIP_DEFLATED) as z:
        for n in ("curated.csv","curated.parquet","expected.json","aws-bundle.zip"):z.write(out/n,n)
        for f in (ROOT/"labs").glob("*"):
            if f.is_file():z.write(f,f.name)
        for f in lab.rglob("*"):
            if f.is_file() and (f.suffix in (".sql",".yml",".csv")) and not any(p in f.relative_to(lab).parts for p in ("target","logs","dbt_packages")):z.write(f,"dbt_lab/"+f.relative_to(lab).as_posix())
    print("NEXUS05_DBT",json.dumps({"expected":expected,"dbt":report["dbt"]}),flush=True)

if __name__=="__main__":prepare()
