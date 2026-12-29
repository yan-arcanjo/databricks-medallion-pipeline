# Databricks notebook source
# Executa a query de um arquivo .sql. A query escolhe as tabelas que lê.
from utils.load_modes import calculate_period, write_table

p = dbutils.widgets.getAll()

# Sem ela, o período trazido pela query substituiria a tabela inteira.
if not p.get("date_column"):
    raise ValueError("date_column é obrigatório na gold")

start, end = calculate_period(
    p["load_mode"], p["start_date"], p["end_date"], p["days"], p["timezone"]
)
target_table = f"{p['catalog']}.{p['target_table']}"
print(f"{target_table} | {p['load_mode']} | {start} até {end}")

# COMMAND ----------

with open(p["query_path"], encoding="utf-8") as f:
    query = f.read()

# Na query, silver.sales é lida do catálogo do ambiente (dev ou prod).
spark.sql(f"USE CATALOG `{p['catalog']}`")
df = spark.sql(query, args={"start_date": start, "end_date": end})

# COMMAND ----------

write_table(
    spark, df, target_table, p["date_column"], p["load_mode"], start, end,
    keys=p.get("keys"), cluster_by=p.get("cluster_by"),
)
