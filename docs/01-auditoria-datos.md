# 01 — Auditoría de `horalux.db`

Qué hay realmente dentro del archivo, tabla por tabla. **Lee esto antes de invertir tiempo en
cualquier tabla**: la mayoría no sirve, y el `DATA_REALITY_CHECK.md` original promete cosas
que no están.

Archivo auditado: `data/horalux.db` — 756 MB, 8 tablas, 2,249,676 registros nominales.

---

## Fuentes de origen (verificadas)

Los tres datasets están en la Plataforma Nacional de Datos Abiertos, publicados por
**OSINERGMIN** y bajo licencia Open Data Commons Attribution (ODC-BY). Cada uno trae CSV,
metadatos DOCX y **diccionario de datos XLSX**.

| Tabla | Dataset de origen | Diccionario |
|---|---|---|
| `interruption_records` | [Indicadores de Calidad de Suministro (SAIDI, SAIFI)](https://www.datosabiertos.gob.pe/dataset/indicadores-de-calidad-de-suministro-de-las-empresas-de-distribuci%C3%B3n-el%C3%A9ctrica-nivel) | [XLSX](https://www.datosabiertos.gob.pe/sites/default/files/Diccionario%20de%20datos%20indicadores%20SAIDI%20SAIFI.xlsx) |
| `consumption_records` | [Reporte del consumo de energía eléctrica (kWh-mes)](https://www.datosabiertos.gob.pe/dataset/reporte-del-consumo-de-energ%C3%ADa-el%C3%A9ctrica-kwh-mes-organismo-supervisor-de-la-inversi%C3%B3n-en) | [XLSX](https://www.datosabiertos.gob.pe/sites/default/files/Diccionario%20de%20datos%20Facturacion%20Electrica_1.xlsx) |
| `substation_records` | [Subestaciones de Distribución de Energía Eléctrica](https://www.datosabiertos.gob.pe/dataset/subestaciones-de-distribuci%C3%B3n-de-energ%C3%ADa-el%C3%A9ctrica-organismo-supervisor-de-la-inversi%C3%B3n-en) | [XLSX](https://www.datosabiertos.gob.pe/sites/default/files/Diccionario%20de%20datos%20indicadores%20SED_0.xlsx) |

⚠️ **Las subestaciones las publica OSINERGMIN, no MINEM**, pese a que la base las etiqueta
`source = 'MINEM_2023'`.

⚠️ El portal responde **HTTP 418** a `curl`/`wget`. Hay que descargar desde el navegador o
pasar cabeceras de navegador (`User-Agent` + `Referer`).

Definiciones oficiales del target, textuales del diccionario:

> **SAIDI** — duración de interrupción media por usuario, en **horas / usuario-mes**
> **SAIFI** — frecuencia de interrupción media por usuario, en **interrupciones / usuario-mes**

Copia local de los tres diccionarios en [`fuentes/`](fuentes/).

---

## Resumen ejecutivo

| Tabla | Filas | Periodo | Veredicto |
|---|---|---|---|
| `interruption_records` | 51,006 | 2004 – 2025/02 | ⭐ **Usable.** Es el corazón del reto |
| `substation_records` | 135,154 | snapshot 2023 | ✅ Usable con reservas (2 columnas nulas) |
| `consumption_records` | 1,118,911 | 2022 – 2024 | ⚠️ Usable a medias (4 columnas 100% nulas) |
| `coes_data_records` | 942,564 | — | ❌ **Inutilizable.** Parseo fallido |
| `coes_interruption_events` | 2,041 | 2014 – 2017 | ❌ Muy chica y desalineada temporalmente |
| `grid_load_records` | **0** | — | ❌ Vacía |
| `minem_statistics` | **0** | — | ❌ Vacía |
| `dataset_metadata` | **0** | — | ❌ Vacía |

**De 756 MB, lo aprovechable son ~5 MB en CSV.** El resto es una tabla rota que ocupa el
grueso del archivo.

---

## ⭐ `interruption_records` — la tabla buena

Panel casi perfecto. Una fila por (empresa, sistema eléctrico, año-mes) con los indicadores
oficiales de calidad de suministro.

```
51,006 filas · 2004-01 a 2025-02 · ~230 sistemas × 12 meses × 21 años
Restricción UNIQUE: (codigo_empresa, cod_sist_elec, año, mes)
Ninguna columna con nulos.
```

Densidad del panel por año:

| Años | Filas/año | Empresas | Sistemas |
|---|---|---|---|
| 2004 | 634 (parcial) | 14 | 162 |
| 2005–2009 | ~2,200 | 17–19 | 166–185 |
| 2010–2013 | ~2,450 | 18–20 | 206–233 |
| 2014–2024 | ~2,700 | 20–23 | 221–231 |
| 2025 | 232 (solo ene + 8 filas de feb) | 21 | 224 |

**Rotación del panel:** 320 sistemas distintos aparecen a lo largo de la historia, pero solo
~230 en un año dado. Entre 2023 y 2024: 227 sistemas en 2023, 230 en 2024, **223 en ambos** →
7 sistemas nuevos aparecen en 2024 sin historia previa (84 filas). Este *cold-start natural*
es la base de una decisión de diseño importante (ver doc 03 §5).

### Distribución del target (SAIDI)

```
n=51,006   media=5.41   máx=685.90   mín=0
11% de las filas tienen SAIDI exactamente 0
```

Distribución para 2020+:

| Rango (horas) | Filas | |
|---|---|---|
| 0 | 1,042 | 8% |
| < 1 | 4,301 | 33% |
| 1 – 3 | 3,405 | 26% |
| 3 – 8 | 2,791 | 21% |
| 8 – 20 | 1,685 | 13% |
| 20 – 50 | 340 | 3% |
| 50+ | 45 | 0.3% |

Cola pesadísima y masa en cero. **Esta forma es la razón de casi todas las decisiones del
reto**: obliga a usar RMSLE en vez de RMSE, y crea la trampa del log (doc 03 §4).

### Identidad verificada

`saidi = saidi_gen + saidi_tra + saidi_dis` se cumple exactamente en **las 51,006 filas**
(tolerancia 0.001). Lo mismo para SAIFI. Consecuencia práctica: **las componentes no se
pueden entregar para el test**, son el target sumado.

### Empresas (2024)

23 empresas. Las 5 mayores concentran la mitad de los sistemas:

| Código | Empresa | Sistemas | SAIDI medio |
|---|---|---|---|
| ELC | ELECTROCENTRO | 36 | 4.12 |
| HID | HIDRANDINA | 35 | 5.07 |
| EOR | ELECTRO ORIENTE | 25 | 4.60 |
| ESE | ELECTRO SUR ESTE | 20 | 3.88 |
| ESM | ELECTRO DUNAS | 20 | 3.21 |
| … | … | … | … |
| EDN | PLUZ ENERGIA PERU | 13 | **10.20** |
| LDS | LUZ DEL SUR | 3 | 2.00 |

Hay 7 empresas con un solo sistema. La variable empresa es informativa pero muy desbalanceada.

---

## ✅ `substation_records` — usable, con dos trampas

Snapshot único (`fecha_corte = 20250527`, datos con `fecha_emision = 20231231`). Una fila por
subestación de distribución.

```
135,154 filas · 792 sistemas distintos · 100% con coordenadas
```

### ⚠️ Trampa 1: dos columnas están 100% nulas

```
max_demanda_total : 135,154 / 135,154 nulas  (100%)
factor_carga      : 135,154 / 135,154 nulas  (100%)
```

**Esto ya nos costó un experimento mal medido** — la primera versión del análisis de tablas
auxiliares usaba ambas columnas y por lo tanto entrenaba con dos columnas de NaN. No las uses.

La demanda máxima **sí está disponible**, pero desagregada: `max_demanda_sp` (servicio
particular) y `max_demanda_ap` (alumbrado público), ambas sin nulos. La demanda total se
reconstruye sumándolas.

### ⚠️ Trampa 2: las coordenadas identifican el país al instante

```
latitud  : -18.35 .. -2.44
longitud : -81.31 .. -68.83
```

Ese rectángulo es exactamente Perú. Un solo par pegado en Google Maps revienta cualquier
anonimización. **Hay que transformarlas** antes de publicar (ver doc 04).

### Columnas utilizables

| Columna | Nulos | Notas |
|---|---|---|
| `cod_sistema` | 0 | clave de join |
| `potencia_instalada` | 0 | kVA |
| `max_demanda_sp` / `max_demanda_ap` | 0 | kW; súmalas para la demanda total |
| `tension_primaria` | 0 | 6 valores: 10 kV (43%), 22,9 kV (30%), 13,2 kV (26%), resto marginal |
| `tension_secundaria` | 0 | mayoritariamente 380/220 V |
| `propiedad` | 0 | `Distribuidora` (77%) / `Tercero` (23%) |
| `empresa` | 0 | |
| `latitud` / `longitud` | 0 | ⚠️ transformar antes de publicar |
| `coord_x` / `coord_y` | 0 | UTM; redundante con lat/lon, **también hay que quitarlas** |

---

## ⚠️ `consumption_records` — mutilada pero rescatable

Consumo y clientes por (empresa, sistema, tarifa, tipo, mes).

```
1,118,911 filas · 2022–2024 · 378 sistemas · 24 empresas · 61 tarifas
```

### Columnas 100% nulas o vacías

```
kwh_consumed : 1,118,911 / 1,118,911  nulas   (100%)
department   : 1,118,911 / 1,118,911  vacías  (100%)
province     : 1,118,911 / 1,118,911  vacías  (100%)
district     : 1,118,911 / 1,118,911  vacías  (100%)
```

La desagregación geográfica prometida en `DATA_REALITY_CHECK.md` **no existe** en la tabla.

### Lo que sí sirve

`customer_count` y `average_kwh_per_customer` están completos. **El consumo en kWh se
reconstruye multiplicándolos**:

```sql
SUM(customer_count * average_kwh_per_customer) AS kwh
```

Verificado que da magnitudes coherentes: p. ej. `SE0007` en 2022-01 → 44,071 clientes y
7.44 GWh, que es un consumo residencial plausible para un sistema de ese tamaño.

Segmentación disponible vía `consumption_type`: Residencial (69%), Comercial (21%),
Industrial (10%), Alumbrado Público (0.2%). Y `company_group`: PUBLICAS (88%), PRIVADAS (11%),
MUNICIPAL (1%).

**Limitación temporal:** solo 2022–2024. Para el reto se corta en 2023, así que aporta un
snapshot estático, no una serie.

---

## ❌ `coes_data_records` — escombros de un parseo fallido

Es el 82% de los registros de la base y el grueso de los 756 MB. **No es data.**

```
942,564 filas
· 931,857 sin título de tabla        (98.9%)
· 551,464 sin año                    (58.5%)
· 942,564 sin row_data_json          (100%  — el campo está vacío)
·       0 con date_value             (ni una sola fila con fecha)
· 609,125 sin nombre en value_1_name; 287,645 con "Unnamed: 0"
· solo 20,115 filas tienen `company` no vacío  (2%)
```

Y en las filas nominalmente completas los campos están **cruzados**:

```
category:       transfers
year:           2013
company:        (vacío)
equipment_name: -0.000612096966     ← un float en el campo de nombre de equipo
value_1:        8024.8683040320011
value_1_name:   Unnamed: 0          ← la cabecera nunca se recuperó
unit:           (vacío)
```

**Diagnóstico:** el parser leyó las 470 hojas de Excel sin detectar dónde empezaba la tabla ni
cuál era la fila de cabecera, y volcó celdas arbitrarias en columnas arbitrarias. `pandas` puso
`Unnamed: 0` porque leyó una hoja sin encabezados y nadie revisó el resultado.

**No es recuperable desde la base de datos.** Recuperar esta información exige rehacer el
parseo desde los Excel originales de los anuarios COES, hoja por hoja, definiendo el rango de
cada tabla a mano. Es un proyecto en sí mismo, no un arreglo.

El reto **no usa ni una fila de esta tabla**.

---

## ❌ `coes_interruption_events` — buena calidad, inservible por tamaño

```
2,041 filas · solo 2014–2017 · energía interrumpida en MWh por evento
causas: falla_equipo (90%), maniobra (6%), otra (4%)
```

La calidad es buena (timestamps, equipo, tensión, causa, área). El problema es el tamaño y la
ventana: 4 años que no se solapan con el periodo de test del reto (2024), y 2,041 eventos son
insuficientes para entrenar cualquier cosa. Descartada.

---

## ❌ Tablas vacías

`grid_load_records`, `minem_statistics` y `dataset_metadata` tienen **0 filas** pese a estar
documentadas y con índices creados. El esquema existe, la carga nunca ocurrió.

Nota: `grid_load_records` habría sido la tabla más valiosa del proyecto — demanda horaria del
SEIN con generación por tecnología. Si alguien quiere ampliar la data en el futuro, ese es el
hueco que más vale la pena llenar.

---

## Joins verificados

Las tres tablas útiles se unen por el código de sistema eléctrico, con nombres distintos:

```
interruption_records.cod_sist_elec
  = consumption_records.electrical_system_code
  = substation_records.cod_sistema
```

Cobertura medida contra los sistemas que aparecen en `interruption_records`:

| Tabla | Sistemas que cruzan | Cobertura |
|---|---|---|
| `consumption_records` | 234 de 378 propios | **97.8%** de las filas del panel |
| `substation_records` | 229 de 792 propios | **98.4%** de las filas del panel |

Ambas tablas auxiliares tienen más sistemas de los que necesita el reto (378 y 792 contra
~230); el exceso corresponde a sistemas que no reportan indicadores de calidad.

---

## Cómo reproducir esta auditoría

```bash
SQLITE="/c/Program Files/sqlite-tools-win-x64-3530400/sqlite3"

# inventario
"$SQLITE" data/horalux.db ".tables"
"$SQLITE" data/horalux.db ".schema"
for t in interruption_records consumption_records substation_records \
         grid_load_records coes_data_records coes_interruption_events \
         minem_statistics dataset_metadata; do
  echo -n "$t: "; "$SQLITE" data/horalux.db "SELECT COUNT(*) FROM $t;"
done

# la comprobación que más importa: nulidad real por columna
"$SQLITE" -header -column data/horalux.db "
SELECT COUNT(*) tot,
       SUM(kwh_consumed IS NULL) sin_kwh,
       SUM(department='' OR department IS NULL) sin_depto
FROM consumption_records;"
```

**Lección general:** en esta base, `COUNT(*)` miente sobre la utilidad. Cuenta nulos por
columna antes de confiar en cualquier tabla.
