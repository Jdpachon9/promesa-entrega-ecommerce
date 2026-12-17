"""Descarga los CSV públicos de Olist desde su repositorio en GitHub y verifica que sean los esperados."""
import hashlib
from pathlib import Path
from urllib.request import urlopen

# Versión fija del repositorio olist/work-at-olist-data (licencia MIT).
ORIGEN = ("https://raw.githubusercontent.com/olist/work-at-olist-data/"
          "d9e49802f3e92d09ee94ab9ccc5e457f207a8959/datasets/")
HUELLAS = {
    "olist_orders_dataset.csv": "8df58ef3d2d7e9944010f7beecd9b75367f5588ec6e3c91cec19ae3345ef9ecf",
    "olist_order_items_dataset.csv": "4f6abdbbc94036d0df4a76fa0520c072e31a40119d70f7f370fba1e2285d2bcb",
    "olist_customers_dataset.csv": "c26c17f59f3027a6a0dbeb8f1fa373c38f3323ecc84f225a8f4820e5bb288df8",
    "olist_sellers_dataset.csv": "31eb9bd50d684526a78f2389413ce61841e97692de7b828fe7d956b534586312",
    "olist_products_dataset.csv": "3e6569628a17fbc75fd206ee357b59e20364b9afa90f5b6cd5b4d624c58aa9cc",
    "olist_geolocation_dataset.csv": "b514f6fc991b9566aeba02aa5d67e2c3630f034b60a0e05aa0d082a3b66d88d6",
    "olist_order_reviews_dataset.csv": "012b61c7593e34f51fa614efdf802b9c7056ce6aae5307ddb93236e7cfc797d7",
}
CRUDOS = Path(__file__).resolve().parent / "crudos"


def huella(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def main():
    CRUDOS.mkdir(exist_ok=True)
    for nombre, esperada in HUELLAS.items():
        ruta = CRUDOS / nombre
        if not ruta.exists():
            print(f"Descargando {nombre}...")
            with urlopen(ORIGEN + nombre, timeout=300) as r:
                ruta.write_bytes(r.read())
        if huella(ruta) != esperada:
            ruta.unlink()
            raise SystemExit(f"{nombre} no corresponde a la versión esperada. Se eliminó; ejecute de nuevo el script.")
    print("Datos listos en", CRUDOS)


if __name__ == "__main__":
    main()
