# Databricks notebook source
# Copia a origem, sem tratamento, e registra quando cada linha foi ingerida.
from pyspark.sql import functions as F

from utils.load_modes import TECHNICAL_COLUMNS, calculate_period, filter_period, write_table

p = dbutils.widgets.getAll()

start, end = calculate_period(
    p["load_mode"], p["start_date"], p["end_date"], p["days"], p["timezone"]
)
target_table = f"{p['catalog']}.{p['target_table']}"
print(f"{target_table} | {p['load_mode']} | {start} até {end}")

# COMMAND ----------

df = spark.table(p["source_table"])

conflicts = [c for c in df.columns if c.lower() in TECHNICAL_COLUMNS]
if conflicts:
    raise ValueError(f"{p['source_table']} já tem colunas reservadas do pipeline: {conflicts}")

# Cadastros, como franquias, não têm date_column.
if p.get("date_column"):
    df = df.withColumn("_event_date", F.to_date(p["date_column"]))

df = filter_period(df, start, end).withColumn("_ingested_at", F.current_timestamp())

# COMMAND ----------

write_table(spark, df, target_table, p["load_mode"], start, end, p.get("keys"))
