# Ventas de una tienda online británica

Análisis de las ventas de un mayorista británico de regalos entre diciembre de 2010 y diciembre de 2011. Limpieza en Python y modelo con 40 medidas DAX en Power BI.

![Ventas netas por mes](docs/ventas-mensuales.png)

## Resultados

| Dato | Valor |
| --- | --- |
| Ventas netas | £8.30 millones (£8.91 brutas menos £0.61 en devoluciones) |
| Facturas y clientes | 18,532 facturas de 4,338 clientes |
| Ticket medio | £480.87 |
| Reino Unido | 82.0 % de las ventas |
| 10 % de clientes que más compra | 61.3 % de las ventas |

Salvo las ventas netas y el gráfico, las cifras se calculan sobre ventas brutas. Hay dos dependencias claras: un país y un grupo pequeño de clientes. Además, el trimestre fuerte empieza en septiembre, así que el inventario tiene que estar listo antes.

## Decisiones sobre los datos

- **Filas sin cliente:** quedan fuera, porque no permiten analizar clientes. El dataset pasa de 541,909 filas a 406,829.
- **Devoluciones:** 8,905 filas de facturas canceladas (empiezan por «C»). Van a una tabla aparte en vez de mezclarse con las ventas.
- **Por qué importa separarlas:** el producto con más venta bruta, *Paper Craft, Little Birdie* (£168,470), es un solo pedido de 80,995 unidades que se canceló. En ventas netas, el primero es *Regency Cakestand 3 Tier* (£132,870).
- **Precio cero:** 40 filas que no son ventas y no se cuentan.
- **Duplicados:** hay 5,225 filas idénticas. Se conservan, porque el dataset no permite saber si son errores o líneas repetidas de una misma factura.

## Límite importante: no hay año anterior

Los datos cubren 13 meses, así que **no se puede calcular un crecimiento interanual**. Las medidas `PY` del archivo de Power BI son un escenario simulado: multiplican las ventas actuales por un factor fijo por país (0.70 por defecto). Sirven para mostrar el formato de variaciones IBCS, pero sus porcentajes no describen el negocio.

El archivo de Power BI también es anterior a la separación de devoluciones: su tabla `Ventas` las incluye, y por eso su total coincide con las ventas netas.

## Contenido

| Archivo | Qué es |
| --- | --- |
| `Analisis retail.pbix` | Modelo y reporte de Power BI |
| `medidas.dax` | Las 40 medidas en texto, para leerlas sin abrir Power BI |
| `limpieza.py` | Limpieza, resumen y gráfico |
| `tests/` | Pruebas de la limpieza |

## Uso

Descarga [Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) y descomprímelo en `data/`. El script acepta CSV o Excel; ajusta el nombre al del archivo descargado.

```bash
pip install -r requirements.txt
python limpieza.py "data/Online Retail.xlsx"
pytest
```

Con `--db` y una URL de SQLAlchemy, las tablas `Ventas` y `Devoluciones` se cargan en una base de datos. El reporte de Power BI lee de SQL Server, base `RetailDB`.

Antes de usar `--db`:

- SQL Server necesita un driver que no está en `requirements.txt`, por ejemplo `pip install pyodbc`, además del driver ODBC de Microsoft.
- Las tablas `Ventas` y `Devoluciones` que ya existan se reemplazan. La tabla `Ventas` que escribe el script no incluye devoluciones; la del archivo de Power BI sí. Para no mezclarlas, usa una base distinta de `RetailDB`.

## Fuente y licencia

Datos: Chen, D. (2015). *Online Retail*. UCI Machine Learning Repository, CC BY 4.0. Código: [MIT](LICENSE).
