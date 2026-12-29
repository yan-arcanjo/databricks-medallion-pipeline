# Databricks notebook source
# Padroniza qualquer tabela: colunas em snake_case e textos limpos.
from pyspark.sql import functions as F

from utils.load_modes import INGESTION_COLUMN, calculate_period, filter_period, write_table
from utils.naming import to_snake_case

p = dbutils.widgets.getAll()

start, end = calculate_period(
    p["load_mode"], p["start_date"], p["end_date"], p["days"], p["timezone"]
)
target_table = f"{p['catalog']}.{p['target_table']}"
print(f"{target_table} | {p['load_mode']} | {start} até {end}")

# COMMAND ----------

df = spark.table(f"{p['catalog']}.{p['source_table']}")

# Nomes das colunas em snake_case. A coluna do pipeline fica como está.
df = df.toDF(*[c if c == INGESTION_COLUMN else to_snake_case(c) for c in df.columns])

df = filter_period(df, p.get("date_column"), p["load_mode"], start, end)

# Textos: trim, upper e nulo vira vazio. Números e datas não mudam.
df = df.select(*[
    F.coalesce(F.upper(F.trim(c)), F.lit("")).alias(c) if dtype == "string" else F.col(c)
    for c, dtype in df.dtypes
])

# COMMAND ----------

write_table(
    spark, df, target_table, p.get("date_column"), p["load_mode"], start, end,
    keys=p.get("keys"), cluster_by=p.get("cluster_by"),
)
