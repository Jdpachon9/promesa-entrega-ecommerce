import duckdb
import numpy as np
import pandas as pd
import pytest

from etl.bodega import BODEGA, SQL, leer_preguntas
from modelo.entrenar import PERIODOS, captura, partir, promesa, resumen
from modelo.simulador import distancia_a_la_promesa


def test_distancia_entre_sao_paulo_y_rio():
    con = duckdb.connect()
    con.execute((SQL / "00_funciones.sql").read_text(encoding="utf-8"))
    km = con.execute("SELECT distancia_km(-23.5505, -46.6333, -22.9068, -43.1729)").fetchone()[0]
    assert 350 < km < 365
    assert con.execute("SELECT distancia_km(-23.5, -46.6, -23.5, -46.6)").fetchone()[0] == 0


def test_la_promesa_redondea_hacia_arriba_y_nunca_es_cero():
    class Fijo:
        def predict(self, X):
            return np.array([0.2, 3.01, 7.0])

    assert promesa(Fijo(), None).tolist() == [1, 4, 7]


def test_resumen_de_una_promesa():
    r = resumen([5, 10], [5, 11])
    assert r == {"dias_prometidos": 7.5, "a_tiempo": 0.5}


def test_distancia_a_la_fecha_prometida():
    # Dos pedidos llegan tres días antes, uno llega el día prometido y otro, dos días tarde.
    assert distancia_a_la_promesa([10, 8, 5, 6], [7, 5, 5, 8]) == {-3: 2, 0: 1, 2: 1}


def test_revisar_los_de_mas_riesgo():
    puntaje = np.array([0.9, 0.1, 0.8, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.05])
    tarde = np.array([1, 1, 0, 0, 0, 0, 0, 0, 0, 0])
    assert captura(puntaje, tarde, 0.1) == {"retrasos_alcanzados": 0.5, "tarde_entre_los_revisados": 1.0}


def test_los_periodos_no_se_cruzan():
    df = pd.DataFrame({"compra": pd.date_range("2017-01-01", "2018-08-31 23:00", freq="6h")})
    p = partir(df)
    assert p["entrenamiento"]["compra"].max() < p["validacion"]["compra"].min()
    assert p["validacion"]["compra"].max() < p["prueba"]["compra"].min()
    assert sum(len(x) for x in p.values()) == len(df)
    assert list(p) == list(PERIODOS)


def test_preguntas_bien_formadas():
    preguntas = leer_preguntas()
    assert len(preguntas) == 6
    assert len({archivo for archivo, _, _ in preguntas}) == 6
    assert all(texto.startswith("¿") and consulta.upper().lstrip().startswith(("SELECT", "WITH"))
               for _, texto, consulta in preguntas)


@pytest.mark.skipif(not BODEGA.exists(), reason="falta la bodega: python -m etl.bodega")
def test_el_historial_del_vendedor_no_mira_el_futuro():
    with duckdb.connect(str(BODEGA), read_only=True) as con:
        malos = con.execute("""
            WITH muestra AS (
                SELECT v.pedido, v.compra, v.entregas_previas_vendedor, c.vendedor
                FROM variables v JOIN composicion c USING (pedido)
                USING SAMPLE 400 ROWS
            )
            SELECT count(*) FROM muestra m
            WHERE m.entregas_previas_vendedor <> (
                SELECT count(*) FROM pedidos p JOIN composicion c USING (pedido)
                WHERE c.vendedor = m.vendedor AND p.entregado < m.compra)
        """).fetchone()[0]
    assert malos == 0
