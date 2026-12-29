-- Vendas por dia e produto.
SELECT
  _event_date,
  product,
  COUNT(*) AS sales,
  SUM(quantity) AS items,
  SUM(total_price) AS revenue
FROM silver.sales
WHERE _event_date BETWEEN :start_date AND :end_date
GROUP BY _event_date, product
