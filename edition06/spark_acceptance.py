"""Actual Spark execution, local JVM or Databricks notebook. No cloud writes."""
import argparse,csv,json
from pathlib import Path
from pyspark.sql import SparkSession,functions as F,types as T
from acceptance import compare
def run(source,expected,output,spark=None):
    own=spark is None
    spark=spark or SparkSession.builder.master("local[2]").appName("NEXUS06").config("spark.ui.enabled","false").config("spark.driver.bindAddress","127.0.0.1").config("spark.driver.host","127.0.0.1").config("spark.sql.shuffle.partitions","4").getOrCreate()
    try:
        schema=T.StructType([T.StructField(n,T.StringType() if n in ("record_id","industry","region","date") else T.DoubleType() if n=="margin_pct" else T.LongType(),True) for n in ("record_id","industry","region","period","revenue","cost","customers","incidents","date","year","month","profit","margin_pct")])
        df=spark.read.option("header",True).option("mode","FAILFAST").schema(schema).csv(str(source))
        assert df.count()==1440 and df.select("record_id").distinct().count()==1440
        assert df.select("industry","region","period").distinct().count()==1440
        assert df.filter(F.col("profit")!=F.col("revenue")-F.col("cost")).count()==0
        mart=df.groupBy("industry").agg(F.sum("revenue").alias("revenue"),F.sum("profit").alias("profit"),F.count("*").alias("records")).orderBy("industry")
        rows=mart.collect()
        with open(output,"w",newline="",encoding="utf-8") as f:
            w=csv.writer(f);w.writerow(["industry","revenue","profit","records"]);w.writerows([tuple(r) for r in rows])
        result=compare(expected,output);assert result["status"]=="pass",result
        scoped=df.filter((F.col("industry")=="Banking")&(F.col("region")=="North")&(F.col("year")==2024)).agg(F.sum("revenue"),F.sum("profit"),F.count("*")).first()
        assert tuple(scoped)==(2384000,772439,12)
        print("NEXUS06_SPARK",json.dumps({"spark_version":spark.version,"records":1440,"industries":len(rows),"scope":list(scoped),"acceptance":result}),flush=True)
        return result
    finally:
        if own:spark.stop()
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("source");p.add_argument("expected");p.add_argument("output");a=p.parse_args();run(a.source,a.expected,a.output)
