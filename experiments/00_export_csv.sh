#!/usr/bin/env bash
# Extrae de horalux.db los CSV que consumen los experimentos.
#
#   bash experiments/00_export_csv.sh
#
# Produce experiments/csv/{interruptions,substations_agg,consumption_agg}.csv (~3 MB en total).
# Estos CSV NO son los que se publican en Kaggle: no estan anonimizados. Ver docs/04.
set -euo pipefail

SQLITE="${SQLITE:-/c/Program Files/sqlite-tools-win-x64-3530400/sqlite3}"
DB="${DB:-data/horalux.db}"
OUT="$(dirname "$0")/csv"

[ -f "$DB" ] || { echo "No encuentro $DB. Pasa DB=<ruta>." >&2; exit 1; }
mkdir -p "$OUT"

# 1) Panel de interrupciones: el target y su historia.
#    Se exporta completo (incluye 2025); los scripts filtran lo que necesitan.
"$SQLITE" -header -csv "$DB" "
SELECT año, mes, codigo_empresa, cod_sist_elec,
       saidi, saifi, saidi_gen, saidi_tra, saidi_dis
FROM interruption_records;" > "$OUT/interruptions.csv"

# 2) Subestaciones agregadas por sistema.
#    OJO: max_demanda_total y factor_carga son 100% NULL -> se usa sp+ap. Ver docs/01.
"$SQLITE" -header -csv "$DB" "
SELECT cod_sistema                                  AS sis,
       COUNT(*)                                     AS n_sub,
       SUM(potencia_instalada)                      AS pot_inst,
       AVG(potencia_instalada)                      AS pot_avg,
       MAX(potencia_instalada)                      AS pot_max,
       SUM(max_demanda_sp + max_demanda_ap)         AS md_tot,
       AVG(max_demanda_sp + max_demanda_ap)         AS md_avg,
       SUM(max_demanda_ap)
         / (SUM(max_demanda_sp) + SUM(max_demanda_ap) + 0.01) AS ap_share,
       AVG(latitud)                                 AS lat,
       AVG(longitud)                                AS lon,
       MAX(latitud)  - MIN(latitud)                 AS lat_spread,
       MAX(longitud) - MIN(longitud)                AS lon_spread,
       COUNT(DISTINCT tension_primaria)             AS n_tens,
       SUM(propiedad = 'Tercero') * 1.0 / COUNT(*)  AS tercero_share
FROM substation_records GROUP BY 1;" > "$OUT/substations_agg.csv"

# 3) Consumo agregado por sistema y anio.
#    OJO: kwh_consumed es 100% NULL -> se reconstruye multiplicando. Ver docs/01.
"$SQLITE" -header -csv "$DB" "
SELECT electrical_system_code                        AS sis,
       year,
       SUM(customer_count)                           AS clientes,
       SUM(customer_count * average_kwh_per_customer) AS kwh,
       SUM(CASE WHEN consumption_type = 'Residencial' THEN customer_count END) AS res,
       SUM(CASE WHEN consumption_type = 'Industrial'  THEN customer_count END) AS ind
FROM consumption_records
WHERE electrical_system_code IS NOT NULL
GROUP BY 1, 2;" > "$OUT/consumption_agg.csv"

wc -l "$OUT"/*.csv
