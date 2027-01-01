"""Limpia el dataset Online Retail (UCI) y separa ventas de devoluciones.

Uso: python limpieza.py data/OnlineRetail.csv [--db URL]
"""

import argparse
from pathlib import Path

import pandas as pd

BASE = Path(__file__).parent


def leer(ruta):
    ruta = Path(ruta)
    if ruta.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(ruta, dtype={"InvoiceNo": str, "StockCode": str})
    return pd.read_csv(
        ruta, encoding="ISO-8859-1", dtype={"InvoiceNo": str, "StockCode": str}, low_memory=False
    )


def limpiar(crudo):
    """Devuelve (ventas, devoluciones), solo con filas que tienen cliente.

    Las facturas que empiezan por «C» son cancelaciones, con cantidad negativa.
    Todas van a devoluciones, también si su precio es cero.
    El resto de filas con precio o cantidad no positivos queda fuera de las dos tablas.
    """
    datos = crudo.dropna(subset=["CustomerID"]).copy()
    datos["CustomerID"] = datos["CustomerID"].astype(int)
    datos["InvoiceDate"] = pd.to_datetime(datos["InvoiceDate"])
    datos["TotalVenta"] = datos["Quantity"] * datos["UnitPrice"]
    cancelada = datos["InvoiceNo"].str.startswith("C")
    ventas = datos[~cancelada & (datos["Quantity"] > 0) & (datos["UnitPrice"] > 0)]
    devoluciones = datos[cancelada]
    return ventas.reset_index(drop=True), devoluciones.reset_index(drop=True)


def resumen(ventas, devoluciones):
    bruto = ventas["TotalVenta"].sum()
    por_pais = ventas.groupby("Country")["TotalVenta"].sum().sort_values(ascending=False)
    por_cliente = ventas.groupby("CustomerID")["TotalVenta"].sum().sort_values(ascending=False)
    decimo = por_cliente.head(len(por_cliente) // 10).sum()
    return {
        "Líneas de venta": f"{len(ventas):,}",
        "Líneas de devolución": f"{len(devoluciones):,}",
        "Facturas": f"{ventas['InvoiceNo'].nunique():,}",
        "Clientes": f"{ventas['CustomerID'].nunique():,}",
        "Ventas brutas": f"£{bruto:,.0f}",
        "Devoluciones": f"£{-devoluciones['TotalVenta'].sum():,.0f}",
        "Ventas netas": f"£{bruto + devoluciones['TotalVenta'].sum():,.0f}",
        "Ticket medio": f"£{bruto / ventas['InvoiceNo'].nunique():,.2f}",
        f"Peso de {por_pais.index[0]}": f"{por_pais.iloc[0] / bruto:.1%}",
        "Peso del 10 % de clientes que más compra": f"{decimo / bruto:.1%}",
    }


def grafico_mensual(ventas, devoluciones, destino):
    import matplotlib.pyplot as plt

    todo = pd.concat([ventas, devoluciones])
    neto = todo.groupby(todo["InvoiceDate"].dt.to_period("M"))["TotalVenta"].sum() / 1000
    etiquetas = [f"{p.month:02d}/{p.year % 100}" for p in neto.index]
    fondo, suave = "#fcfcfb", "#52514e"
    fig, ax = plt.subplots(figsize=(9, 4.6), dpi=160, facecolor=fondo)
    fig.subplots_adjust(top=0.82, left=0.04, right=0.97, bottom=0.1)
    fig.text(0.02, 0.94, "Las ventas se aceleran desde septiembre", fontsize=13, weight="bold")
    fig.text(
        0.02, 0.885, "Ventas netas por mes, en miles de libras. Diciembre de 2011 llega al día 9.",
        fontsize=9.5, color=suave,
    )  # fmt: skip
    colores = ["#2a78d6"] * (len(neto) - 1) + ["#c3c2b7"]
    barras = ax.bar(etiquetas, neto, color=colores, width=0.7)
    ax.bar_label(barras, fmt="%.0f", padding=3, fontsize=9, color=suave)
    ax.set_facecolor(fondo)
    ax.set_yticks([])
    ax.tick_params(length=0, colors=suave)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#c3c2b7")
    fig.savefig(destino)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archivo", help="CSV o Excel de Online Retail")
    parser.add_argument("--db", help="URL de SQLAlchemy donde cargar las tablas (opcional)")
    args = parser.parse_args()

    ventas, devoluciones = limpiar(leer(args.archivo))
    for nombre, valor in resumen(ventas, devoluciones).items():
        print(f"{nombre}: {valor}")
    grafico_mensual(ventas, devoluciones, BASE / "docs" / "ventas-mensuales.png")

    if args.db:
        from sqlalchemy import create_engine

        with create_engine(args.db).begin() as conexion:
            ventas.to_sql("Ventas", conexion, if_exists="replace", index=False, chunksize=1000)
            devoluciones.to_sql(
                "Devoluciones", conexion, if_exists="replace", index=False, chunksize=1000
            )


if __name__ == "__main__":
    main()
