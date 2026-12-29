# Databricks notebook source
# Executa a query de um arquivo .sql. A query escolhe as tabelas que lê.
from utils.load_modes import calculate_period, write_table

p = dbutils.widgets.getAll()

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

# Sem a data, uma carga de um dia substituiria a tabela inteira.
if "_event_date" not in df.columns:
    raise ValueError(f"A query de {target_table} precisa devolver a coluna _event_date")

# COMMAND ----------

write_table(spark, df, target_table, p["load_mode"], start, end, p.get("keys"))
