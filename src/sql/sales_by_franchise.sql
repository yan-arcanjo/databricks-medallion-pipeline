-- Vendas por dia e franquia, com os dados do cadastro.
-- LEFT JOIN: venda de franquia sem cadastro continua no total.
SELECT
  to_date(s.date_time) AS sale_date,
  s.franchise_id,
  f.name AS franchise,
  f.city,
  f.country,
  COUNT(*) AS sales,
  SUM(s.quantity) AS items,
  SUM(s.total_price) AS revenue
FROM silver.sales AS s
LEFT JOIN silver.franchises AS f
  ON s.franchise_id = f.franchise_id
WHERE to_date(s.date_time) BETWEEN :start_date AND :end_date
GROUP BY ALL
