-- Un punto por código postal: la mediana de sus coordenadas, sin las que caen fuera de Brasil.
CREATE OR REPLACE TABLE geo AS
SELECT cep, median(lat) AS lat, median(lng) AS lng
FROM geo_crudo
WHERE lat BETWEEN -34 AND 5.5
  AND lng BETWEEN -74 AND -34
GROUP BY cep;

-- Pedidos entregados con fechas coherentes, desde 2017 (en 2016 hay muy pocos).
-- La fecha prometida viene sin hora, así que todo se compara por día.
CREATE OR REPLACE TABLE pedidos AS
SELECT order_id AS pedido,
       customer_id AS cliente,
       order_purchase_timestamp AS compra,
       order_approved_at AS aprobado,
       order_delivered_carrier_date AS a_transportadora,
       order_delivered_customer_date AS entregado,
       CAST(order_estimated_delivery_date AS DATE) AS fecha_prometida,
       date_diff('day', CAST(order_purchase_timestamp AS DATE),
                        CAST(order_estimated_delivery_date AS DATE)) AS dias_prometidos,
       date_diff('day', CAST(order_purchase_timestamp AS DATE),
                        CAST(order_delivered_customer_date AS DATE)) AS dias_reales,
       CAST(order_delivered_customer_date AS DATE)
           > CAST(order_estimated_delivery_date AS DATE) AS tarde
FROM pedidos_crudos
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL
  AND order_delivered_customer_date >= order_purchase_timestamp
  AND order_purchase_timestamp >= TIMESTAMP '2017-01-01';
