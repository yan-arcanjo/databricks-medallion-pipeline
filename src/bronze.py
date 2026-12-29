# Databricks notebook source
# Copia a origem, sem tratamento, e registra quando cada linha foi ingerida.
from pyspark.sql import functions as F

from utils.load_modes import INGESTION_COLUMN, calculate_period, filter_period, write_table

p = dbutils.widgets.getAll()

start, end = calculate_period(
    p["load_mode"], p["start_date"], p["end_date"], p["days"], p["timezone"]
)
target_table = f"{p['catalog']}.{p['target_table']}"
print(f"{target_table} | {p['load_mode']} | {start} até {end}")

# COMMAND ----------

df = spark.table(p["source_table"])

if INGESTION_COLUMN in [c.lower() for c in df.columns]:
    raise ValueError(f"{p['source_table']} já tem a coluna {INGESTION_COLUMN}, reservada do pipeline")

df = filter_period(df, p.get("date_column"), p["load_mode"], start, end)
df = df.withColumn(INGESTION_COLUMN, F.current_timestamp())

# COMMAND ----------

write_table(
    spark, df, target_table, p.get("date_column"), p["load_mode"], start, end,
    keys=p.get("keys"), cluster_by=p.get("cluster_by"),
)
