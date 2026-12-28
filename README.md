# databricks-medallion-pipeline

Pipeline medallion (bronze, silver, gold) no Databricks, com jobs em YAML e deploy via GitHub Actions.

## Arquitetura

```
samples.nyctaxi.trips → bronze → silver → gold
```

| Camada | O que faz | Tabela |
|---|---|---|
| Bronze | copia as corridas do período, sem tratamento | `bronze.corridas` |
| Silver | remove corridas inválidas e padroniza as colunas | `silver.corridas` |
| Gold | agrega corridas, valor e distância por dia | `gold.corridas_por_dia` |

## Destaques

- **Jobs como código:** cada YAML em `resources/jobs/` vira um job no Databricks, com Databricks Asset Bundles.
- **Reprocessamento por data:** o mesmo job recebe `data_inicio` e `data_fim` e substitui só o período, sem duplicar.
- **Gold genérica:** um único notebook executa qualquer query de `src/sql/`, definida no YAML.
- **Ambientes separados:** `dev` e `prod` gravam em catálogos diferentes do Unity Catalog.
- **CI/CD:** o pull request valida o bundle, e o merge na `main` publica em produção.

## Como rodar em dev

Requer a [CLI do Databricks](https://docs.databricks.com/dev-tools/cli/install.html) e os catálogos de `setup/01_catalogos.sql`.

```bash
databricks auth login --host https://<seu-workspace>
databricks bundle deploy -t dev
databricks bundle run corridas_taxi -t dev --params "data_inicio=2016-01-01,data_fim=2016-01-31"
```

Os dados de exemplo vão de 01/01/2016 a 29/02/2016.
