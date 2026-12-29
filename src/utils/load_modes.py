"""Período e modos de carga usados por todas as camadas."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

LOAD_MODES = ("window", "merge", "full")

# Colunas criadas pelo pipeline. O _ evita confusão com colunas da origem.
TECHNICAL_COLUMNS = ("_event_date", "_ingested_at")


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


def filter_period(df, start, end):
    """Filtra pelo período. Cadastros não têm _event_date e passam inteiros."""
    if "_event_date" not in df.columns:
        return df
    return df.where(df["_event_date"].between(start, end))


def write_table(spark, df, target_table, load_mode, start, end, keys=None):
    """Grava em target_table.

    Sem a coluna _event_date, a tabela é um cadastro e é sempre recarregada inteira.
    `keys` só é usado, e obrigatório, em load_mode=merge.
    """
    if "_event_date" not in df.columns:
        load_mode = "full"

    if load_mode == "merge" and not keys:
        raise ValueError("load_mode=merge exige keys")

    if load_mode == "full":
        # Substitui a tabela inteira.
        df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(target_table)

    elif load_mode == "merge" and spark.catalog.tableExists(target_table):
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
        period = f"_event_date BETWEEN '{start}' AND '{end}'"
        df.write.mode("overwrite").option("replaceWhere", period).saveAsTable(target_table)
