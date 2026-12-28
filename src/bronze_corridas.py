# Databricks notebook source
# Copia as corridas do período, sem tratamento.
from datetime import date

catalog = dbutils.widgets.get("catalog")
inicio = date.fromisoformat(dbutils.widgets.get("data_inicio"))
fim = date.fromisoformat(dbutils.widgets.get("data_fim"))
periodo = f"data BETWEEN '{inicio}' AND '{fim}'"

# COMMAND ----------

df = (
    spark.table("samples.nyctaxi.trips")
    .selectExpr("*", "to_date(tpep_pickup_datetime) AS data")
    .where(periodo)
)

# Substitui só o período: reprocessar não duplica.
(
    df.write.mode("overwrite")
    .option("replaceWhere", periodo)
    .saveAsTable(f"{catalog}.bronze.corridas")
)
