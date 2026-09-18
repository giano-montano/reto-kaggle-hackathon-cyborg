# 02 — Diccionario de datos

Dos partes: el **esquema origen** (lo que hay en `horalux.db`) y el **esquema destino** (los
CSVs anonimizados que se van a publicar en Kaggle). Quien escriba el script de generación
necesita ambos.

---

## Parte A — Esquema origen

### A.1 `interruption_records`

Indicadores oficiales de calidad de suministro por (empresa, sistema eléctrico, mes).
Fuente: OSINERGMIN.

| Columna | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PK | |
| `fecha_corte` | INTEGER | Fecha de extracción del dataset (`YYYYMMDD`). **Constante, sin valor predictivo** |
| `fecha_emision` | INTEGER | Fecha de emisión del reporte (`YYYYMMDD`) |
| `año` | INTEGER | Año del periodo reportado |
| `mes` | INTEGER | ⚠️ **No es 1–12**: es `YYYYMM` (p. ej. `202210`). El mes del año se obtiene con `mes % 100` |
| `codigo_empresa` | VARCHAR(50) | Código corto de la distribuidora (`HID`, `LDS`, `ELC`…) |
| `nombre_empresa` | VARCHAR(200) | Razón social |
| `cod_sist_elec` | VARCHAR(50) | **Clave de join** con las otras tablas (`SE0133`) |
| `nom_sist_elec` | VARCHAR(200) | Nombre del sistema (`LDS-LIMA SUR`). Delata la geografía |
| `saidi` | FLOAT | 🎯 **TARGET.** Horas de interrupción promedio por usuario en el mes |
| `saidi_gen` | FLOAT | Parte del SAIDI atribuible a generación |
| `saidi_tra` | FLOAT | Parte atribuible a transmisión |
| `saidi_dis` | FLOAT | Parte atribuible a distribución (red propia) |
| `saifi` | FLOAT | Número de interrupciones promedio por usuario en el mes |
| `saifi_gen/_tra/_dis` | FLOAT | Descomposición análoga |
| `source` | VARCHAR(50) | `OSINERGMIN_CSV`, constante |

**Identidades verificadas en el 100% de las filas:**
```
saidi = saidi_gen + saidi_tra + saidi_dis
saifi = saifi_gen + saifi_tra + saifi_dis
```
⚠️ Por eso las componentes **solo pueden entregarse en el train**. En el test son el target.

**Interpretación de la descomposición** (útil como feature): un sistema con `saidi_tra` alto
falla por problemas *aguas arriba* (la red de transmisión que lo alimenta); uno con
`saidi_dis` alto falla por su propia red de distribución. Son regímenes de falla distintos y
persistentes en el tiempo.

---

### A.2 `substation_records`

Inventario de subestaciones de distribución. Fuente: OSINERGMIN (la base la etiqueta `MINEM_2023`, pero el dataset lo publica OSINERGMIN — ver doc 01). Snapshot único con datos a
2023-12-31.

| Columna | Tipo | Nulos | Descripción |
|---|---|---|---|
| `codigo` | VARCHAR(50) | 0 | ID de la subestación |
| `cod_sistema` | VARCHAR(50) | 0 | **Clave de join** |
| `nombre_sistema` | VARCHAR(200) | 0 | Delata la geografía |
| `empresa` | VARCHAR(100) | 0 | Distribuidora responsable |
| `tension_primaria` | VARCHAR(50) | 0 | `10 kV` (43%), `22,9 kV` (30%), `13,2 kV` (26%), `7,62 kV`, `2,3 kV`, `12 kV`. **Texto con coma decimal**, hay que parsear |
| `tension_secundaria` | VARCHAR(50) | 0 | Mayoritariamente `380/220 V` |
| `potencia_instalada` | FLOAT | 0 | kVA instalados |
| `max_demanda_sp` | FLOAT | 0 | Demanda máxima, servicio particular (kW) |
| `max_demanda_ap` | FLOAT | 0 | Demanda máxima, alumbrado público (kW) |
| `max_demanda_total` | FLOAT | **135,154 (100%)** | ❌ **VACÍA.** Usa `sp + ap` |
| `factor_carga` | FLOAT | **135,154 (100%)** | ❌ **VACÍA** |
| `propiedad` | VARCHAR(50) | 0 | `Distribuidora` (77%) / `Tercero` (23%) |
| `latitud` / `longitud` | FLOAT | 0 | ⚠️ **Coordenadas reales.** Transformar antes de publicar |
| `coord_x` / `coord_y` | FLOAT | 0 | UTM. Redundantes y también delatoras: **eliminar** |

Agregados por sistema que resultaron útiles como features:

```sql
SELECT cod_sistema AS sis,
       COUNT(*)                                     AS n_sub,
       SUM(potencia_instalada)                      AS pot_inst,
       AVG(potencia_instalada)                      AS pot_avg,
       MAX(potencia_instalada)                      AS pot_max,
       SUM(max_demanda_sp + max_demanda_ap)         AS md_tot,
       SUM(max_demanda_ap)
         / (SUM(max_demanda_sp)+SUM(max_demanda_ap)+0.01) AS ap_share,
       AVG(latitud) AS lat, AVG(longitud) AS lon,
       MAX(latitud)-MIN(latitud)   AS lat_spread,   -- extensión geográfica del sistema
       MAX(longitud)-MIN(longitud) AS lon_spread,
       COUNT(DISTINCT tension_primaria)             AS n_tens,
       SUM(propiedad='Tercero')*1.0/COUNT(*)        AS tercero_share
FROM substation_records GROUP BY 1;
```

`lat_spread`/`lon_spread` son proxies de qué tan disperso es un sistema — un sistema rural
extenso falla distinto a uno urbano compacto. Sobreviven a la transformación de coordenadas.

