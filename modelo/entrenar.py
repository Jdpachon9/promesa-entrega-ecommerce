"""Dos modelos sobre la bodega: cuántos días tarda un pedido, para fijar la promesa,
y qué pedidos tienen más riesgo de llegar después de la fecha prometida."""
import json
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.metrics import roc_auc_score

RAIZ = Path(__file__).resolve().parents[1]
BODEGA = RAIZ / "bodega" / "olist.duckdb"
RESULTADOS = RAIZ / "resultados"
SEMILLA = 42

# Ventanas por fecha de compra. Nada de la prueba se usa para entrenar ni para escoger.
PERIODOS = {
    "entrenamiento": ("2017-01-01", "2018-04-01"),
    "validacion": ("2018-04-01", "2018-06-01"),
    "prueba": ("2018-06-01", "2018-09-01"),
}
CATEGORICAS = ["estado_cliente", "estado_vendedor", "categoria"]
NUMERICAS = [
    "distancia_km", "mismo_estado", "lat_cliente", "lng_cliente", "lat_vendedor",
    "lng_vendedor", "items", "vendedores", "valor", "flete", "peso_kg", "volumen_litros",
    "plazo_despacho_dias", "mes", "dia_semana", "hora", "entregas_previas_vendedor",
    "tasa_tarde_vendedor", "despacho_vendedor_dias",
]
VARIABLES = NUMERICAS + CATEGORICAS
CUANTILES = [0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.925, 0.93, 0.935, 0.94, 0.945, 0.95, 0.975]


def cargar() -> pd.DataFrame:
    with duckdb.connect(str(BODEGA), read_only=True) as con:
        # Orden fijo: el gradient boosting separa su validación interna según el orden de las filas.
        df = con.execute("SELECT * FROM variables ORDER BY compra, pedido").df()
    for c in CATEGORICAS:
        df[c] = df[c].fillna("sin dato").astype("category")
    df["mismo_estado"] = df["mismo_estado"].astype(float)
    df["tarde"] = df["tarde"].astype(int)
    return df


def partir(df: pd.DataFrame) -> dict:
    return {nombre: df[(df["compra"] >= pd.Timestamp(desde)) & (df["compra"] < pd.Timestamp(hasta))]
            for nombre, (desde, hasta) in PERIODOS.items()}


def modelo_dias(cuantil: float) -> HistGradientBoostingRegressor:
    """Estima el día por debajo del cual llega esa fracción de pedidos parecidos."""
    return HistGradientBoostingRegressor(
        loss="quantile", quantile=cuantil, learning_rate=0.05, max_iter=400,
        categorical_features="from_dtype", random_state=SEMILLA)


def promesa(modelo, X: pd.DataFrame) -> np.ndarray:
    """Días que se le prometen al cliente: lo que estima el modelo, redondeado hacia arriba."""
    return np.maximum(np.ceil(modelo.predict(X)), 1)


def resumen(dias_prometidos, dias_reales) -> dict:
    dias_prometidos, dias_reales = np.asarray(dias_prometidos), np.asarray(dias_reales)
    return {"dias_prometidos": round(float(dias_prometidos.mean()), 2),
            "a_tiempo": round(float((dias_reales <= dias_prometidos).mean()), 4)}


def captura(puntaje: np.ndarray, tarde: np.ndarray, fraccion: float = 0.10) -> dict:
    """Si se revisa solo el `fraccion` de pedidos con más riesgo, qué parte de los retrasos se alcanza."""
    top = np.argsort(-puntaje, kind="stable")[: int(len(puntaje) * fraccion)]
    return {"retrasos_alcanzados": round(float(tarde[top].sum() / tarde.sum()), 4),
            "tarde_entre_los_revisados": round(float(tarde[top].mean()), 4)}


