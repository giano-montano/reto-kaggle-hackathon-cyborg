# Experimentos

Los scripts que producen los números en los que se apoya el diseño del reto. La regla del
repo: **cualquier cifra citada en `docs/` sale de aquí y es reproducible.**

## Cómo correrlos

```bash
# 1) extraer los CSV desde la base (necesita data/horalux.db y sqlite3)
bash experiments/00_export_csv.sh

# 2) correr los experimentos (desde este directorio, por los imports)
cd experiments
python 01_baselines.py           # ~1 min
python 02_tablas_auxiliares.py   # ~2 min
python 03_cold_start.py          # ~8 min
```

Requisitos: `pandas`, `numpy`, `scikit-learn`. Nada más — a propósito, para que cualquiera
pueda reproducirlos sin instalar LightGBM ni XGBoost.

Si `sqlite3` está en otra ruta:
```bash
SQLITE=/ruta/a/sqlite3 bash experiments/00_export_csv.sh
```

## Qué hay aquí

| Archivo | Pregunta que responde |
|---|---|
| `common.py` | Utilidades compartidas: métricas, carga, construcción de features, baselines |
| `00_export_csv.sh` | Extrae los 3 CSV de trabajo desde `horalux.db` |
| `01_baselines.py` | ¿Cuánto espacio hay entre "no hacer nada" y "modelo bien hecho"? |
| `02_tablas_auxiliares.py` | ¿Aportan algo las subestaciones y el consumo? ¿Dónde? |
| `03_cold_start.py` | ¿Cuánta historia conviene esconder para que el reto discrimine mejor? |

Los resultados y su interpretación están en [`../docs/03-experimentos-y-resultados.md`](../docs/03-experimentos-y-resultados.md).

`csv/` se genera y **no se versiona**: contiene data sin anonimizar.

## Dos errores ya cometidos (no los repitas)

Están documentados en el docstring de `common.py`, pero conviene tenerlos a mano:

**1. Fuga por lags.** Construir `lag1`/`lag2`/`lag3` con `groupby().shift()` sobre el panel
completo mete valores de 2024 dentro de las filas de 2024. El primer resultado que obtuvimos
(RMSLE 0.799) era ese error. Por eso `build()` recibe un `cut` y solo mira historia anterior.

**2. Features 100% nulas.** `substation_records.max_demanda_total` y `.factor_carga` son NULL
en las 135,154 filas. La primera versión del experimento 2 las usaba, o sea entrenaba con dos
columnas de NaN — y eso hizo que concluyéramos, erróneamente, que esconder el 30% de los
sistemas rompía el reto. Al corregirlo, la conclusión cambió.

La moraleja para quien agregue un experimento: **imprime la nulidad de tus features antes de
confiar en el resultado.**

## Al agregar un experimento

1. Un script numerado, con docstring que empiece por la pregunta que responde.
2. Reutiliza `common.py` en vez de duplicar la construcción de features.
3. Si el resultado depende de una elección arbitraria (una semilla, un umbral), **corre varias
   y reporta la dispersión.** El experimento 3 existe en su forma actual precisamente porque
   una sola semilla nos llevó a una conclusión equivocada.
4. Resume el hallazgo en `docs/03`, diciendo si es robusto o preliminar.
