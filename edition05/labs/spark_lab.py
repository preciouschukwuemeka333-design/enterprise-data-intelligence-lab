# Databricks notebook source
# Upload curated.parquet to an authorized volume first. On local Spark use a local path.
# Run in Databricks Free Edition or with local PySpark/Java. No AWS connection needed.
from pyspark.sql import SparkSession, functions as F
def run(path, spark=None):
    spark = spark or SparkSession.builder.master("local[2]").appName("NEXUS").getOrCreate()
    df = spark.read.parquet(path)
    assert df.count() == 1440
    assert df.select("record_id").distinct().count() == 1440
    assert df.filter(F.col("profit") != F.col("revenue")-F.col("cost")).count() == 0
    mart = df.groupBy("industry").agg(F.sum("revenue").alias("revenue"), F.sum("profit").alias("profit"))
    mart = mart.withColumn("margin_pct",100*F.col("profit")/F.col("revenue"))
    assert mart.count() == 10
    assert mart.agg(F.sum("revenue")).first()[0] == df.agg(F.sum("revenue")).first()[0]
    mart.orderBy(F.desc("revenue")).show(truncate=False)
    return mart
# Databricks: run("/Volumes/<catalog>/<schema>/<volume>/curated.parquet", spark)
if __name__ == "__main__":
    import sys
    run(sys.argv[1])
