"""Datos de la figura interactiva de la página del proyecto: qué tan cerca de la fecha prometida llega cada pedido
según el nivel de prudencia de la promesa.

Un nivel más alto promete más días y cumple más. Cada nivel es un modelo entrenado con todo lo anterior a junio de
2018 y medido con los pedidos de junio a agosto, igual que en modelo/entrenar.py.
"""
import json

import numpy as np
import pandas as pd

from modelo.entrenar import RESULTADOS, VARIABLES, cargar, modelo_dias, partir, promesa, resumen

NIVELES = [0.60, 0.65, 0.70, 0.75, 0.80, 0.82, 0.84, 0.86, 0.87, 0.875, 0.88, 0.89, 0.90, 0.91, 0.92, 0.935, 0.95, 0.96, 0.975]


def distancia_a_la_promesa(dias_prometidos, dias_reales) -> dict:
    """Pedidos según los días entre la fecha prometida y la entrega: negativo, llegó antes; positivo, llegó tarde."""
    dias = np.ceil(np.asarray(dias_reales, dtype=float) - np.asarray(dias_prometidos, dtype=float)).astype(int)
    valores, pedidos = np.unique(dias, return_counts=True)
    return {int(v): int(n) for v, n in zip(valores, pedidos)}


def main():
    p = partir(cargar())
    hasta_mayo, prueba = pd.concat([p["entrenamiento"], p["validacion"]]), p["prueba"]
    reales = prueba["dias_reales"]
    salida = {"pedidos": len(prueba), "dias_reales": round(float(reales.mean()), 2),
              "olist": {**resumen(prueba["dias_prometidos"], reales),
                        "distancia": distancia_a_la_promesa(prueba["dias_prometidos"], reales)},
              "modelo": []}
    for nivel in NIVELES:
        dias = promesa(modelo_dias(nivel).fit(hasta_mayo[VARIABLES], hasta_mayo["dias_reales"]), prueba[VARIABLES])
        salida["modelo"].append({"nivel": nivel, **resumen(dias, reales),
                                 "distancia": distancia_a_la_promesa(dias, reales)})
        print(nivel, resumen(dias, reales))
    (RESULTADOS / "simulador.json").write_text(json.dumps(salida, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
