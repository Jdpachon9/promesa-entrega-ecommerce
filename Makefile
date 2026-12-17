PY ?= python

.PHONY: todo datos bodega modelo graficas pruebas limpiar

todo: datos bodega modelo graficas   ## Corre todo (un par de minutos)

datos:                              ## Descarga los CSV de Olist y verifica que sean la versión esperada
	$(PY) -m datos.descargar

bodega:                             ## Carga, limpia y arma las variables en DuckDB; responde las preguntas de negocio
	$(PY) -m etl.bodega

modelo:                             ## Modelos de promesa y de riesgo de retraso
	$(PY) -m modelo.entrenar

graficas:                           ## Gráfica del README
	$(PY) -m modelo.graficas

pruebas:                            ## Pruebas automáticas
	$(PY) -m pytest

limpiar:                            ## Borra datos y bodega
	rm -rf datos/crudos bodega
