"""Arma la bodega en DuckDB con los CSV de Olist y responde las preguntas de negocio."""
import json
import re
from pathlib import Path

import duckdb

RAIZ = Path(__file__).resolve().parents[1]
CRUDOS = RAIZ / "datos" / "crudos"
SQL = RAIZ / "sql"
BODEGA = RAIZ / "bodega" / "olist.duckdb"
RESULTADOS = RAIZ / "resultados"

PASOS = ["00_funciones.sql", "01_cargar.sql", "02_limpiar.sql", "03_variables.sql"]


def correr(con, archivo: str):
    con.execute((SQL / archivo).read_text(encoding="utf-8").replace("{crudos}", CRUDOS.as_posix()))


def leer_preguntas() -> list[tuple[str, str, str]]:
    """(archivo, pregunta, consulta) por cada bloque de 04_preguntas.sql."""
    texto = (SQL / "04_preguntas.sql").read_text(encoding="utf-8")
    bloques = re.split(r"^-- pregunta:", texto, flags=re.MULTILINE)[1:]
    preguntas = []
    for bloque in bloques:
        encabezado, consulta = bloque.split("\n", 1)
        archivo, texto = (s.strip() for s in encabezado.split("|", 1))
        preguntas.append((archivo, texto, consulta.strip().rstrip(";")))
    return preguntas


def calidad(con) -> dict:
    def contar(consulta):
        return con.execute(consulta).fetchone()[0]

    entregados = "FROM pedidos_crudos WHERE order_status = 'delivered'"
    return {
        "pedidos_en_origen": contar("SELECT count(*) FROM pedidos_crudos"),
        "no_entregados": contar("SELECT count(*) FROM pedidos_crudos WHERE order_status <> 'delivered'"),
        "entregados_sin_fecha_de_entrega": contar(
            f"SELECT count(*) {entregados} AND order_delivered_customer_date IS NULL"),
        "entregados_antes_de_comprarlos": contar(
            f"SELECT count(*) {entregados} AND order_delivered_customer_date < order_purchase_timestamp"),
        "entregados_de_2016": contar(
            f"SELECT count(*) {entregados} AND order_purchase_timestamp < TIMESTAMP '2017-01-01'"),
        "pedidos_que_quedan": contar("SELECT count(*) FROM pedidos"),
        "pedidos_sin_coordenadas": contar("SELECT count(*) FROM variables WHERE distancia_km IS NULL"),
        "codigos_postales_con_coordenadas": contar("SELECT count(*) FROM geo"),
    }


def main():
    BODEGA.parent.mkdir(exist_ok=True)
    (RESULTADOS / "preguntas").mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(BODEGA)) as con:
        for archivo in PASOS:
            print("Corriendo", archivo)
            correr(con, archivo)

        resumen = calidad(con)
        (RESULTADOS / "calidad_datos.json").write_text(
            json.dumps(resumen, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(resumen, indent=2, ensure_ascii=False))

        for archivo, texto, consulta in leer_preguntas():
            tabla = con.execute(consulta).df()
            tabla.to_csv(RESULTADOS / "preguntas" / f"{archivo}.csv", index=False)
            print(f"\n{texto}\n{tabla.to_string(index=False)}")


if __name__ == "__main__":
    main()
