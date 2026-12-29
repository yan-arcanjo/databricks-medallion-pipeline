# databricks-medallion-pipeline

[![CI/CD](https://github.com/yan-arcanjo/databricks-medallion-pipeline/actions/workflows/ci-cd.yml/badge.svg?branch=main)](https://github.com/yan-arcanjo/databricks-medallion-pipeline/actions/workflows/ci-cd.yml)

Pipeline medallion (bronze, silver, gold) no Databricks, com jobs em YAML e deploy via GitHub Actions.

![Execução do job em produção, com as oito tasks concluídas](docs/images/job-run.png)

## Arquitetura

Vendas de uma rede de padarias, dos dados de exemplo do Databricks:

```mermaid
flowchart LR
    O1[(sales_transactions)] --> B1[bronze.sales] --> S1[silver.sales] --> Q1{{qualidade}}
    O2[(sales_franchises)] --> B2[bronze.franchises] --> S2[silver.franchises] --> Q2{{qualidade}}
    Q1 --> G1[gold.sales_by_product]
    Q1 --> G2[gold.sales_by_franchise]
    Q2 --> G2
```

| Camada | O que faz | Tabela |
|---|---|---|
| Bronze | copia a origem e registra a hora da ingestão em `_ingested_at` | `bronze.sales`, `bronze.franchises` |
| Silver | padroniza: colunas em `snake_case`; textos com `trim`, `upper` e nulo vira vazio | `silver.sales`, `silver.franchises` |
| Gold | soma vendas, itens e faturamento por dia e produto, e por dia e franquia | `gold.sales_by_product`, `gold.sales_by_franchise` |

Resultado em `gold.sales_by_franchise`, com o JOIN entre vendas e franquias:

![Dez linhas da tabela gold.sales_by_franchise](docs/images/gold-table.png)

Cada ambiente é um catálogo do Unity Catalog, com um schema por camada:

![Catálogo prod com os schemas bronze, silver e gold](docs/images/catalog.png)

## Destaques

- **Jobs como código:** cada YAML em `resources/jobs/` vira um job no Databricks, com Databricks Asset Bundles.
- **Um notebook por camada:** a mesma lógica atende qualquer tabela, definida por parâmetros no YAML.
- **Modos de carga:** `window`, `merge` e `full`, escolhidos ao executar o job.
- **Reprocessamento sem duplicar:** por datas ou por quantidade de dias.
- **Qualidade de dados:** regras com Great Expectations entre a silver e a gold; se uma regra crítica falhar, a gold não roda.
- **Observabilidade:** dashboard com execuções, falhas e duração dos jobs, publicado pelo mesmo bundle.
- **Ambientes separados:** `dev` e `prod` gravam em catálogos diferentes do Unity Catalog.
- **CI/CD:** o pull request valida o bundle, e o merge na `main` publica em produção.

## Estrutura

| Caminho | Para que serve |
|---|---|
| `databricks.yml` | define o projeto e os ambientes `dev` e `prod` |
| `resources/jobs/` | um YAML por job |
| `src/bronze.py`, `src/silver.py`, `src/gold.py` | um notebook por camada |
| `src/quality.py` | valida uma tabela com Great Expectations |
| `src/expectations/` | regras de qualidade, um `.yml` por tabela |
| `src/sql/` | queries da gold |
| `src/utils/load_modes.py` | período e gravação: `window`, `merge` e `full` |
| `src/utils/naming.py` | conversão de nomes para `snake_case` |
| `resources/dashboards/`, `src/dashboards/` | configuração e conteúdo do dashboard |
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
databricks bundle run bakery_sales -t dev --params "load_mode=full"
```

As tabelas são criadas na primeira execução. Os dados de exemplo vão de 01/05/2024 a 17/05/2024.

## Publicar em produção

1. Envie a mudança para a branch `developer`.
2. Abra um PR para a `main`. O GitHub Actions valida o bundle.
3. Faça o merge. O GitHub Actions publica o job `bakery_sales` em `prod`.

O deploy cria ou atualiza o job, mas não o executa. O agendamento está pausado, porque os dados de exemplo são de 2024.

![Deploy em produção pelo GitHub Actions](docs/images/github-actions.png)

## Reprocessar um período

No Databricks, abra o job, escolha **Run now with different settings** e altere os parâmetros:

| Parâmetro | Padrão | Para que serve |
|---|---|---|
| `load_mode` | `window` | como gravar (veja abaixo) |
| `days` | `1` | quantidade de dias, terminando em `end_date` |
| `start_date` | vazio | início do período, `AAAA-MM-DD`; se informado, `days` é ignorado |
| `end_date` | vazio (ontem) | fim do período, incluso |

| Modo | O que faz | Quando usar |
|---|---|---|
| `window` | regrava só o período | dia a dia e reprocessamento |
| `merge` | atualiza as linhas existentes e insere as novas; não apaga nada | origem que envia correções |
| `full` | recarrega a tabela inteira; exige datas vazias | primeira carga ou mudança de regra |

O `merge` exige o parâmetro `keys` em cada task, com a chave da tabela. O `full` só recupera o que ainda existe na origem.

Ao reexecutar uma falha em outro dia, informe as datas: sem elas, o job usa o dia anterior à execução.

## Organização física das tabelas

As tabelas de vendas usam **liquid clustering** no lugar de `PARTITIONED BY`:

| Camada | Colunas | O que acelera |
|---|---|---|
| Bronze e silver | data da venda | o `window`, que filtra e substitui por período |
| Gold | `sale_date` e produto ou franquia | as consultas de negócio |

- não cria uma pasta por valor, evitando muitos arquivos pequenos em tabelas de baixo volume
- as colunas podem ser trocadas depois sem reescrever a tabela inteira

Com o volume dos dados de exemplo não há ganho perceptível de desempenho; a configuração mostra como seria em tabelas grandes.

## Qualidade de dados

As regras ficam em `src/expectations/`, um arquivo por tabela. Exemplo de `sales.yml`:

```yaml
- expectation: ExpectColumnValuesToBeUnique
  column: transaction_id
  on_failure: stop
```

- `expectation` é o nome da regra no [Great Expectations](https://greatexpectations.io/expectations/); os demais campos são os parâmetros dela.
- `on_failure: stop` interrompe o job antes da gold; `warn` só registra no log da task.

A validação cobre o período carregado. Uma chave repetida em dias diferentes só é detectada em uma carga `full`.

## Observabilidade

O dashboard **Observabilidade dos jobs** mostra a última execução de cada job, as falhas recentes e a duração por task, com filtro de ambiente e período. Os dados vêm de `system.lakeflow` e podem levar alguns minutos para aparecer.

![Dashboard de observabilidade dos jobs](docs/images/dashboard.png)

Cada pessoa consulta com as próprias permissões, então precisa de leitura em `system.lakeflow`. O dashboard não envia alertas.

## Criar um novo job

Para uma nova tabela, adicione as tasks ao YAML do job:

```yaml
- task_key: silver_customers
  depends_on:
    - task_key: bronze_customers
  notebook_task:
    notebook_path: ../../src/silver.py
    base_parameters:
      source_table: bronze.customers
      target_table: silver.customers
      keys: customer_id # opcional: só para load_mode=merge
```

- **`date_column`:** coluna de data, ou de data e hora, que define o período. Na silver, use o nome já em `snake_case`. Sem ela, a tabela é tratada como cadastro e recarregada inteira em qualquer `load_mode`. Na gold, é obrigatória.
- **Gold:** no lugar de `source_table`, recebe `query_path`. A query escolhe as tabelas que lê, filtra por `:start_date` e `:end_date` e devolve a coluna informada em `date_column`.
- **`cluster_by`:** opcional. Colunas do liquid clustering, separadas por vírgula. É aplicado quando a tabela é criada ou recarregada com `full`.
- **`_ingested_at`:** é criada pela bronze. Se a origem já tiver uma coluna com esse nome, o job para.

Para um novo job, copie `resources/jobs/bakery_sales.yml` e troque o identificador, o `name` e as tasks.
