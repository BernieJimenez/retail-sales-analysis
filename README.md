# 🛒 Análisis de Ventas Retail | Power BI + DAX

![Power BI](https://img.shields.io/badge/Power%20BI-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)
![DAX](https://img.shields.io/badge/DAX-0078D4?style=for-the-badge&logo=microsoft&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![SQL Server](https://img.shields.io/badge/SQL%20Server-CC2927?style=for-the-badge&logo=microsoftsqlserver&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-D71F00?style=for-the-badge&logo=python&logoColor=white)
![Marimo](https://img.shields.io/badge/Marimo-6C63FF?style=for-the-badge&logo=python&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-8A2BE2?style=for-the-badge&logo=anthropic&logoColor=white)
![IBCS](https://img.shields.io/badge/IBCS-2ECC71?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Completado-brightgreen?style=for-the-badge)

## 📌 Descripción del Problema

Una tienda de comercio electrónico con operaciones en **10 países de Europa y Oceanía** necesitaba entender el comportamiento de sus ventas durante 2011 comparado con el año anterior. El reto principal: los datos tenían problemas de calidad (registros negativos, precios en cero, países sin histórico) y no existía una estructura analítica clara para la toma de decisiones.

**Preguntas de negocio que resuelve este análisis:**
- ¿Cuánto crecimos vs. el año anterior por país y por mes?
- ¿Qué productos concentran el mayor volumen de unidades vendidas?
- ¿El ticket promedio está mejorando o deteriorándose mes a mes?
- ¿Qué países tienen mejor relación entre volumen de transacciones y valor de venta?

---

## 📊 Dataset

| Característica | Detalle |
|---------------|---------|
| Fuente | UCI Machine Learning Repository — Online Retail Dataset |
| Registros | 406,829 transacciones |
| Período | Diciembre 2010 — Diciembre 2011 |
| Países | 37 países (10 con análisis completo PY) |
| Productos | 3,887 SKUs únicos |
| Clientes | 4,372 clientes únicos |

**Problemas de calidad encontrados:**
- 8,905 registros con ventas negativas (2.2%) → devoluciones sin separar
- 40 registros con precio unitario = 0
- 27 países sin histórico de año anterior → factor simulado detectado y documentado

---

## 🏗️ Arquitectura del Pipeline Completo

```
OnlineRetail.csv  (541,909 registros brutos)
        ↓
Python + Pandas  (limpieza y transformación)
    ├── Eliminar registros sin CustomerID
    ├── Filtrar Quantity > 0 y UnitPrice > 0
    ├── Convertir InvoiceDate a datetime
    ├── Calcular columna TotalVenta = Quantity × UnitPrice
    └── Resultado: 406,829 registros limpios
        ↓
SQL Server — Base de datos: RetailDB
    └── Tabla: Ventas  (cargada con SQLAlchemy, chunksize=1000)
        ↓
Power BI Desktop  (conexión directa a SQL Server)
    ├── Ventas (tabla de hechos)  ← desde RetailDB
    │       406,829 registros
    │       Columnas: InvoiceNo, CustomerID, Country,
    │                 Quantity, UnitPrice, TotalVenta, InvoiceDate
    └── Calendario (tabla de dimensión)
            12 columnas (Fecha, Año, Trimestre, Mes, Semana...)
            Jerarquía: Año > Trimestre > Mes
            Relación Many→One con Ventas
```

---

## 🐍 Limpieza y Carga con Python

### Transformaciones aplicadas
```python
import pandas as pd
import sqlalchemy as sa

# Carga del dataset original
df = pd.read_csv("OnlineRetail.csv", encoding="ISO-8859-1")
# Resultado: 541,909 filas originales

# Limpieza
df_clean = df.dropna(subset=['CustomerID']).copy()
df_clean['CustomerID'] = df_clean['CustomerID'].astype(int)

# Filtrar devoluciones y precios inválidos
df_clean1 = df_clean[(df_clean['Quantity'] > 0) & (df_clean['UnitPrice'] > 0)]

# Transformaciones
df_clean1['InvoiceDate'] = pd.to_datetime(df_clean['InvoiceDate'])
df_clean['TotalVenta'] = df_clean['Quantity'] * df_clean['UnitPrice']
# Resultado: 406,829 filas limpias
```

### Exportación a SQL Server
```python
server   = 'localhost'
database = 'RetailDB'
driver   = 'ODBC Driver 17 for SQL Server'

connection_string = f"mssql+pyodbc://{server}/{database}?driver={driver}&trusted_connection=yes"
engine = sa.create_engine(connection_string)

# Carga en chunks para no bloquear la PC
df_clean.to_sql('Ventas', con=engine, if_exists='replace', index=False, chunksize=1000)
# ✅ Datos cargados en la tabla 'Ventas' de RetailDB
```

Power BI se conecta directamente a **SQL Server (RetailDB)** en lugar del CSV, lo que permite mejor rendimiento y escalabilidad.

---

## 📐 Medidas DAX Desarrolladas (40 medidas)

### Métricas Base
```dax
Total Ventas = SUM(Ventas[TotalVenta])

Ticket Promedio = DIVIDE([Total Ventas], [Número de Transacciones], 0)

Clientes Únicos = DISTINCTCOUNT(Ventas[CustomerID])
```

### Patrón IBCS (International Business Communication Standards)
Todas las métricas siguen el estándar IBCS con prefijos AC (Actual) y PY (Previous Year):

```dax
-- Variación absoluta con signo
∆AC Ventas = IF(ISBLANK([PY Ventas]), BLANK(), [AC Ventas] - [PY Ventas])

-- Variación porcentual
∆AC% Ventas = DIVIDE([AC Ventas] - [PY Ventas], [PY Ventas], 0)

-- Top 10 productos por cantidad (con RANKX)
Top 10 Productos AC Qty =
    IF(
        RANKX(ALL(Ventas[Description]), [AC Qty], , DESC, DENSE) <= 10,
        [AC Qty],
        BLANK()
    )

-- Variación por país (solo países con datos reales)
∆AC% Ventas por País =
    VAR PaisesValidos = {"United Kingdom", "Netherlands", "EIRE",
                         "Germany", "France", "Australia",
                         "Switzerland", "Spain", "Belgium", "Sweden"}
    VAR PaisActual = SELECTEDVALUE(Ventas[Country])
    RETURN IF(PaisActual IN PaisesValidos,
              DIVIDE([AC Ventas] - [PY Ventas], [PY Ventas], BLANK()),
              BLANK())
```

### Colores dinámicos IBCS
```dax
_Color ∆AC Ventas =
    IF([∆AC Ventas] >= 0, "#1F7A4A", "#C0392B")
    -- Verde para positivo, Rojo para negativo
```

---

## 📈 Estructura del Reporte

El lienzo está organizado en flujo narrativo vertical (1270 × 2500 px):

```
┌──────────────────────────────────────┐
│  TÍTULO + FILTROS (País, Año/Mes)    │
│  KPIs: Ventas | Ticket | Clientes    │
│         Tx | Qty                     │
├──────────────────────────────────────┤
│  AC Ventas por Mes (tendencia anual) │
├───────────────────┬──────────────────┤
│  ∆AC% por País    │  Crec. Trimestre │
├───────────────────┴──────────────────┤
│  Tabla: Análisis por País (5 cols)   │
│  + AC Ticket por País                │
├──────────────────────────────────────┤
│  Top 10 Productos por Qty            │
├───────────────────┬──────────────────┤
│  AC Tx por Mes    │                  │
├───────────────────┤                  │
│  AC Qty por Mes   │  Top 10 Prod Qty │
├───────────────────┴──────────────────┤
│  AC Ticket por Mes                   │
└──────────────────────────────────────┘
```

---

## 🔍 Hallazgos Principales

1. **Crecimiento general del +42.86%** en ventas vs. año anterior
2. **UK concentra el 81.5%** de las ventas totales (6.77M€ de 8.3M€) — riesgo de concentración
3. **Sweden lidera el crecimiento relativo** con +72.4% ∆AC%, seguido de Australia (+66.7%)
4. **El ticket promedio es consistente** — oscila entre 92€ y 134€, con pico en septiembre/octubre
5. **Noviembre es el mes de mayor volumen** en todas las métricas: ventas, qty y transacciones — patrón estacional pre-navideño claro
6. **REGENCY CAKESTAND 3 TIER** es el producto #1 con 132,870 unidades vendidas

---

## ⚠️ Limitaciones del Análisis

- Los datos PY o PA (año anterior) para 27 de 37 países son estimados con un factor fijo, no datos reales
- Las devoluciones (registros negativos) están incluidas en el total de ventas sin separación

---

## 🛠️ Tecnologías Utilizadas

| Tecnología | Uso |
|-----------|-----|
| **Python** | Limpieza y transformación de datos |
| **Pandas** | Manipulación del DataFrame (541K → 406K registros) |
| **SQLAlchemy** | Conexión y carga a SQL Server |
| **SQL Server** | Base de datos RetailDB, tabla Ventas |
| **Power BI Desktop** | Modelado semántico y visualización |
| **DAX** | 40 medidas con patrones IBCS |
| **MCP** | Auditoría y optimización del modelo semántico |
| **Estándar IBCS** | Nomenclatura AC/PY y colores para reportes |

---

## 📂 Estructura del Repositorio

```
retail-sales-analysis/
│
├── README.md                        ← Este archivo
├── Analisis_Retail.pbix             ← Archivo Power BI
│
├── python/
│   └── Analisis_Online_Retail.py    ← Limpieza + carga a SQL Server
│
├── data/
│   └── online_retail.csv            ← Dataset original (UCI)
│
└── docs/
    └── screenshots/
        ├── dashboard_overview.png
        ├── ventas_por_mes.png
        ├── top10_productos.png
        └── analisis_por_pais.png
```

---

## 🚀 Cómo reproducir este proyecto

**1. Prepara el entorno Python**
```bash
pip install pandas sqlalchemy pyodbc
```

**2. Limpia y carga los datos**
```bash
python python/Analisis_Online_Retail.py
```
Esto crea la tabla `Ventas` en tu base de datos `RetailDB` de SQL Server.

**3. Abre Power BI**
- Abre `Analisis_Retail.pbix`
- Si es necesario, actualiza la cadena de conexión a tu servidor SQL en **Transformar datos → Configuración de origen de datos**

**4. Refresca el modelo**
- Click en **Actualizar** para cargar los datos desde SQL Server

---

*Dataset original: [UCI Online Retail Dataset](https://archive.ics.uci.edu/ml/datasets/Online+Retail)*
