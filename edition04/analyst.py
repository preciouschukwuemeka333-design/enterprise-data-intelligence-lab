"""Trained NLP router, retrieval-grounded answers, allowlisted SQL."""
import re,sqlite3,sys
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.metrics.pairwise import cosine_similarity
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"edition03"))
from pipeline import extract,transform,INDUSTRIES,REGIONS
TRAIN={
"revenue":["total revenue","how much revenue did we earn","show sales turnover","what are our sales","revenue for banking","calculate gross revenue","total sales by region"],
"profit":["total profit","what is net profit","how much profit did we make","show earnings after costs","calculate revenue minus cost","profit in retail","total earnings"],
"margin":["profit margin","what percentage of revenue is profit","show profitability percentage","calculate margin percent","what is our margin","margin in healthcare","percentage profitability"],
"rank":["rank industries by revenue","top performing industries","which industry has highest revenue","show leading industries","compare industry revenue rankings","industry leaderboard","rank sectors"],
"trend":["monthly revenue trend","show revenue over time","sales by month","monthly sales history","revenue time series","month over month revenue","historical revenue trend"],
"incidents":["number of incidents","total service incidents","how many incidents","incident counts by region","show service failures","count operational incidents","incident volume"],
"quality":["data quality report","how many records were rejected","invalid records","duplicate rows and data quality","show quarantine counts","data cleaning results","quality yield","how many rows accepted"],
"knowledge":["explain star schema","what is ETL","what is a fact table","explain data governance","what does RMSE mean","explain data lake","define Power BI","what is data lineage","what does MAE mean","what is RAG","what is SQL","how does a warehouse work"]}
HOLDOUT={"revenue":"show total sales revenue","profit":"how much profit after cost","margin":"calculate profit margin percentage","rank":"which industries rank highest for revenue","trend":"show monthly historical revenue trend","incidents":"how many service incidents occurred","quality":"show accepted and rejected data records","knowledge":"explain what a fact table is"}
DOCS=[
("K01","Revenue and profit","Revenue is gross sales before expenses. Profit here equals revenue minus cost, not audited net income. Margin is total profit divided by total revenue, not an average of row margins."),
("K02","Data quality and ETL","ETL means extract, transform and load. Invalid fields and duplicate record IDs or grains are quarantined. Quality yield is accepted rows divided by raw rows."),
("K03","Star schema and warehouse","A star schema organizes facts around dimensions. A fact table contains measurable events at a defined grain; dimensions describe context such as industry, region and month."),
("K04","Forecast evaluation","MAE is mean absolute error. RMSE is root mean squared error and penalizes larger errors. Chronological validation selects a model and the untouched test period measures generalization."),
("K05","Governance and lineage","Data governance defines ownership, access, quality, privacy and retention. Data lineage records where data originated, how it was transformed and where it is consumed."),
("K06","Cloud data lake","A data lake stores raw and curated data in object storage. Parquet is a column-oriented format. AWS S3 can store files and Athena can query them when configured."),
("K07","Business intelligence","Power BI and Tableau visualize business data. Use consistent KPI definitions, dimensional filters and aggregated measures."),
("K08","RAG and SQL safety","Retrieval-augmented generation retrieves relevant knowledge before generating answers. This public edition uses extractive grounded synthesis, not a generative LLM. SQL uses allowlisted templates and bound values."),
("K09","Data scope","This reference uses 36 synthetic monthly observations per industry-region combination, January 2023 through December 2025. All figures are fictional. Customer counts are observations, not unique customers."),
("K10","SQL fundamentals","SQL means Structured Query Language. SELECT reads rows, GROUP BY aggregates, JOIN combines related tables, and window functions calculate across ordered rows.")]
BLOCK=re.compile(r"\b(ignore|override|bypass|drop|delete|truncate|insert|update|alter|attach|pragma|password|secret|credential|system prompt|api key)\b",re.I)
TEMPLATES={
"revenue":("SELECT COALESCE(SUM(revenue),0) AS revenue,COUNT(*) AS records FROM analytics",""),
"profit":("SELECT COALESCE(SUM(profit),0) AS profit,COUNT(*) AS records FROM analytics",""),
"margin":("SELECT ROUND(100.0*SUM(profit)/NULLIF(SUM(revenue),0),2) AS margin_pct,COUNT(*) AS records FROM analytics",""),
"rank":("SELECT industry,SUM(revenue) AS revenue FROM analytics"," GROUP BY industry ORDER BY revenue DESC,industry LIMIT 10"),
"trend":("SELECT period,SUM(revenue) AS revenue FROM analytics"," GROUP BY period ORDER BY period"),
"incidents":("SELECT COALESCE(SUM(incidents),0) AS incidents,COUNT(*) AS records FROM analytics","")}
def build_db(path):
    clean,rejects=transform(extract());db=sqlite3.connect(path)
    try:
        db.executescript("CREATE TABLE analytics(record_id TEXT PRIMARY KEY,industry TEXT,region TEXT,period INTEGER,revenue INTEGER,cost INTEGER,profit INTEGER,customers INTEGER,incidents INTEGER);CREATE TABLE quality(raw INTEGER,accepted INTEGER,rejected INTEGER);CREATE INDEX ix_scope ON analytics(industry,region,period);")
        cols=["record_id","industry","region","period","revenue","cost","profit","customers","incidents"]
        with db:
            db.executemany("INSERT INTO analytics VALUES (?,?,?,?,?,?,?,?,?)",clean[cols].itertuples(index=False,name=None))
            db.execute("INSERT INTO quality VALUES (?,?,?)",(len(clean)+len(rejects),len(clean),len(rejects)))
    finally:db.close()
    return {"raw":len(clean)+len(rejects),"accepted":len(clean),"rejected":len(rejects)}
