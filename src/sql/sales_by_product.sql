-- Vendas por dia e produto.
SELECT
  to_date(date_time) AS sale_date,
  product,
  COUNT(*) AS sales,
  SUM(quantity) AS items,
  SUM(total_price) AS revenue
FROM silver.sales
WHERE to_date(date_time) BETWEEN :start_date AND :end_date
GROUP BY ALL
