-- Padroniza nomes e remove vendas inválidas.
-- O número do cartão fica de fora por ser dado sensível.
SELECT
  transactionID AS id_venda,
  data,
  dateTime AS data_hora,
  customerID AS id_cliente,
  franchiseID AS id_franquia,
  product AS produto,
  quantity AS quantidade,
  unitPrice AS preco_unitario,
  totalPrice AS valor_total,
  paymentMethod AS forma_pagamento
FROM IDENTIFIER(:tabela_origem)
WHERE data BETWEEN :data_inicio AND :data_fim
  AND quantity > 0
  AND totalPrice > 0