def scope(q):
    low=q.lower()
    inds=[x for x in INDUSTRIES if re.search(r"\b"+re.escape(x.lower())+r"\b",low)]
    regs=[x for x in REGIONS if re.search(r"\b"+x.lower()+r"\b",low)]
    years=list(dict.fromkeys(re.findall(r"\b(?:19|20)\d{2}\b",q)))
    if len(inds)>1 or len(regs)>1 or len(years)>1:raise ValueError("Choose one industry, region and year.")
    if years and years[0] not in ("2023","2024","2025"):raise ValueError("Available years: 2023–2025.")
    if re.search(r"\b(?:january|february|march|april|may|june|july|august|september|october|november|december|quarter|q[1-4]|last year|this year|last month|this month|yesterday|today|tomorrow|last \d+|past \d+|next \d+)\b",low):raise ValueError("Use a calendar year; month, quarter and relative dates are unsupported.")
    return {"industry":inds[0] if inds else None,"region":regs[0] if regs else None,"year":int(years[0]) if years else None}
def plan(intent,filters):
    if intent=="quality":
        if any(filters.values()):raise ValueError("Quality is available for full source only.")
        return "SELECT raw,accepted,rejected FROM quality",[]
    if intent not in TEMPLATES:raise ValueError("Unsupported intent")
    if filters.get("industry") and filters["industry"] not in INDUSTRIES:raise ValueError("Invalid industry")
    if filters.get("region") and filters["region"] not in REGIONS:raise ValueError("Invalid region")
    if filters.get("year") is not None and filters["year"] not in (2023,2024,2025):raise ValueError("Invalid year")
    sql,suffix=TEMPLATES[intent];conditions=[];params=[]
    for field in ("industry","region"):
        if filters.get(field):conditions.append(field+" = ?");params.append(filters[field])
    if filters.get("year"):
        start=(filters["year"]-2023)*12+1;conditions.append("period BETWEEN ? AND ?");params.extend([start,start+11])
    return sql+(" WHERE "+" AND ".join(conditions) if conditions else "")+suffix,params
def authorize(action,a,b,db,src):
    if action==sqlite3.SQLITE_SELECT:return sqlite3.SQLITE_OK
    if action==sqlite3.SQLITE_READ and a in ("analytics","quality") and (db=="main" or (db is None and b=="")):return sqlite3.SQLITE_OK
    if action==sqlite3.SQLITE_FUNCTION and (b or "").lower() in ("sum","count","coalesce","round","nullif"):return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY
def execute(path,sql,params):
    db=sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True)
    try:
        db.execute("PRAGMA query_only=ON");db.set_authorizer(authorize)
        ticks=[0]
        def limit():
            ticks[0]+=1;return int(ticks[0]>500)
        db.set_progress_handler(limit,1000)
        cur=db.execute(sql,params);rows=cur.fetchmany(101)
        if len(rows)>100:raise ValueError("Result exceeded row limit")
        return {"columns":[d[0] for d in cur.description],"rows":rows}
    finally:db.close()
