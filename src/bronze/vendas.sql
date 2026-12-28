-- Cópia da origem, sem tratamento.
SELECT
  *,
  to_date(dateTime) AS data
FROM IDENTIFIER(:tabela_origem)
WHERE to_date(dateTime) BETWEEN :data_inicio AND :data_fim
