-- Preguntas de negocio sobre la bodega. Cada bloque empieza con
-- "-- pregunta: archivo | texto" y su resultado queda en resultados/preguntas/archivo.csv

-- pregunta: retraso_por_mes | ¿Cómo cambian el retraso y la promesa mes a mes?
SELECT strftime(compra, '%Y-%m') AS mes,
       count(*) AS pedidos,
       round(100 * avg(CAST(tarde AS INTEGER)), 1) AS pct_tarde,
       round(avg(dias_prometidos), 1) AS dias_prometidos,
       round(avg(dias_reales), 1) AS dias_reales
FROM pedidos
GROUP BY 1
ORDER BY 1;

-- pregunta: resenas_segun_entrega | ¿Cuánto castiga el cliente un retraso?
SELECT CASE WHEN p.tarde THEN 'tarde' ELSE 'a tiempo' END AS entrega,
       count(*) AS pedidos_con_resena,
       round(avg(r.calificacion), 2) AS calificacion_promedio,
       round(100 * avg(CAST(r.calificacion = 1 AS INTEGER)), 1) AS pct_una_estrella
FROM pedidos p
JOIN (SELECT pedido, min(calificacion) AS calificacion FROM resenas GROUP BY pedido) r USING (pedido)
GROUP BY 1;

-- pregunta: donde_se_va_el_tiempo | ¿El tiempo se va en el vendedor o en el transporte?
SELECT CASE WHEN tarde THEN 'tarde' ELSE 'a tiempo' END AS entrega,
       count(*) AS pedidos,
       round(avg(date_diff('hour', compra, aprobado)) / 24, 1) AS dias_aprobacion,
       round(avg(date_diff('hour', aprobado, a_transportadora)) / 24, 1) AS dias_en_el_vendedor,
       round(avg(date_diff('hour', a_transportadora, entregado)) / 24, 1) AS dias_en_transporte
FROM pedidos
WHERE a_transportadora >= aprobado
  AND entregado >= a_transportadora
GROUP BY 1;

-- pregunta: retraso_por_estado | ¿En qué estados llega más tarde? (al menos 300 pedidos)
SELECT c.estado,
       count(*) AS pedidos,
       round(100 * avg(CAST(p.tarde AS INTEGER)), 1) AS pct_tarde,
       round(avg(p.dias_prometidos), 1) AS dias_prometidos,
       round(avg(p.dias_reales), 1) AS dias_reales
FROM pedidos p
JOIN clientes c USING (cliente)
GROUP BY 1
HAVING count(*) >= 300
ORDER BY pct_tarde DESC, pedidos DESC;

-- pregunta: rutas_con_mas_retraso | ¿Qué rutas entre estados fallan más? (al menos 500 pedidos)
SELECT estado_vendedor || ' -> ' || estado_cliente AS ruta,
       count(*) AS pedidos,
       round(100 * avg(CAST(tarde AS INTEGER)), 1) AS pct_tarde,
       round(avg(distancia_km)) AS km_promedio,
       round(avg(dias_reales), 1) AS dias_reales
FROM variables
GROUP BY 1
HAVING count(*) >= 500
ORDER BY pct_tarde DESC, pedidos DESC
LIMIT 10;

-- pregunta: concentracion_en_vendedores | ¿Unos pocos vendedores explican buena parte del retraso?
WITH por_vendedor AS (
    SELECT c.vendedor, count(*) AS pedidos, sum(CAST(p.tarde AS INTEGER)) AS tardes
    FROM pedidos p
    JOIN composicion c USING (pedido)
    GROUP BY 1
), ranking AS (
    SELECT *,
           row_number() OVER (ORDER BY tardes DESC, pedidos, vendedor) AS puesto,
           count(*) OVER () AS total_vendedores
    FROM por_vendedor
)
SELECT max(total_vendedores) AS vendedores,
       sum(CAST(puesto <= total_vendedores * 0.05 AS INTEGER)) AS vendedores_del_5_pct,
       round(100.0 * sum(tardes) FILTER (WHERE puesto <= total_vendedores * 0.05) / sum(tardes), 1)
           AS pct_de_los_retrasos,
       round(100.0 * sum(pedidos) FILTER (WHERE puesto <= total_vendedores * 0.05) / sum(pedidos), 1)
           AS pct_de_los_pedidos
FROM ranking;