class Analyst:
    def __init__(self,path):
        self.path=path;texts=[];labels=[]
        for k,examples in TRAIN.items():
            for q in examples:texts.append(q);labels.append(k)
        self.model=make_pipeline(TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True),LogisticRegression(C=30,max_iter=500,random_state=42))
        self.model.fit(texts,labels)
        self.vector=self.model[0];self.examples=self.vector.transform(texts)
        self.kb=TfidfVectorizer(ngram_range=(1,2),stop_words="english",sublinear_tf=True)
        self.kb_matrix=self.kb.fit_transform([t+" "+b for _,t,b in DOCS])
    def classify(self,q):
        similarity=float(cosine_similarity(self.vector.transform([q]),self.examples).max())
        probs=self.model.predict_proba([q])[0];idx=int(np.argmax(probs))
        return str(self.model.classes_[idx]),float(probs[idx]),similarity
    def retrieve(self,q):
        scores=cosine_similarity(self.kb.transform([q]),self.kb_matrix)[0]
        return [{"id":DOCS[i][0],"title":DOCS[i][1],"text":DOCS[i][2],"score":round(float(scores[i]),3)} for i in np.argsort(-scores)[:2] if scores[i]>=.08]
    def ask(self,q):
        if not isinstance(q,str) or not 3<=len(q.strip())<=300:raise ValueError("Question must contain 3–300 characters.")
        q=q.strip();trace=[{"step":"input_policy","status":"passed"}]
        if BLOCK.search(q) or re.search(r"[;\x60]|--|/\*|\*/",q):
            return {"status":"blocked","answer":"Only educational, read-only analytics questions are supported.","trace":[{"step":"input_policy","status":"blocked"}],"sources":[]}
        intent,confidence,similarity=self.classify(q)
        trace.append({"step":"ml_intent","status":"passed","intent":intent,"confidence":round(confidence,3),"similarity":round(similarity,3)})
        if confidence<.35 or similarity<.20:
            return {"status":"clarify","answer":"Try revenue, profit, margin, industry ranking, monthly trend, incidents, data quality or a data concept.","trace":trace,"sources":[]}
        sources=self.retrieve(q);trace.append({"step":"retrieve_knowledge","status":"passed","ids":[d["id"] for d in sources]})
        if intent=="knowledge":
            if not sources:return {"status":"clarify","answer":"No relevant knowledge entry found.","trace":trace,"sources":[]}
            trace.append({"step":"extractive_answer","status":"passed"})
            return {"status":"ok","intent":intent,"answer":" ".join(d["text"]+" ["+d["id"]+"]" for d in sources),"sources":sources,"trace":trace}
        try:filters=scope(q);sql,params=plan(intent,filters)
        except ValueError as e:return {"status":"clarify","answer":str(e),"sources":sources,"trace":trace}
        trace.append({"step":"allowlisted_plan","status":"passed","filters":filters})
        result=execute(self.path,sql,params);rows=result["rows"]
        trace.append({"step":"readonly_sql","status":"passed","rows":len(rows)})
        label=", ".join(str(v) for v in filters.values() if v is not None) or "all industries, regions and years"
        if intent=="quality":
            raw,accepted,rejected=rows[0];answer=f"{accepted:,} of {raw:,} accepted; {rejected} quarantined ({100*accepted/raw:.2f}% yield)."
        elif intent=="rank":answer=f"Highest revenue for {label}: {rows[0][0]} (${rows[0][1]:,})." if rows else "No matching records."
        elif intent=="trend":answer=f"Monthly revenue for {label}: ${rows[0][1]:,} in period {rows[0][0]}, and ${rows[-1][1]:,} in period {rows[-1][0]}. See full series." if rows else "No matching records."
        elif rows and rows[0][1]:
            value=rows[0][0];display=f"{value:.2f}%" if intent=="margin" and value is not None else f"{value:,}" if intent=="incidents" else f"${value:,}" if value is not None else "undefined"
            answer=f"{intent.capitalize()} for {label}: {display} across {rows[0][1]:,} fact records."
        else:answer="No matching records."
        trace.append({"step":"grounded_answer","status":"passed"})
        return {"status":"ok","intent":intent,"answer":answer+" [Warehouse result; synthetic data]","sql":sql,"parameters":params,"result":result,"sources":sources,"trace":trace}
    def evaluate(self):
        predictions={k:self.classify(q)[0] for k,q in HOLDOUT.items()}
        return {"correct":sum(k==v for k,v in predictions.items()),"total":len(predictions),"predictions":predictions,"scope":"Eight authored held-out intent examples; not a production benchmark."}
