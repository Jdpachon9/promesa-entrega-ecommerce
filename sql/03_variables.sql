-- Lo que lleva cada pedido. El vendedor y la categoría son los del ítem más caro.
CREATE OR REPLACE TABLE composicion AS
SELECT i.order_id AS pedido,
       count(*) AS items,
       count(DISTINCT i.seller_id) AS vendedores,
       sum(i.price) AS valor,
       sum(i.freight_value) AS flete,
       sum(p.peso_g) / 1000 AS peso_kg,
       sum(p.volumen_cm3) / 1000 AS volumen_litros,
       first(i.seller_id ORDER BY i.price DESC, i.order_item_id) AS vendedor,
       first(p.categoria ORDER BY i.price DESC, i.order_item_id) AS categoria,
       max(i.shipping_limit_date) AS limite_despacho
FROM items_crudos i
LEFT JOIN productos p ON p.producto = i.product_id
GROUP BY i.order_id;

-- Lo acumulado por cada vendedor en cada una de sus entregas. Las entregas con la misma
-- hora cuentan juntas, para que el resultado no dependa del orden de las filas.
CREATE OR REPLACE TABLE entregas_vendedor AS
SELECT c.vendedor,
       p.entregado AS momento,
       count(*) OVER w AS entregas,
       sum(CAST(p.tarde AS INTEGER)) OVER w AS tarde,
       avg(CASE WHEN p.a_transportadora >= p.aprobado
                THEN date_diff('hour', p.aprobado, p.a_transportadora) / 24 END) OVER w AS despacho_dias
FROM pedidos p
JOIN composicion c USING (pedido)
WINDOW w AS (PARTITION BY c.vendedor ORDER BY p.entregado
             RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW);

-- Lo que se sabía del vendedor en el momento de la compra: solo cuentan las entregas
-- que ya habían terminado. Así el modelo no aprende con información del futuro.
CREATE OR REPLACE TABLE historial AS
SELECT p.pedido,
       e.entregas AS entregas_previas,
       e.tarde / e.entregas AS tasa_tarde_vendedor,
       e.despacho_dias AS despacho_vendedor_dias
FROM (SELECT pedido, compra, vendedor FROM pedidos JOIN composicion USING (pedido)) p
ASOF LEFT JOIN entregas_vendedor e
    ON e.vendedor = p.vendedor AND p.compra > e.momento;

-- Una fila por pedido, con lo que se conoce al momento de comprar y lo que pasó después.
CREATE OR REPLACE TABLE variables AS
SELECT p.pedido,
       p.compra,
       p.dias_prometidos,
       p.dias_reales,
       p.tarde,
       cl.estado AS estado_cliente,
       v.estado AS estado_vendedor,
       cl.estado = v.estado AS mismo_estado,
       gc.lat AS lat_cliente,
       gc.lng AS lng_cliente,
       gv.lat AS lat_vendedor,
       gv.lng AS lng_vendedor,
       distancia_km(gc.lat, gc.lng, gv.lat, gv.lng) AS distancia_km,
       c.items,
       c.vendedores,
       c.valor,
       c.flete,
       c.peso_kg,
       c.volumen_litros,
       c.categoria,
       -- Días que la plataforma le da al vendedor para entregar a la transportadora.
       round(date_diff('hour', p.aprobado, c.limite_despacho) / 24) AS plazo_despacho_dias,
       month(p.compra) AS mes,
       dayofweek(p.compra) AS dia_semana,
       hour(p.compra) AS hora,
       coalesce(h.entregas_previas, 0) AS entregas_previas_vendedor,
       h.tasa_tarde_vendedor,
       h.despacho_vendedor_dias
FROM pedidos p
JOIN composicion c USING (pedido)
JOIN clientes cl ON cl.cliente = p.cliente
JOIN vendedores v ON v.vendedor = c.vendedor
LEFT JOIN geo gc ON gc.cep = cl.cep
LEFT JOIN geo gv ON gv.cep = v.cep
LEFT JOIN historial h USING (pedido);
