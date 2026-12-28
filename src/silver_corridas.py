# Databricks notebook source
# Remove corridas inválidas e padroniza os nomes das colunas.
from datetime import date

catalog = dbutils.widgets.get("catalog")
inicio = date.fromisoformat(dbutils.widgets.get("data_inicio"))
fim = date.fromisoformat(dbutils.widgets.get("data_fim"))
periodo = f"data BETWEEN '{inicio}' AND '{fim}'"

# COMMAND ----------

df = (
    spark.table(f"{catalog}.bronze.corridas")
    .where(periodo)
    .where("trip_distance > 0 AND fare_amount > 0")
    .selectExpr(
        "data",
        "tpep_pickup_datetime AS inicio_corrida",
        "tpep_dropoff_datetime AS fim_corrida",
        "trip_distance AS distancia_milhas",
        "fare_amount AS valor",
        "pickup_zip AS cep_origem",
        "dropoff_zip AS cep_destino",
    )
)

(
    df.write.mode("overwrite")
    .option("replaceWhere", periodo)
    .saveAsTable(f"{catalog}.silver.corridas")
)
