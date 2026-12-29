-- Vendas por dia e produto.
SELECT
  event_date,
  product,
  COUNT(*) AS sales,
  SUM(quantity) AS items,
  SUM(total_price) AS revenue
FROM silver.sales
WHERE event_date BETWEEN :start_date AND :end_date
GROUP BY event_date, product
