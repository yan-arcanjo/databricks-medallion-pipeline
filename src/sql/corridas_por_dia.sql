SELECT
  data,
  COUNT(*) AS corridas,
  ROUND(SUM(valor), 2) AS valor_total,
  ROUND(AVG(distancia_milhas), 2) AS distancia_media
FROM silver.corridas
WHERE data BETWEEN :data_inicio AND :data_fim
GROUP BY data
