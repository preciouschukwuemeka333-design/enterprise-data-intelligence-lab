"""Reproducible Pandas data pipeline, chronological ML evaluation and BI export."""
import argparse
import io
import json
import math
import time
import zipfile
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error

INDUSTRIES = ["Banking","Telecommunications","Healthcare","Retail","Manufacturing","Insurance","Logistics","Energy","Technology","Hospitality"]
REGIONS = ["North","South","East","West"]
FIELDS = ["record_id","industry","region","period","revenue","cost","customers","incidents"]

def extract():
    rows=[]
    for i,industry in enumerate(INDUSTRIES):
        for t in range(1,37):
            for r,region in enumerate(REGIONS):
                season=round(10000*math.sin(2*math.pi*(t-1)/12))
                revenue=120000+i*17000+t*4000+r*8000+season+((i*31+t*17+r*13)%11)*1000
                cost=round(revenue*(.58+((i+t+r)%7)*.035))
                rows.append([f"{i}-{t}-{r}",industry,region,t,revenue,cost,200+i*22+t*9+r*13,(i*7+t*3+r)%19])
    rows.extend([rows[0].copy(),["bad","Banking","North",1,-10,10,1,1],["missing","Banking","",1,100,60,1,1]])
    return pd.DataFrame(rows,columns=FIELDS).to_csv(index=False)

