# Databricks notebook source
# Valida uma tabela com Great Expectations, usando as regras de um arquivo .yml.

# COMMAND ----------

# MAGIC %pip install -q great_expectations==1.25.0

# COMMAND ----------

# MAGIC %restart_python

# COMMAND ----------

import os

os.environ["GX_ANALYTICS_ENABLED"] = "false"

import great_expectations as gx
import great_expectations.expectations as gxe
import yaml

from utils.load_modes import calculate_period, filter_period

p = dbutils.widgets.getAll()

start, end = calculate_period(
    p["load_mode"], p["start_date"], p["end_date"], p["days"], p["timezone"]
)
table = f"{p['catalog']}.{p['source_table']}"
print(f"{table} | {start} até {end}")

with open(p["expectations_path"], encoding="utf-8") as f:
    rules = yaml.safe_load(f)

# COMMAND ----------

# Valida só o período que acabou de ser carregado; cadastros, por inteiro.
df = filter_period(spark.table(table), p.get("date_column"), p["load_mode"], start, end)

batch = (
    gx.get_context(mode="ephemeral")
    .data_sources.add_spark(name="spark", persist=False)  # serverless não aceita cache
    .add_dataframe_asset(name=table)
    .add_batch_definition_whole_dataframe("period")
    .get_batch(batch_parameters={"dataframe": df})
)

# COMMAND ----------

blocking = []
for rule in rules:
    on_failure = rule.pop("on_failure")
    if on_failure not in ("stop", "warn"):
        raise ValueError(f"on_failure deve ser stop ou warn, recebido: {on_failure}")

    name = rule.pop("expectation")
    label = f"{name} ({rule.get('column') or rule.get('description')})"
    result = batch.validate(getattr(gxe, name)(**rule))

    # Regra que nem conseguiu executar é erro de configuração, não de dados.
    if "raised_exception': True" in str(result.exception_info):
        raise RuntimeError(f"Erro ao executar {label}: {result.exception_info}")

    if result.success:
        print(f"OK     {label}")
    else:
        print(f"{on_failure.upper():6} {label}: {result.result.get('unexpected_count')} linhas")
        if on_failure == "stop":
            blocking.append(label)

if blocking:
    raise ValueError(f"Qualidade reprovada em {table}: {'; '.join(blocking)}")
