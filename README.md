<p><a href="https://juandavidpachonmoya.com/"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/marca/jd-linea-claro.svg"><img src="docs/marca/jd-linea.svg" alt="Juan David Pachón Moya" height="32"></picture></a></p>

# Promesa de entrega en comercio electrónico

Al finalizar una compra en línea, la tienda le indica al cliente la fecha en que recibirá el pedido. Si promete demasiado tiempo, el cliente compra en otra parte; si promete poco y no cumple, llega la reseña de una estrella. Con 96 mil pedidos reales de Olist, una plataforma brasileña de comercio electrónico, busqué una promesa más corta que no aumentara los retrasos.

![Días prometidos frente a pedidos a tiempo](docs/img/promesa_vs_puntualidad.png)

## Resultados

Entre junio y agosto de 2018, Olist prometió en promedio 21,4 días de entrega. Los pedidos tardaron en promedio 8,6.

| Junio a agosto de 2018 | Olist | Modelo |
|---|---:|---:|
| Días prometidos, en promedio | 21,4 | 16,7 |
| Pedidos entregados a tiempo | 96,4 % | 96,4 % |

- Esa comparación exige al modelo exactamente la puntualidad que obtuvo Olist. En la práctica, el nivel de prudencia debe definirse antes. Fijándolo con los datos de abril y mayo, el modelo prometió 19,4 días y cumplió el 98,0 %: mejoró ambos indicadores, aunque con menor margen. En abril y mayo los pedidos tardaron 11,4 días en promedio y de junio a agosto 8,6, por lo que el modelo resultó más prudente de lo necesario.
- El nivel de prudencia es una decisión de negocio: prometer 13,6 días dejaría a tiempo el 91,7 % de los pedidos; prometer 25,4, el 99,2 %. En [la página del proyecto](https://juandavidpachonmoya.com/#p-promesa) se puede mover ese nivel y ver qué tan cerca de la fecha prometida llega cada pedido.
- Olist modificó su promesa de forma considerable: 28 días en junio y 16 en agosto, mes en el que se retrasó el 6,2 % de los pedidos. El modelo se mantuvo entre 18 y 20 días y cumplió más del 97 % cada mes.
- El retraso tiene un costo visible. Los pedidos entregados a tiempo reciben en promedio 4,3 estrellas; los tardíos, 2,3, y más de la mitad de ellos recibe una sola estrella.
- El tiempo se pierde sobre todo en el transporte: un pedido tardío pasa en promedio 27,9 días entre la transportadora y el cliente, frente a 8,0 de uno puntual. En el vendedor la diferencia es menor: 5,6 días frente a 2,6.
- La distancia no lo explica todo. La ruta São Paulo–Río de Janeiro, de unos 440 km, presenta retrasos en el 14,2 % de los pedidos; São Paulo–Ceará, a más de 2.200 km, en el 13,8 %.
- Un segundo modelo identifica los pedidos con mayor riesgo de llegar después de la fecha prometida. Al revisar el 10 % de mayor riesgo se encuentra el 24 % de los retrasos, más del doble de lo que se obtendría al azar. Ordenar por distancia no funciona, porque Olist ya asigna más días a los destinos lejanos.

## Metodología

Siete archivos de Olist (pedidos, ítems, clientes, vendedores, productos, coordenadas por código postal y reseñas) se cargan en una bodega DuckDB. En SQL se depuran, se calcula la distancia entre vendedor y cliente y se construye una tabla con una fila por pedido. Las [seis preguntas de negocio](sql/04_preguntas.sql) también se resuelven en SQL.

Cada variable usa únicamente la información disponible al momento de la compra. El historial del vendedor, por ejemplo, solo cuenta las entregas ya finalizadas; esto se implementa con un ASOF JOIN en [la tabla de variables](sql/03_variables.sql) y una prueba automática lo verifica.

La promesa proviene de un *gradient boosting* por cuantiles. En lugar de estimar el tiempo promedio, estima el día antes del cual llega una proporción determinada de pedidos similares. El modelo se entrenó con compras de enero de 2017 a marzo de 2018; con abril y mayo se eligió esa proporción (93,5 %) para igualar la puntualidad de Olist, y la evaluación se hizo con junio a agosto.

Herramientas: SQL en DuckDB, Python (pandas, scikit-learn, matplotlib, pytest).

## Limitaciones

- Son datos de Brasil, de 2017 y 2018. En Colombia las rutas y los tiempos de entrega son distintos.
- Solo se incluyen los pedidos entregados. Si algún pedido de agosto llegó después de la fecha de corte de los datos, no aparece, lo que podría mejorar ligeramente la puntualidad de ese mes para ambos.
- No es posible estimar cuántas ventas adicionales generaría una promesa más corta. Eso requiere un experimento controlado.

## Reproducción

```bash
pip install -r requirements.txt
make todo       # datos, bodega, preguntas, modelos y gráfica (unos tres minutos)
make pruebas
```

Sin make: `python -m datos.descargar`, `python -m etl.bodega`, `python -m modelo.entrenar`, `python -m modelo.simulador` y `python -m modelo.graficas`.

Olist publicó los datos [en GitHub](https://github.com/olist/work-at-olist-data) con licencia MIT. El script descarga una versión fija y verifica que los archivos coincidan exactamente con ella.

El código se desarrolló con asistencia de inteligencia artificial. La elección del problema, el diseño de la evaluación y la lectura de los resultados son de mi autoría.
