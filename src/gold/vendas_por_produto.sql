-- Vendas por dia e produto.
SELECT
  data,
  produto,
  COUNT(*) AS vendas,
  SUM(quantidade) AS itens,
  SUM(valor_total) AS faturamento
FROM IDENTIFIER(:tabela_origem)
WHERE data BETWEEN :data_inicio AND :data_fim
GROUP BY data, produto
