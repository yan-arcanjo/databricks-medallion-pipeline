# Databricks notebook source
# Executa uma query .sql e grava o resultado em uma tabela.
# Tudo vem por parâmetro, então o mesmo notebook atende todas as camadas.
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

MODOS = ("window", "merge", "full")


def calcular_periodo(modo, data_inicio, data_fim, dias, disparo, fuso):
    """Devolve (inicio, fim), com as duas datas inclusas.

    Sem datas: os últimos `dias` dias completos, terminando ontem.
    Com datas: o período informado; `dias` só é usado se faltar data_inicio.
    """
    if modo not in MODOS:
        raise ValueError(f"modo_carga inválido: '{modo}'. Use um destes: {', '.join(MODOS)}")

    if modo == "full":
        if data_inicio or data_fim:
            raise ValueError("modo_carga=full recarrega tudo: deixe data_inicio e data_fim vazios")
        return date(1900, 1, 1), date(9999, 12, 31)

    if int(dias) < 1:
        raise ValueError(f"dias deve ser 1 ou mais, recebido: {dias}")

    # O disparo é igual para todas as tasks, mesmo se a execução virar a meia-noite.
    momento = datetime.fromisoformat(disparo.replace("Z", "+00:00"))
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=timezone.utc)
    ontem = momento.astimezone(ZoneInfo(fuso)).date() - timedelta(days=1)

    fim = date.fromisoformat(data_fim) if data_fim else ontem
    inicio = date.fromisoformat(data_inicio) if data_inicio else fim - timedelta(days=int(dias) - 1)
    if inicio > fim:
        raise ValueError(f"data_inicio ({inicio}) é maior que data_fim ({fim})")
    return inicio, fim


# COMMAND ----------

nomes = [
    # do job
    "catalog", "modo_carga", "dias", "data_inicio", "data_fim", "disparo", "fuso",
    # da task
    "query_path", "tabela_origem", "tabela_destino", "chaves", "coluna_data",
]
p = {nome: dbutils.widgets.get(nome).strip() for nome in nomes}

inicio, fim = calcular_periodo(
    p["modo_carga"], p["data_inicio"], p["data_fim"], p["dias"], p["disparo"], p["fuso"]
)
destino = f"{p['catalog']}.{p['tabela_destino']}"
print(f"{p['tabela_origem']} -> {destino} | {p['modo_carga']} | {inicio} até {fim}")

# COMMAND ----------

with open(p["query_path"], encoding="utf-8") as f:
    query = f.read()

# Tabelas sem catálogo, como silver.vendas, são lidas do catálogo do ambiente.
spark.sql(f"USE CATALOG `{p['catalog']}`")
df = spark.sql(
    query,
    args={"tabela_origem": p["tabela_origem"], "data_inicio": inicio, "data_fim": fim},
)

# COMMAND ----------

if p["modo_carga"] == "full":
    # Substitui a tabela inteira.
    df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(destino)

elif p["modo_carga"] == "merge" and spark.catalog.tableExists(destino):
    # Atualiza as linhas que já existem e insere as novas. Não apaga nada.
    from delta.tables import DeltaTable

    chaves = [c.strip() for c in p["chaves"].split(",")]
    (
        DeltaTable.forName(spark, destino).alias("d")
        .merge(df.alias("o"), " AND ".join(f"d.`{c}` <=> o.`{c}`" for c in chaves))
        .whenMatchedUpdateAll()
        .whenNotMatchedInsertAll()
        .execute()
    )

else:
    # Substitui só o período. Também cria a tabela na primeira carga.
    periodo = f"`{p['coluna_data']}` BETWEEN '{inicio}' AND '{fim}'"
    df.write.mode("overwrite").option("replaceWhere", periodo).saveAsTable(destino)
