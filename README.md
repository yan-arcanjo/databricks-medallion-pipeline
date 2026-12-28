# databricks-medallion-pipeline

Pipeline medallion (bronze, silver, gold) no Databricks, com jobs em YAML e deploy via GitHub Actions.

## Arquitetura

Vendas de uma rede de padarias, dos dados de exemplo do Databricks:

```
samples.bakehouse.sales_transactions → bronze → silver → gold
```

| Camada | O que faz | Tabela |
|---|---|---|
| Bronze | copia as vendas, sem tratamento | `bronze.vendas` |
| Silver | padroniza as colunas, remove vendas inválidas e o número do cartão | `silver.vendas` |
| Gold | soma vendas, itens e faturamento por dia e produto | `gold.vendas_por_produto` |

## Destaques

- **Jobs como código:** cada YAML em `resources/jobs/` vira um job no Databricks, com Databricks Asset Bundles.
- **Um notebook para todas as camadas:** query, origem, destino e chaves são parâmetros definidos no YAML.
- **Três modos de carga:** `window`, `merge` e `full`, escolhidos ao executar o job.
- **Reprocessamento sem duplicar:** por datas ou por quantidade de dias.
- **Ambientes separados:** `dev` e `prod` gravam em catálogos diferentes do Unity Catalog.
- **CI/CD:** o pull request valida o bundle, e o merge na `main` publica em produção.

## Estrutura

| Caminho | Para que serve |
|---|---|
| `databricks.yml` | define o projeto e os ambientes `dev` e `prod` |
| `resources/jobs/` | um YAML por job |
| `src/carga_generica.py` | notebook que executa uma query e grava o resultado |
| `src/bronze/`, `src/silver/`, `src/gold/` | uma query por tabela: `src/silver/vendas.sql` grava `silver.vendas` |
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
databricks bundle run vendas_padaria -t dev --params "modo_carga=full"
```

Os dados de exemplo vão de 01/05/2024 a 17/05/2024.

## Publicar em produção

1. Envie a mudança para a branch `developer`.
2. Abra um PR para a `main`. O GitHub Actions valida o bundle.
3. Faça o merge. O GitHub Actions publica o job `vendas_padaria` em `prod`.

O deploy cria ou atualiza o job, mas não o executa. O agendamento está pausado, porque os dados de exemplo são de 2024.

## Reprocessar um período

No Databricks, abra o job, escolha **Run now with different settings** e altere os parâmetros:

| Parâmetro | Padrão | Para que serve |
|---|---|---|
| `modo_carga` | `window` | como gravar (veja abaixo) |
| `dias` | `1` | quantidade de dias, terminando em `data_fim` |
| `data_inicio` | vazio | início do período, `AAAA-MM-DD`; se informado, `dias` é ignorado |
| `data_fim` | vazio (ontem) | fim do período, incluso |

| Modo | O que faz | Quando usar |
|---|---|---|
| `window` | apaga e regrava só o período | dia a dia e reprocessamento |
| `merge` | atualiza as linhas existentes e insere as novas, pela chave; não apaga nada | origem que envia correções |
| `full` | recarrega a tabela inteira; exige datas vazias | primeira carga ou mudança de regra |

O `full` só recupera o que ainda existe na origem.

## Criar um novo job

Para uma nova tabela, crie a query na pasta da camada e adicione uma task ao YAML do job:

```yaml
- task_key: gold_vendas_por_franquia
  depends_on:
    - task_key: silver_vendas
  notebook_task:
    notebook_path: ../../src/carga_generica.py
    base_parameters:
      query_path: ${workspace.file_path}/src/gold/vendas_por_franquia.sql
      tabela_origem: silver.vendas
      tabela_destino: gold.vendas_por_franquia
      chaves: data, id_franquia
      coluna_data: data
```

A query deve ler de `IDENTIFIER(:tabela_origem)`, filtrar por `:data_inicio` e `:data_fim` e devolver a coluna informada em `coluna_data`.

Para um novo job, copie `resources/jobs/vendas_padaria.yml` e troque o identificador, o `name` e as tasks.
