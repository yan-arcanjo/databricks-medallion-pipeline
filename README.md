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
- **Gold genérica:** um único notebook executa qualquer query de `src/gold/sql/`, definida no YAML.
- **Ambientes separados:** `dev` e `prod` gravam em catálogos diferentes do Unity Catalog.
- **CI/CD:** o pull request valida o bundle, e o merge na `main` publica em produção.

## Estrutura

| Caminho | Para que serve |
|---|---|
| `databricks.yml` | define o projeto e os ambientes `dev` e `prod` |
| `resources/jobs/` | um YAML por job |
| `src/bronze/`, `src/silver/` | um notebook por tabela: `src/silver/corridas.py` grava `silver.corridas` |
| `src/gold/gold_generico.py` | executa uma query e grava o resultado na tabela informada |
| `src/gold/sql/` | queries usadas pela gold genérica |
| `setup/` | SQL de criação dos catálogos e schemas |
| `.github/workflows/ci-cd.yml` | validação e deploy pelo GitHub Actions |

## Configuração inicial

Feita uma única vez, por um admin do workspace. Funciona no Databricks Free Edition.

### 1. Ferramentas e login

Instale a [CLI do Databricks](https://docs.databricks.com/dev-tools/cli/install.html) e a [CLI do GitHub](https://cli.github.com/). Depois:

```bash
databricks auth login --host https://<seu-workspace>
gh auth login --web --git-protocol https --scopes workflow
```

### 2. Catálogos e schemas

Execute `setup/01_catalogos.sql` no SQL Editor do Databricks. Ele cria os catálogos `dev` e `prod`, cada um com `bronze`, `silver` e `gold`.

### 3. Service principal

É o usuário que o GitHub Actions usa para publicar em produção, sem depender da conta de uma pessoa.

```bash
databricks service-principals create --display-name github-actions
```

Guarde o `applicationId` retornado. No SQL Editor, dê a ele acesso ao catálogo `prod`:

```sql
GRANT USE CATALOG, USE SCHEMA, SELECT, MODIFY, CREATE TABLE
ON CATALOG prod TO `<applicationId>`;
```

### 4. Secret do service principal

No Databricks: **Settings → Identity and access → Service principals → github-actions → Secrets → Generate secret**.

O valor aparece uma única vez. Nunca o coloque no código. Ele vai direto para o GitHub no próximo passo.

### 5. GitHub

Em **Settings → Environments** do repositório, crie `dev` e `prod`. No `prod`, permita deploy somente da branch `main`.

Dentro da pasta do repositório, cadastre as credenciais:

```bash
gh variable set DATABRICKS_HOST --body "https://<seu-workspace>"
gh variable set DATABRICKS_CLIENT_ID --body "<applicationId>"
gh secret set DATABRICKS_CLIENT_SECRET   # cole o secret quando for pedido
```

## Rodar em dev

O deploy em `dev` é manual e cria uma cópia do job com o seu nome no prefixo:

```bash
databricks bundle deploy -t dev
databricks bundle run corridas_taxi -t dev --params "data_inicio=2016-01-01,data_fim=2016-01-31"
```

Os dados de exemplo vão de 01/01/2016 a 29/02/2016.

## Publicar em produção

1. Envie a mudança para a branch `developer`.
2. Abra um PR para a `main`. O GitHub Actions valida o bundle.
3. Faça o merge. O GitHub Actions publica o job `corridas_taxi` em `prod`.

O deploy cria ou atualiza o job, mas não o executa. O agendamento está pausado, porque os dados de exemplo são de 2016.

## Reprocessar um período

No Databricks, abra o job, escolha **Run now with different settings** e informe `data_inicio` e `data_fim` no formato `AAAA-MM-DD`. A data final entra no período.

## Criar um novo job

1. Copie `resources/jobs/corridas_taxi.yml` e troque o identificador, o `name` e as tasks.
2. Para uma nova gold, crie a query em `src/gold/sql/` e use `gold_generico.py`, informando `query_path` e `tabela_destino`.
3. Teste em `dev` e abra o PR.
