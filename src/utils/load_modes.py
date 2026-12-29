"""Período e modos de carga usados por todas as camadas."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

LOAD_MODES = ("window", "merge", "full")

# Criada pela bronze. O _ evita confusão com colunas da origem.
INGESTION_COLUMN = "_ingested_at"


def calculate_period(load_mode, start_date, end_date, days, timezone):
    """Devolve (início, fim), com as duas datas inclusas.

    Sem datas: os últimos `days` dias completos, terminando ontem.
    Com datas: o período informado; `days` só é usado se faltar start_date.
    """
    if load_mode not in LOAD_MODES:
        raise ValueError(f"load_mode inválido: '{load_mode}'. Use: {', '.join(LOAD_MODES)}")

    if load_mode == "full":
        if start_date or end_date:
            raise ValueError("load_mode=full recarrega tudo: deixe start_date e end_date vazios")
        return date(1900, 1, 1), date(9999, 12, 31)

    if int(days) < 1:
        raise ValueError(f"days deve ser 1 ou mais, recebido: {days}")

    yesterday = datetime.now(ZoneInfo(timezone)).date() - timedelta(days=1)

    end = date.fromisoformat(end_date) if end_date else yesterday
    start = date.fromisoformat(start_date) if start_date else end - timedelta(days=int(days) - 1)
    if start > end:
        raise ValueError(f"start_date ({start}) é maior que end_date ({end})")
    return start, end


def period_condition(date_column, start, end):
    # Até antes do dia seguinte: pega o último dia inteiro, com ou sem hora.
    next_day = end + timedelta(days=1)
    return f"`{date_column}` >= '{start}' AND `{date_column}` < '{next_day}'"


def filter_period(df, date_column, load_mode, start, end):
    """Filtra pelo período. Em full e em cadastros (sem date_column), devolve tudo."""
    if load_mode == "full" or not date_column:
        return df
    return df.where(period_condition(date_column, start, end))


def write_table(
    spark, df, target_table, date_column, load_mode, start, end, keys=None, cluster_by=None
):
    """Grava em target_table.

    Sem `date_column`, a tabela é um cadastro e é sempre recarregada inteira.
    `keys` só é usado, e obrigatório, em load_mode=merge.
    `cluster_by` define o liquid clustering quando a tabela é criada ou recriada.
    """
    if not date_column:
        load_mode = "full"
    elif date_column not in df.columns:
        raise ValueError(f"{target_table} não tem a coluna {date_column}, informada em date_column")

    if load_mode == "merge" and not keys:
        raise ValueError("load_mode=merge exige keys")

    table_exists = spark.catalog.tableExists(target_table)
    writer = df.write.mode("overwrite")
    if cluster_by and (load_mode == "full" or not table_exists):
        writer = writer.clusterBy(*[c.strip() for c in cluster_by.split(",")])

    if load_mode == "full":
        # Substitui a tabela inteira.
        writer.option("overwriteSchema", "true").saveAsTable(target_table)

    elif load_mode == "merge" and table_exists:
        # Atualiza as linhas que já existem e insere as novas. Não apaga nada.
        from delta.tables import DeltaTable

        condition = " AND ".join(f"t.`{k.strip()}` <=> s.`{k.strip()}`" for k in keys.split(","))
        (
            DeltaTable.forName(spark, target_table).alias("t")
            .merge(df.alias("s"), condition)
            .whenMatchedUpdateAll()
            .whenNotMatchedInsertAll()
            .execute()
        )

    else:
        # Substitui só o período. Também cria a tabela na primeira carga.
        period = period_condition(date_column, start, end)
        writer.option("replaceWhere", period).saveAsTable(target_table)
