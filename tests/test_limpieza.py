import pandas as pd
import pytest

from limpieza import limpiar, resumen


@pytest.fixture
def crudo():
    columnas = ["InvoiceNo", "Quantity", "UnitPrice", "CustomerID", "Country"]
    filas = [
        ("1", 2, 5.0, 10.0, "United Kingdom"),
        ("2", 1, 4.0, 11.0, "France"),
        ("C3", -1, 5.0, 10.0, "United Kingdom"),
        ("4", 1, 0.0, 10.0, "United Kingdom"),
        ("5", 3, 2.0, None, "United Kingdom"),
    ]
    return pd.DataFrame(filas, columns=columnas).assign(InvoiceDate="2011-01-04 10:00:00")


def test_separa_ventas_y_devoluciones(crudo):
    ventas, devoluciones = limpiar(crudo)
    assert list(ventas["InvoiceNo"]) == ["1", "2"]
    assert list(devoluciones["InvoiceNo"]) == ["C3"]


def test_total_por_linea(crudo):
    ventas, devoluciones = limpiar(crudo)
    assert ventas["TotalVenta"].sum() == 14
    assert devoluciones["TotalVenta"].sum() == -5


def test_resumen_descuenta_devoluciones(crudo):
    datos = resumen(*limpiar(crudo))
    assert datos["Ventas netas"] == "£9"
    assert datos["Ticket medio"] == "£7.00"
