"""Original practice items, not official examination questions."""
QUESTIONS=[
("PL-300","Correct aggregate margin?",["Average row margins","Total profit / total revenue","Revenue / cost"],1,"Use a ratio of aggregated measures."),
("PL-300","Which tool transforms imported data?",["Power Query","DAX visual","IAM"],0,"Power Query handles ingestion and transformation."),
("PL-300","A fact table contains what?",["Only labels","API keys","Measures at a defined grain"],2,"Facts contain measurable business events."),
("AWS DEA","Which storage service supports a data lake?",["Amazon S3","Route 53","SNS"],0,"S3 is object storage."),
("AWS DEA","Why use Parquet?",["It grants IAM access","Columnar layout reduces analytical scanning","It encrypts all databases"],1,"Columnar storage supports efficient analytical reads."),
("AWS DEA","How handle invalid rows?",["Delete all data","Publish as facts","Quarantine and log"],2,"Quarantine preserves traceability."),
("Tableau","Aggregate profit margin?",["SUM(profit)/SUM(revenue)","Always AVG(row margin)","COUNT(profit)"],0,"Ratio of sums avoids incorrect weighting."),
("Tableau","Best time trend axis?",["Customer names","Chronological date","Random categories"],1,"Chronological order preserves meaning."),
("DP-600","Star schema connects what?",["Secrets to links","Facts to dimensions","Flat files without keys"],1,"Dimensions give context to facts."),
("DP-700","Idempotent load means?",["Repeated input yields consistent state","Retries double rows","No validation"],0,"Repeatable loads avoid duplication."),
("AI fundamentals","What does RAG retrieve?",["Relevant context","Shell commands","Credentials"],0,"Retrieval grounds answers."),
("AI fundamentals","Why separate validation and test?",["Train on test","Select and evaluate separately","Guarantee perfect accuracy"],1,"Separate test data reduces optimistic evaluation."),
("SQL","Which clause groups rows?",["DROP","GROUP BY","ATTACH"],1,"GROUP BY defines aggregation grain."),
("SQL","What prevents value injection?",["Concatenation","Hidden query","Bound parameters"],2,"Parameters are data rather than syntax."),
("Governance","What does lineage document?",["Data origin and transformations","Dashboard colors","Passwords"],0,"Lineage supports traceability."),
("ML","Which metric penalizes large errors more?",["RMSE","Row count","Column width"],0,"RMSE squares errors before averaging.")]
def public_questions():
    return [{"id":i,"track":t,"question":q,"options":o} for i,(t,q,o,_,_) in enumerate(QUESTIONS)]
def grade(answers):
    if not isinstance(answers,dict) or len(answers)>len(QUESTIONS):raise ValueError("Invalid answers")
    details=[]
    for k,v in answers.items():
        if not isinstance(k,str) or not k.isdigit() or len(k)>2 or int(k)>=len(QUESTIONS) or k!=str(int(k)) or type(v) is not int or not 0<=v<3:raise ValueError("Invalid answer")
        i=int(k);t,q,o,a,e=QUESTIONS[i];details.append({"id":i,"correct":v==a,"correct_option":a,"explanation":e,"track":t})
    return {"correct":sum(x["correct"] for x in details),"answered":len(details),"total":len(QUESTIONS),"details":details}