---

### A.3 `consumption_records`

Clientes y consumo por (empresa, sistema, tarifa, tipo, mes). Fuente: OSINERGMIN.

| Columna | Tipo | Nulos | Descripción |
|---|---|---|---|
| `year_month` | INTEGER | 0 | `YYYYMM` |
| `company_code` / `company_name` | VARCHAR | 0 | |
| `company_group` | VARCHAR(50) | 0 | `PUBLICAS` (88%) / `PRIVADAS` (11%) / `MUNICIPAL` (1%) |
| `electrical_system_code` | VARCHAR(50) | 0 | **Clave de join** |
| `tariff_code` / `tariff_description` | VARCHAR | 0 | 61 tarifas distintas |
| `consumption_type` | VARCHAR(100) | 0 | `Residencial` (69%), `Comercial` (21%), `Industrial` (10%), `Alumbrado Publico` (0.2%) |
| `customer_count` | INTEGER | 0 | Nº de clientes. Rango 1 – 102,380 |
| `average_kwh_per_customer` | FLOAT | 0 | kWh promedio por cliente |
| `kwh_consumed` | FLOAT | **100%** | ❌ **VACÍA.** Reconstruir: `customer_count * average_kwh_per_customer` |
| `billing_amount` | FLOAT | 100% | ❌ VACÍA |
| `department` / `province` / `district` | VARCHAR | **100% vacías** | ❌ Sin desagregación geográfica |

Agregados por sistema que resultaron útiles:

```sql
SELECT electrical_system_code AS sis, year,
       SUM(customer_count)                              AS clientes,
       SUM(customer_count*average_kwh_per_customer)     AS kwh,
       SUM(CASE WHEN consumption_type='Residencial'
                THEN customer_count END)                AS res,
       SUM(CASE WHEN consumption_type='Industrial'
                THEN customer_count END)                AS ind
FROM consumption_records
WHERE electrical_system_code IS NOT NULL
GROUP BY 1,2;
```

Derivadas con sentido físico: `kwh/clientes` (intensidad de consumo),
`pot_inst/clientes` (holgura de capacidad por cliente — un sistema apretado falla más),
`res/clientes` (perfil residencial vs. industrial).

---

## Parte B — Esquema destino (lo que se publica en Kaggle)

Todo anonimizado según el doc 04. **Ninguna columna con nombre o valor que permita
identificar el país, la entidad o el año.**

### B.1 `train.csv` — ~48,000 filas

| Columna | Tipo | Descripción |
|---|---|---|
| `system_id` | str | `SYS_001` … `SYS_320`. Sistema eléctrico anonimizado |
| `company_id` | str | `EMP_01` … `EMP_23` |
| `t` | int | Índice temporal: 1 = primer mes de la serie, creciente de uno en uno |
| `month` | int | Mes del año, 1–12 (se conserva para que la estacionalidad sea aprendible) |
| `target` | float | 🎯 El SAIDI. Sin nombrarlo |
| `target_a` | float | Componente de generación |
| `target_b` | float | Componente de transmisión |
| `target_c` | float | Componente de distribución |
| `freq` | float | El SAIFI (nº de interrupciones). Feature auxiliar valioso |

Nota: `target = target_a + target_b + target_c` es una identidad que los participantes pueden
descubrir. No es un problema — es información legítima del train.

### B.2 `test.csv` — 2,715 filas

| Columna | Descripción |
|---|---|
| `id` | Identificador de fila para la submission |
| `system_id`, `company_id`, `t`, `month` | Igual que en train |

**Sin** `target`, `target_a/b/c` ni `freq`.

### B.3 `substations.csv` — ~135,000 filas

| Columna | Descripción |
|---|---|
| `system_id` | Clave de join |
| `installed_power` | `potencia_instalada` |
| `max_demand_a` / `max_demand_b` | `max_demanda_sp` / `max_demanda_ap` |
| `voltage_primary` / `voltage_secondary` | Parseados a número |
| `ownership` | `Distribuidora` / `Tercero`, recodificado a `A`/`B` |
| `x` / `y` | **Coordenadas transformadas** (centradas y rotadas, ver doc 04) |

### B.4 `consumption.csv` — 125,994 filas (solo hasta 2023)

| Columna | Descripción |
|---|---|
| `system_id`, `company_id`, `t`, `month` | |
| `tariff_id` | Tarifa recodificada |
| `segment` | `Residencial`/`Comercial`/`Industrial`/`Alumbrado` → `R`/`C`/`I`/`A` |
| `customers` | `customer_count` |
| `kwh_per_customer` | `average_kwh_per_customer` |

### B.5 `sample_submission.csv` — 2,715 filas

```csv
id,target
1,2.5
2,2.5
...
```

### B.6 `solution.csv` — privado, se sube al wizard de Kaggle

```csv
id,target,Usage
1,3.412,Public
2,0.881,Private
...
```

`Usage` ∈ {`Public`, `Private`}, en proporción 30/70. Ver doc 05.

---

## Checklist para el script de generación

- [ ] `mes % 100` para obtener el mes del año — no usar `mes` directo
- [ ] Cortar `consumption` en 2023 (no filtrar por `year_month` de 2024)
- [ ] Excluir `saidi_*` y `saifi_*` del test
- [ ] Excluir enero–febrero 2025 de todo (reserva)
- [ ] Eliminar `coord_x`, `coord_y`, `nom_sist_elec`, `nombre_sistema`, `nombre_empresa`,
      `fecha_corte`, `fecha_emision`, `source`
- [ ] Transformar `latitud`/`longitud` → `x`/`y`
- [ ] Guardar el mapeo de IDs y la semilla en un archivo **fuera del repo público**
