import sqlite3

import pandas as pd
import pytest

import limpieza
from limpieza import leer, limpiar, resumen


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


def test_cancelada_con_precio_cero_es_devolucion(crudo):
    crudo.loc[crudo["InvoiceNo"] == "C3", "UnitPrice"] = 0.0
    ventas, devoluciones = limpiar(crudo)
    assert list(ventas["InvoiceNo"]) == ["1", "2"]
    assert list(devoluciones["InvoiceNo"]) == ["C3"]


def test_conserva_los_duplicados(crudo):
    ventas, _ = limpiar(pd.concat([crudo, crudo]))
    assert list(ventas["InvoiceNo"]) == ["1", "2", "1", "2"]


@pytest.mark.parametrize("extension", ["csv", "xlsx"])
def test_leer_conserva_facturas_y_fechas(tmp_path, extension):
    # Como en el original: facturas numéricas y canceladas en la misma columna, fecha mes/día.
    datos = pd.DataFrame(
        {
            "InvoiceNo": [536365, "C536379"],
            "StockCode": [22423, "D"],
            "Quantity": [6, -1],
            "InvoiceDate": ["12/1/2010 8:26", "12/13/2010 9:41"],
            "UnitPrice": [2.5, 1.0],
            "CustomerID": [17850, 14527],
            "Country": "United Kingdom",
        }
    )
    ruta = tmp_path / f"datos.{extension}"
    if extension == "csv":
        datos.to_csv(ruta, index=False)
    else:
        datos["InvoiceDate"] = pd.to_datetime(datos["InvoiceDate"])
        datos.to_excel(ruta, index=False)

    ventas, devoluciones = limpiar(leer(ruta))
    assert list(ventas["InvoiceNo"]) == ["536365"]
    assert list(ventas["StockCode"]) == ["22423"]
    assert ventas["InvoiceDate"][0] == pd.Timestamp("2010-12-01 08:26")
    assert list(devoluciones["InvoiceNo"]) == ["C536379"]
    assert devoluciones["InvoiceDate"][0] == pd.Timestamp("2010-12-13 09:41")


def test_script_completo(crudo, tmp_path, monkeypatch, capsys):
    # BASE apunta a una carpeta temporal para no reemplazar el gráfico publicado en docs/.
    monkeypatch.setenv("MPLBACKEND", "Agg")
    monkeypatch.setattr(limpieza, "BASE", tmp_path)
    (tmp_path / "docs").mkdir()
    crudo.assign(StockCode="A").to_csv(tmp_path / "datos.csv", index=False)
    base = tmp_path / "retail.db"
    argumentos = ["limpieza.py", str(tmp_path / "datos.csv"), "--db", f"sqlite:///{base.as_posix()}"]
    monkeypatch.setattr("sys.argv", argumentos)

    limpieza.main()

    assert "Ventas netas: £9" in capsys.readouterr().out
    assert (tmp_path / "docs" / "ventas-mensuales.png").stat().st_size > 0
    conexion = sqlite3.connect(base)
    assert conexion.execute("SELECT SUM(TotalVenta) FROM Ventas").fetchone() == (14,)
    assert conexion.execute("SELECT SUM(TotalVenta) FROM Devoluciones").fetchone() == (-5,)
    conexion.close()
