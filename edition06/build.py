"""Generate reproducible offline acceptance package and static release. Standard library only."""
import csv,hashlib,io,json,math,zipfile,shutil
from collections import defaultdict
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parent
OUT=ROOT/"public"/"download"
INDUSTRIES=["Banking","Telecommunications","Healthcare","Retail","Manufacturing","Insurance","Logistics","Energy","Technology","Hospitality"]
REGIONS=["North","South","East","West"]
FIELDS=["record_id","industry","region","period","revenue","cost","customers","incidents","date","year","month","profit","margin_pct"]
def data():
    for i,industry in enumerate(INDUSTRIES):
        for t in range(1,37):
            for r,region in enumerate(REGIONS):
                season=round(10000*math.sin(2*math.pi*(t-1)/12))
                revenue=120000+i*17000+t*4000+r*8000+season+((i*31+t*17+r*13)%11)*1000
                cost=round(revenue*(.58+((i+t+r)%7)*.035))
                year=2023+(t-1)//12;month=(t-1)%12+1
                yield [f"{i}-{t}-{r}",industry,region,t,revenue,cost,200+i*22+t*9+r*13,(i*7+t*3+r)%19,date(year,month,1).isoformat(),year,month,revenue-cost,100*(revenue-cost)/revenue]
def csv_text(header,rows):
    f=io.StringIO(newline="");w=csv.writer(f);w.writerow(header);w.writerows(rows);return f.getvalue()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def build():
    OUT.mkdir(parents=True,exist_ok=True);rows=list(data());mart=defaultdict(lambda:[0,0,0]);scope=[0,0,0]
    for x in rows:
        a=mart[x[1]];a[0]+=x[4];a[1]+=x[11];a[2]+=1
        if x[1:3]==["Banking","North"] and x[9]==2024:
            scope[0]+=x[4];scope[1]+=x[11];scope[2]+=1
    revenue=sum(v[0] for v in mart.values());profit=sum(v[1] for v in mart.values())
    assert len(rows)==1440 and len({x[0] for x in rows})==1440
    assert (revenue,profit)==(413999000,130397333) and scope==[2384000,772439,12],"Edition 05 totals mismatch"
    (OUT/"curated.csv").write_text(csv_text(FIELDS,rows),encoding="utf-8")
    (OUT/"expected-industry.csv").write_text(csv_text(["industry","revenue","profit","records"],[[k,*v] for k,v in sorted(mart.items())]),encoding="utf-8")
    report={"records":len(rows),"revenue":revenue,"profit":profit,"margin_pct":round(100*profit/revenue,2),"industries":len(mart),"months":36,"banking_north_2024":{"revenue":scope[0],"profit":scope[1],"records":scope[2]},"dataset_sha256":sha(OUT/"curated.csv"),"expected_sha256":sha(OUT/"expected-industry.csv"),"status":"reconciled_against_edition05"}
    (OUT/"expected.json").write_text(json.dumps(report,indent=2))
    for name in ("acceptance.py","spark_acceptance.py","aws_contract.py","requirements-acceptance.txt"):
        shutil.copyfile(ROOT/name,OUT/name)
    with zipfile.ZipFile(OUT/"enterprise-acceptance.zip","w",zipfile.ZIP_DEFLATED) as z:
        for name in ("curated.csv","expected-industry.csv","expected.json","acceptance.py","spark_acceptance.py","aws_contract.py","requirements-acceptance.txt"):z.write(OUT/name,name)
        for f in sorted((ROOT/"labs").glob("*")):
            if f.is_file():z.write(f,f.name)
        for f in sorted((ROOT.parent/"edition05"/"labs").glob("*")):
            if f.is_file():z.write(f,"edition05/"+f.name)
    print("NEXUS06_RECONCILED",json.dumps(report),flush=True)
    return report
if __name__=="__main__":build()
