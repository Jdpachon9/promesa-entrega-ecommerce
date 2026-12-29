"""Gráfica del README a partir de resultados/metricas.json."""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "docs" / "img"

LOGO = RAIZ / "docs" / "marca" / "jd-simbolo.png"


def firmar(fig):
    """Marca de agua: el símbolo de Juan David Pachón Moya, arriba a la derecha, como en sus demás proyectos."""
    if not LOGO.exists():
        return
    logo = plt.imread(LOGO)
    alto = 0.075
    ancho = alto * fig.get_figheight() / fig.get_figwidth() * logo.shape[1] / logo.shape[0]
    eje = fig.add_axes([0.995 - ancho, 0.985 - alto, ancho, alto])
    eje.imshow(logo, alpha=0.55)
    eje.axis("off")
AZUL, NARANJA, GRIS = "#2b6cb0", "#dd6b20", "#555555"


def coma(x: float, decimales: int = 1) -> str:
    return f"{x:.{decimales}f}".replace(".", ",")


def main():
    m = json.loads((RAIZ / "resultados" / "metricas.json").read_text(encoding="utf-8"))
    p = m["promesa"]
    curva = sorted((c["dias_prometidos"], c["a_tiempo"]) for c in p["curva_prueba"].values())
    olist, modelo = p["olist_prueba"], p["modelo_prueba"]
    misma = p["dias_con_la_puntualidad_de_olist"]

    plt.rcParams.update({"font.size": 11, "font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(figsize=(9, 5), dpi=150)
    ax.plot([d for d, _ in curva], [a for _, a in curva], color=AZUL, lw=2, marker="o", ms=4,
            label="Modelo, según qué tan prudente se le pida ser")
    ax.scatter([olist["dias_prometidos"]], [olist["a_tiempo"]], s=90, color=NARANJA, zorder=3)
    ax.annotate(f"Olist: {coma(olist['dias_prometidos'])} días, {coma(olist['a_tiempo'] * 100)} % a tiempo",
                (olist["dias_prometidos"], olist["a_tiempo"]), xytext=(12, -22),
                textcoords="offset points", color=NARANJA, fontsize=10)
    ax.scatter([modelo["dias_prometidos"]], [modelo["a_tiempo"]], s=90, color=AZUL, zorder=3,
               edgecolor="white", linewidth=1.5)
    ax.annotate(f"Nivel escogido con abril y mayo: {coma(modelo['dias_prometidos'])} días, "
                f"{coma(modelo['a_tiempo'] * 100)} % a tiempo",
                (modelo["dias_prometidos"], modelo["a_tiempo"]), xytext=(10.4, 0.993),
                ha="left", va="center", color=AZUL, fontsize=10,
                arrowprops={"arrowstyle": "-", "color": AZUL, "lw": 0.8})
    ax.annotate("", xy=(misma, olist["a_tiempo"]), xytext=(olist["dias_prometidos"], olist["a_tiempo"]),
                arrowprops={"arrowstyle": "->", "color": GRIS, "lw": 1.2, "ls": "--"})
    ax.text((misma + olist["dias_prometidos"]) / 2, olist["a_tiempo"] - 0.012,
            f"{coma(olist['dias_prometidos'] - misma)} días menos,\nmisma puntualidad",
            ha="center", va="top", color=GRIS, fontsize=10)

    ax.set_xlabel("Días prometidos, en promedio")
    ax.set_ylabel("Pedidos entregados a tiempo")
    ax.set_ylim(0.75, 1.0)
    ticks = [0.75, 0.8, 0.85, 0.9, 0.95, 1.0]
    ax.set_yticks(ticks, [f"{t * 100:.0f} %" for t in ticks])
    ax.grid(True, color="#e5e5e5")
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.set_title("Pedidos de junio a agosto de 2018", loc="left", fontsize=12)
    ax.legend(loc="lower right", frameon=False, fontsize=10)
    fig.tight_layout()

    SALIDA.mkdir(parents=True, exist_ok=True)
    firmar(fig)
    fig.savefig(SALIDA / "promesa_vs_puntualidad.png")
    print("Gráfica en", SALIDA / "promesa_vs_puntualidad.png")


if __name__ == "__main__":
    main()