def transform(raw):
    df=pd.read_csv(io.StringIO(raw),dtype={"record_id":"string","industry":"string","region":"string"})
    if df.columns.tolist()!=FIELDS: raise ValueError("Unexpected input schema")
    nums=["period","revenue","cost","customers","incidents"]
    for c in nums: df[c]=pd.to_numeric(df[c],errors="coerce")
    valid=(df.record_id.notna() & df.record_id.str.fullmatch(r"[A-Za-z0-9_-]{1,100}",na=False) & df.industry.isin(INDUSTRIES) & df.region.isin(REGIONS))
    for c in nums:
        valid &= df[c].notna() & np.isfinite(df[c]) & df[c].between(0,10**12) & (df[c]%1==0)
    valid &= df.period.between(1,36)
    bad=df.loc[~valid].copy();bad["reason"]="invalid"
    good=df.loc[valid].copy()
    dup=good.duplicated("record_id") | good.duplicated(["industry","region","period"])
    rejected=good.loc[dup].copy();rejected["reason"]="duplicate"
    good=good.loc[~dup].copy()
    for c in nums: good[c]=good[c].astype("int64")
    good["date"]=pd.to_datetime("2023-01-01")+pd.to_timedelta(0,unit="D")
    good["date"]=pd.PeriodIndex.from_fields(year=2023+(good.period.to_numpy()-1)//12,month=(good.period.to_numpy()-1)%12+1,freq="M").to_timestamp()
    good["year"]=good.date.dt.year
    good["month"]=good.date.dt.month
    good["profit"]=good.revenue-good.cost
    good["margin_pct"]=np.where(good.revenue!=0,100*good.profit/good.revenue,0)
    good=good.sort_values(["period","industry","region"]).reset_index(drop=True)
    return good,pd.concat([bad,rejected],ignore_index=True)

def aggregate(clean,groups):
    result=clean.groupby(groups,as_index=False,observed=True)[["revenue","cost","profit","customers","incidents"]].sum()
    result["margin_pct"]=np.where(result.revenue!=0,100*result.profit/result.revenue,0)
    return result

def features(period):
    t=np.asarray(period,dtype=float)
    return np.column_stack([t,np.sin(2*np.pi*(t-1)/12),np.cos(2*np.pi*(t-1)/12)])

def score(y,p):
    return {"mae":round(float(mean_absolute_error(y,p)),2),"rmse":round(float(mean_squared_error(y,p)**.5),2)}

def model_monthly(clean):
    monthly=aggregate(clean,["period"]).sort_values("period")
    t=monthly.period.to_numpy();y=monthly.revenue.to_numpy(dtype=float)
    if not np.array_equal(t,np.arange(1,37)): raise ValueError("Forecast requires all 36 months")
    # fixed-origin forecasts, no access to future target values.
    model=Ridge(alpha=0.1).fit(features(t[:24]),y[:24])
    val_actual=y[24:30];val_ridge=model.predict(features(t[24:30]));val_naive=np.repeat(y[23],6)
    val={"ridge":score(val_actual,val_ridge),"persistence":score(val_actual,val_naive)}
    selected=min(val,key=lambda k:val[k]["mae"])
    # refit using training+validation only, then report untouched six-month holdout.
    fit=Ridge(alpha=0.1).fit(features(t[:30]),y[:30])
    ridge_test=fit.predict(features(t[30:]));naive_test=np.repeat(y[29],6)
    test={"ridge":score(y[30:],ridge_test),"persistence":score(y[30:],naive_test)}
    # Only after evaluation, fit all available history for next three months.
    final=Ridge(alpha=0.1).fit(features(t),y)
    future_t=np.arange(37,40)
    future=final.predict(features(future_t)) if selected=="ridge" else np.repeat(y[-1],3)
    predictions=pd.DataFrame({"period":t[30:],"actual":y[30:],"ridge":ridge_test,"persistence":naive_test})
    future_df=pd.DataFrame({"period":future_t,"forecast":np.maximum(0,future),"model":selected})
    return {"selected":selected,"validation":val,"test":test,"train_periods":[1,24],"validation_periods":[25,30],"test_periods":[31,36]},predictions,future_df

class Pipeline:
    """Small dependency-aware orchestrator; no external scheduler."""
    def __init__(self): self.values={};self.events=[]
    def stage(self,name,dependencies,fn,retries=1):
        if any(d not in self.values for d in dependencies): raise RuntimeError("Missing dependency: "+name)
        for attempt in range(1,retries+2):
            start=time.monotonic()
            try:
                value=fn(*[self.values[d] for d in dependencies])
                self.values[name]=value
                self.events.append({"stage":name,"attempt":attempt,"status":"passed","ms":round((time.monotonic()-start)*1000,2)})
                return value
            except OSError:
                self.events.append({"stage":name,"attempt":attempt,"status":"retry" if attempt<=retries else "failed","ms":round((time.monotonic()-start)*1000,2)})
                if attempt>retries: raise
            except Exception:
                self.events.append({"stage":name,"attempt":attempt,"status":"failed","ms":round((time.monotonic()-start)*1000,2)})
                raise

def parquet_bytes(frame):
    out=io.BytesIO();frame.to_parquet(out,index=False,engine="pyarrow",compression="snappy");return out.getvalue()

ATHENA_DDL="""-- Replace YOUR_BUCKET with an authorized bucket; review AWS charges before executing.
CREATE EXTERNAL TABLE IF NOT EXISTS nexus_curated (
 record_id string, industry string, region string, period bigint, revenue bigint,
 cost bigint, customers bigint, incidents bigint, date timestamp, year bigint,
 month bigint, profit bigint, margin_pct double
)
STORED AS PARQUET
LOCATION 's3://YOUR_BUCKET/nexus/curated/';
-- SELECT industry, SUM(revenue) AS revenue, SUM(profit) AS profit
-- FROM nexus_curated GROUP BY industry ORDER BY revenue DESC;
"""

def run_pipeline():
    p=Pipeline()
    raw=p.stage("extract",[],extract)
    clean,rejected=p.stage("validate_transform",["extract"],transform)
    def quality(pair):
        c,r=pair
        if len(c)!=1440 or len(r)!=3 or c.record_id.duplicated().any() or c.duplicated(["industry","region","period"]).any(): raise ValueError("Quality gate failed")
        if int(c.profit.sum())!=int(c.revenue.sum()-c.cost.sum()): raise ValueError("Reconciliation failed")
        return {"raw":len(c)+len(r),"accepted":len(c),"rejected":len(r),"yield_pct":round(100*len(c)/(len(c)+len(r)),2)}
    quality_result=p.stage("quality_gate",["validate_transform"],quality)
    bi=p.stage("aggregate_bi",["validate_transform","quality_gate"],lambda pair,_:aggregate(pair[0],["industry","region","period"]))
    metrics,holdout,future=p.stage("train_evaluate",["validate_transform","quality_gate"],lambda pair,_:model_monthly(pair[0]))
    def package(pair,_,b,model):
        c,r=pair;m,h,f=model
        # pyarrow uses physical columns matching Athena DDL.
        export=c[["record_id","industry","region","period","revenue","cost","customers","incidents","date","year","month","profit","margin_pct"]].copy()
        for col in ["period","revenue","cost","customers","incidents","year","month","profit"]: export[col]=export[col].astype("int64")
        export["date"]=export.date.astype("datetime64[ms]")
        return {"raw.csv":raw.encode(),"curated.csv":export.to_csv(index=False).encode(),"curated.parquet":parquet_bytes(export),"rejects.csv":r.to_csv(index=False).encode(),"bi.csv":b.to_csv(index=False).encode(),"holdout.csv":h.to_csv(index=False).encode(),"forecast.csv":f.to_csv(index=False).encode(),"athena.sql":ATHENA_DDL.encode()}
    files=p.stage("package_exports",["validate_transform","quality_gate","aggregate_bi","train_evaluate"],package)
    metadata={"quality":quality_result,"model":metrics,"stages":p.events,"completed_at":datetime.now(timezone.utc).isoformat(),"dataset":"Synthetic 36-month enterprise data; not real business results."}
    files["manifest.json"]=json.dumps(metadata,indent=2).encode()
    return {"clean":clean,"bi":bi,"holdout":holdout,"future":future,"metadata":metadata,"files":files}

def aws_bundle(snapshot):
    out=io.BytesIO()
    mapping={"raw.csv":"nexus/raw/source.csv","curated.parquet":"nexus/curated/data.parquet","rejects.csv":"nexus/quarantine/rejects.csv","manifest.json":"nexus/audit/manifest.json","athena.sql":"athena.sql"}
    with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,target in mapping.items(): z.writestr(target,snapshot["files"][name])
    return out.getvalue()

def dashboard(snapshot,industry="All",region="All"):
    if industry not in ["All",*INDUSTRIES] or region not in ["All",*REGIONS]: raise ValueError("Unknown filter")
    c=snapshot["clean"]
    if industry!="All": c=c[c.industry==industry]
    if region!="All": c=c[c.region==region]
    revenue=int(c.revenue.sum());profit=int(c.profit.sum())
    return {"revenue":revenue,"profit":profit,"margin_pct":round(100*profit/revenue,2) if revenue else 0,"records":len(c),
            "monthly":aggregate(c,["period"]).to_dict("records"),"industries":aggregate(c,["industry"]).sort_values("revenue",ascending=False).to_dict("records")}

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--out",default="nexus-output");args=parser.parse_args()
    snapshot=run_pipeline();dest=Path(args.out);dest.mkdir(parents=True,exist_ok=True)
    for name,content in snapshot["files"].items():
        tmp=dest/(name+".tmp");tmp.write_bytes(content);tmp.replace(dest/name)
    (dest/"aws-bundle.zip").write_bytes(aws_bundle(snapshot))
    print(json.dumps(snapshot["metadata"],indent=2))
