"""NEXUS Reference Edition 02: reproducible CSV -> Python -> SQLite ETL."""
import csv
import io
import math
import os
import sqlite3
import time
from pathlib import Path

INDUSTRIES = ("Banking","Telecommunications","Healthcare","Retail","Manufacturing","Insurance","Logistics","Energy","Technology","Hospitality")
REGIONS = ("North","South","East","West")
FIELDS = ("id","industry","month","region","revenue","cost","customers","incidents")
SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE dim_industry (industry_id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
CREATE TABLE dim_region (region_id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
CREATE TABLE dim_month (month_id INTEGER PRIMARY KEY CHECK(month_id BETWEEN 1 AND 12), month_name TEXT NOT NULL);
CREATE TABLE fact_performance (
 record_id TEXT PRIMARY KEY, industry_id INTEGER NOT NULL REFERENCES dim_industry,
 region_id INTEGER NOT NULL REFERENCES dim_region, month_id INTEGER NOT NULL REFERENCES dim_month,
 revenue INTEGER NOT NULL CHECK(revenue>=0), cost INTEGER NOT NULL CHECK(cost>=0),
 customers INTEGER NOT NULL CHECK(customers>=0), incidents INTEGER NOT NULL CHECK(incidents>=0),
 UNIQUE(industry_id,region_id,month_id));
CREATE TABLE etl_rejects (source_row INTEGER PRIMARY KEY, record_id TEXT, reason TEXT NOT NULL);
CREATE TABLE etl_runs (run_id INTEGER PRIMARY KEY, raw_count INTEGER NOT NULL, accepted_count INTEGER NOT NULL, rejected_count INTEGER NOT NULL);
CREATE INDEX fact_month_industry ON fact_performance(month_id,industry_id);
CREATE VIEW analytics AS SELECT f.record_id,i.name AS industry,r.name AS region,f.month_id AS month,
 f.revenue,f.cost,f.revenue-f.cost AS profit,f.customers,f.incidents
 FROM fact_performance f JOIN dim_industry i USING(industry_id) JOIN dim_region r USING(region_id);
"""
EXAMPLES = {
 "KPI aggregation": "SELECT industry, SUM(revenue) AS revenue, SUM(profit) AS profit, ROUND(100.0*SUM(profit)/NULLIF(SUM(revenue),0),2) AS margin_pct FROM analytics GROUP BY industry ORDER BY revenue DESC",
 "CTE and ranking": "WITH totals AS (SELECT industry, SUM(profit) AS profit FROM analytics GROUP BY industry) SELECT industry, profit, DENSE_RANK() OVER(ORDER BY profit DESC) AS profit_rank FROM totals ORDER BY profit_rank",
 "Monthly growth / LAG": "WITH monthly AS (SELECT month, SUM(revenue) AS revenue FROM analytics GROUP BY month) SELECT month,revenue, LAG(revenue) OVER(ORDER BY month) AS prior_revenue, ROUND(100.0*(revenue-LAG(revenue) OVER(ORDER BY month))/NULLIF(LAG(revenue) OVER(ORDER BY month),0),2) AS growth_pct FROM monthly ORDER BY month",
 "Moving average": "WITH monthly AS (SELECT month,SUM(revenue) AS revenue FROM analytics GROUP BY month) SELECT month,revenue,ROUND(AVG(revenue) OVER(ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW),2) AS moving_avg FROM monthly ORDER BY month",
 "Star-schema joins": "SELECT i.name AS industry,r.name AS region,m.month_name,SUM(f.revenue) AS revenue FROM fact_performance f JOIN dim_industry i USING(industry_id) JOIN dim_region r USING(region_id) JOIN dim_month m USING(month_id) GROUP BY i.name,r.name,m.month_id ORDER BY i.name,r.name,m.month_id",
 "Data quality": "SELECT reason, COUNT(*) AS rejected FROM etl_rejects GROUP BY reason ORDER BY reason"
}
EXPORTS = {"analytics":"SELECT * FROM analytics ORDER BY month,industry,region",
 "fact_performance":"SELECT * FROM fact_performance ORDER BY record_id",
 "dim_industry":"SELECT * FROM dim_industry ORDER BY industry_id",
 "dim_region":"SELECT * FROM dim_region ORDER BY region_id",
 "dim_month":"SELECT * FROM dim_month ORDER BY month_id",
 "etl_rejects":"SELECT * FROM etl_rejects ORDER BY source_row"}

def source_csv():
    rows=[]
    for i,industry in enumerate(INDUSTRIES):
        for m in range(1,13):
            for r,region in enumerate(REGIONS):
                revenue=100000+i*17000+m*4000+r*8000+((i*31+m*17+r*13)%11)*1000
                cost=(revenue*(580+((i+m+r)%7)*35)+500)//1000
                rows.append(dict(zip(FIELDS,(f"{i}-{m}-{r}",industry,m,region,revenue,cost,200+i*22+m*9+r*13,(i*7+m*3+r)%19))))
    rows += [rows[0].copy(),dict(rows[1],id="bad",revenue=-10),dict(rows[2],id="missing",region="")]
    out=io.StringIO(newline="")
    writer=csv.DictWriter(out,fieldnames=FIELDS);writer.writeheader();writer.writerows(rows)
    return out.getvalue()

def transform(source):
    reader=csv.DictReader(io.StringIO(source))
    if tuple(reader.fieldnames or ())!=FIELDS:
        raise ValueError("unexpected CSV header")
    accepted=[];rejected=[];keys=set();grains=set()
    for n,row in enumerate(reader,2):
        record=row.get("id") or ""
        try:
            if None in row or not record or len(record)>100 or row["industry"] not in INDUSTRIES or row["region"] not in REGIONS:
                raise ValueError()
            month=int(row["month"])
            values=tuple(int(row[k]) for k in FIELDS[4:])
            if not 1<=month<=12 or any(v<0 or v>10**12 for v in values):
                raise ValueError()
        except (ValueError,TypeError,KeyError):
            rejected.append((n,record,"invalid"));continue
        grain=(INDUSTRIES.index(row["industry"])+1,REGIONS.index(row["region"])+1,month)
        if record in keys or grain in grains:
            rejected.append((n,record,"duplicate"));continue
        keys.add(record);grains.add(grain)
        accepted.append((record,*grain,*values))
    return accepted,rejected

def build(path, source=None):
    """Load an isolated staging database then replace target only on success."""
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+".staging")
    tmp.unlink(missing_ok=True)
    accepted,rejected=transform(source_csv() if source is None else source)
    db=sqlite3.connect(tmp)
    try:
        db.executescript(SCHEMA)
        with db:
            db.executemany("INSERT INTO dim_industry VALUES (?,?)",enumerate(INDUSTRIES,1))
            db.executemany("INSERT INTO dim_region VALUES (?,?)",enumerate(REGIONS,1))
            db.executemany("INSERT INTO dim_month VALUES (?,?)",enumerate(("Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"),1))
            db.executemany("INSERT INTO fact_performance VALUES (?,?,?,?,?,?,?,?)",accepted)
            db.executemany("INSERT INTO etl_rejects VALUES (?,?,?)",rejected)
            db.execute("INSERT INTO etl_runs VALUES (1,?,?,?)",(len(accepted)+len(rejected),len(accepted),len(rejected)))
            if db.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("foreign key validation failed")
    except Exception:
        db.close();tmp.unlink(missing_ok=True);raise
    db.close();os.replace(tmp,path)
    return {"raw":len(accepted)+len(rejected),"accepted":len(accepted),"rejected":len(rejected)}

TABLES={"dim_industry","dim_region","dim_month","fact_performance","analytics","etl_rejects","etl_runs"}
FUNCTIONS={"sum","avg","count","min","max","round","nullif","coalesce","ifnull","abs","lower","upper","length","substr","rank","dense_rank","row_number","lag","lead","total","typeof"}
def authorize(action,arg1,arg2,dbname,source):
    if action==sqlite3.SQLITE_SELECT: return sqlite3.SQLITE_OK
    if action==sqlite3.SQLITE_READ and (dbname=="main" or (dbname is None and arg2=="")) and arg1 in TABLES: return sqlite3.SQLITE_OK
    if action==sqlite3.SQLITE_FUNCTION and (arg2 or "").lower() in FUNCTIONS: return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY

def run_query(path,sql,limit=200):
    if not isinstance(sql,str) or not sql.strip() or len(sql)>4000:
        raise ValueError("SQL must contain 1–4000 characters.")
    db=sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True)
    try:
        db.execute("PRAGMA query_only=ON")
        db.set_authorizer(authorize)
        if hasattr(db,"setlimit"):
            db.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH,16000)
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH,100000)
            db.setlimit(sqlite3.SQLITE_LIMIT_COLUMN,64)
        deadline=time.monotonic()+0.5
        steps=[0]
        def budget():
            steps[0]+=1
            return int(steps[0]>1000 or time.monotonic()>deadline)
        db.set_progress_handler(budget,1000)
        cur=db.execute(sql)
        if cur.description is None: raise ValueError("Only read-only queries are supported.")
        columns=[c[0] for c in cur.description]
        rows=cur.fetchmany(limit+1)
        return {"columns":columns,"rows":rows[:limit],"truncated":len(rows)>limit}
    except sqlite3.Error as exc:
        raise ValueError("Query rejected: "+str(exc)) from None
    finally:
        db.close()

def export_csv(path,name):
    if name not in EXPORTS: raise ValueError("Unknown export")
    result=run_query(path,EXPORTS[name],1000)
    if result["truncated"]: raise ValueError("Export exceeds limit")
    out=io.StringIO(newline="");writer=csv.writer(out);writer.writerow(result["columns"]);writer.writerows(result["rows"])
    return out.getvalue()

def summary(path):
    values=run_query(path,"SELECT COUNT(*),SUM(revenue),SUM(profit),ROUND(100.0*SUM(profit)/NULLIF(SUM(revenue),0),2) FROM analytics")["rows"][0]
    quality=run_query(path,"SELECT raw_count,accepted_count,rejected_count FROM etl_runs")["rows"][0]
    monthly=run_query(path,"SELECT month,SUM(revenue),SUM(profit) FROM analytics GROUP BY month ORDER BY month")["rows"]
    return dict(zip(("records","revenue","profit","margin_pct"),values))|{"raw":quality[0],"accepted":quality[1],"rejected":quality[2],"monthly":monthly}

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--db",default="warehouse.sqlite")
    parser.add_argument("--source",help="CSV file with the documented schema")
    args=parser.parse_args()
    print(build(args.db,Path(args.source).read_text(encoding="utf-8") if args.source else None))
