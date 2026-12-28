# Padrão de commits, PRs e merges

Use [Conventional Commits](https://www.conventionalcommits.org/pt-br/), em português: `tipo: descrição curta`.

| Tipo | Quando usar |
|---|---|
| `feat` | funcionalidade nova: job, tabela, query, parâmetro |
| `fix` | correção de erro |
| `refactor` | reorganização sem mudar o resultado |
| `docs` | README e outras documentações |
| `ci` | GitHub Actions |
| `test` | testes |
| `chore` | manutenção que não se encaixa nos anteriores |

- Descrição no presente, com inicial minúscula e sem ponto final. Exemplo: `feat: adiciona gold de valor por CEP`.
- O título do PR e a mensagem do merge seguem o mesmo padrão.
- Mudança que quebra compatibilidade leva `!`: `feat!: renomeia coluna valor`.