def main():
    inicio = time.time()
    df = cargar()
    p = partir(df)
    ent, val, pru = p["entrenamiento"], p["validacion"], p["prueba"]
    hasta_mayo = pd.concat([ent, val])

    # 1) Promesa. Un modelo por cuantil; en validación se escoge el menor cuantil que
    #    llega a tiempo al menos tan seguido como Olist. Para la prueba se reentrena con
    #    todo lo anterior a junio, como se haría antes de ponerlo a funcionar.
    print("Modelos de días de entrega...")
    olist_val = resumen(val["dias_prometidos"], val["dias_reales"])
    curva_val, curva_pru, promesas = {}, {}, {}
    for q in CUANTILES:
        m = modelo_dias(q).fit(ent[VARIABLES], ent["dias_reales"])
        curva_val[q] = resumen(promesa(m, val[VARIABLES]), val["dias_reales"])
        m = modelo_dias(q).fit(hasta_mayo[VARIABLES], hasta_mayo["dias_reales"])
        promesas[q] = promesa(m, pru[VARIABLES])
        curva_pru[q] = resumen(promesas[q], pru["dias_reales"])
    elegido = next((q for q in CUANTILES if curva_val[q]["a_tiempo"] >= olist_val["a_tiempo"]),
                   CUANTILES[-1])
    olist_pru = resumen(pru["dias_prometidos"], pru["dias_reales"])

    # Días que prometería el modelo si se le pide exactamente la puntualidad de Olist en la prueba.
    puntos = sorted((c["a_tiempo"], c["dias_prometidos"]) for c in curva_pru.values())
    misma_puntualidad = float(np.interp(olist_pru["a_tiempo"], *zip(*puntos)))

    meses = pru["compra"].dt.strftime("%Y-%m").to_numpy()
    por_mes = {
        mes: {"olist": resumen(pru["dias_prometidos"][meses == mes], pru["dias_reales"][meses == mes]),
              "modelo": resumen(promesas[elegido][meses == mes], pru["dias_reales"][meses == mes])}
        for mes in sorted(set(meses))
    }

    # 2) Riesgo de retraso frente a la fecha que prometió Olist. Aquí la promesa de
    #    Olist sí entra como variable, porque se conoce al momento de comprar.
    print("Modelo de riesgo de retraso...")
    con_promesa = VARIABLES + ["dias_prometidos"]
    clf = HistGradientBoostingClassifier(
        learning_rate=0.05, max_iter=400, categorical_features="from_dtype", random_state=SEMILLA)
    clf.fit(hasta_mayo[con_promesa], hasta_mayo["tarde"])
    riesgo = clf.predict_proba(pru[con_promesa])[:, 1]
    tarde = pru["tarde"].to_numpy()

    # Regla simple para comparar: revisar primero los pedidos que van más lejos.
    distancia = pru["distancia_km"].fillna(0).to_numpy()

    importancia = permutation_importance(
        clf, pru[con_promesa], tarde, scoring="roc_auc", n_repeats=5, random_state=SEMILLA, n_jobs=-1)
    pesos = pd.Series(importancia.importances_mean, index=con_promesa).sort_values(ascending=False)

    metricas = {
        "datos": {
            "pedidos": len(df),
            "entrenamiento": len(ent), "validacion": len(val), "prueba": len(pru),
            "pct_tarde_prueba": round(float(tarde.mean()), 4),
        },
        "promesa": {
            "cuantil_elegido": elegido,
            "olist_validacion": olist_val,
            "modelo_validacion": curva_val[elegido],
            "olist_prueba": olist_pru,
            "modelo_prueba": curva_pru[elegido],
            "dias_con_la_puntualidad_de_olist": round(misma_puntualidad, 2),
            "por_mes_prueba": por_mes,
            "curva_validacion": {str(q): c for q, c in curva_val.items()},
            "curva_prueba": {str(q): c for q, c in curva_pru.items()},
        },
        "riesgo": {
            "auc": {"modelo": round(float(roc_auc_score(tarde, riesgo)), 4),
                    "distancia": round(float(roc_auc_score(tarde, distancia)), 4)},
            "revisando_el_10_pct": {"modelo": captura(riesgo, tarde),
                                    "distancia": captura(distancia, tarde)},
            "variables_que_mas_pesan": {k: round(float(v), 4) for k, v in pesos.head(8).items()},
        },
        "segundos": round(time.time() - inicio),
    }
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "metricas.json").write_text(
        json.dumps(metricas, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: metricas[k] for k in ("datos", "riesgo")}, indent=2, ensure_ascii=False))
    print(json.dumps({k: v for k, v in metricas["promesa"].items() if not k.startswith("curva")},
                     indent=2, ensure_ascii=False))
    print(f"Listo en {metricas['segundos']} s.")


if __name__ == "__main__":
    main()
