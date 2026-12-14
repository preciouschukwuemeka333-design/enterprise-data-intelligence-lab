"""Strict cross-platform mart reconciliation. Uses decimal arithmetic, no paid services."""
import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path
EXPECTED_FIELDS=("industry","revenue","profit","records")
ALIASES={"industry":{"industry","sector"},"revenue":{"revenue","total revenue","sum(revenue)","sum of revenue"},"profit":{"profit","total profit","sum(profit)","sum of profit"},"records":{"records","fact records","count(record_id)","count of record_id"}}
def read_mart(path):
    with open(path,encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not reader.fieldnames:raise ValueError("Missing headers")
        normalized={h.strip().lower():h for h in reader.fieldnames}
        mapping={}
        for k,aliases in ALIASES.items():
            found=[normalized[a] for a in aliases if a in normalized]
            if len(found)!=1:raise ValueError("Expected exactly one column for "+k)
            mapping[k]=found[0]
        result={}
        for r in reader:
            name=r[mapping["industry"]].strip()
            if not name or name in result:raise ValueError("Blank or duplicate industry: "+name)
            values=[]
            for k in EXPECTED_FIELDS[1:]:
                try:v=Decimal(r[mapping[k]].strip().replace(",","").replace("$",""))
                except (InvalidOperation,AttributeError):raise ValueError("Invalid numeric value for "+name+" / "+k) from None
                if not v.is_finite() or v!=v.to_integral_value():raise ValueError("Expected exact whole-dollar/count value")
                values.append(int(v))
            if values[2]<0:raise ValueError("Negative record count")
            result[name]=tuple(values)
        return result
def compare(expected,actual):
    a,b=read_mart(expected),read_mart(actual)
    errors=[]
    for n in sorted(a.keys()|b.keys()):
        if n not in a:errors.append({"industry":n,"reason":"unexpected"})
        elif n not in b:errors.append({"industry":n,"reason":"missing"})
        elif a[n]!=b[n]:errors.append({"industry":n,"expected":a[n],"actual":b[n]})
    return {"status":"pass" if not errors else "fail","expected_industries":len(a),"actual_industries":len(b),"errors":errors}
if __name__=="__main__":
    import argparse,json
    p=argparse.ArgumentParser();p.add_argument("expected");p.add_argument("actual");args=p.parse_args()
    result=compare(args.expected,args.actual);print(json.dumps(result,indent=2));raise SystemExit(result["status"]!="pass")
