# Databricks notebook source
# Executa a query de um arquivo .sql e grava o resultado na tabela de destino.
# A query deve ter a coluna `data` e filtrar por :data_inicio e :data_fim.
from datetime import date

catalog = dbutils.widgets.get("catalog")
query_path = dbutils.widgets.get("query_path")
tabela_destino = dbutils.widgets.get("tabela_destino")
inicio = date.fromisoformat(dbutils.widgets.get("data_inicio"))
fim = date.fromisoformat(dbutils.widgets.get("data_fim"))

# COMMAND ----------

with open(query_path, encoding="utf-8") as f:
    query = f.read()

# Na query, silver.corridas passa a ser <catalog>.silver.corridas.
spark.sql(f"USE CATALOG `{catalog}`")
df = spark.sql(query, args={"data_inicio": inicio, "data_fim": fim})

(
    df.write.mode("overwrite")
    .option("replaceWhere", f"data BETWEEN '{inicio}' AND '{fim}'")
    .saveAsTable(f"{catalog}.{tabela_destino}")
)
