# 06 — Publicación del reto

Todo lo necesario para abrir la competencia. **Este documento es para el organizador, no para
los participantes.**

El paquete completo está en [`../kaggle/`](../kaggle/):

```
kaggle/
├── texto-kaggle.md               <- copiar y pegar en cada campo del wizard
├── Guia_del_Participante.docx    <- opcional, para repartir en el hackathon
├── datos-publicos/               <- SE SUBE A KAGGLE (27 MB)
│   ├── train.csv
│   ├── test.csv
│   ├── substations.csv
│   ├── consumption.csv
│   └── sample_submission.csv
└── privado/                      <- NO se sube a Kaggle como dataset
    ├── solution.csv
    └── mapping_key.json
```

---

## ⚠️ Lo único que puede arruinar el reto

`kaggle/privado/` está versionado **porque este repositorio es privado**. Esa es toda la
protección que tiene.

- **Si el repo se hace público, el reto queda roto**: `solution.csv` son las respuestas y
  `mapping_key.json` revierte la anonimización entera. Antes de cambiar la visibilidad del
  repositorio o de invitar a alguien, sacar esa carpeta y limpiar el historial.
- `solution.csv` se sube **solo** al campo "solution file" del wizard, que Kaggle mantiene
  privado por diseño. Nunca como archivo de datos.
- `mapping_key.json` no se sube a Kaggle en ningún caso.

⚠️ Lo mismo aplica a [`../experiments/csv/`](../experiments/csv/), que contiene los CSV
**sin anonimizar** extraídos de la base: códigos de sistema reales, nombres de empresa y
fechas absolutas.

---

## Pasos para publicar

1. **Crear la competencia** en Kaggle → Community Competitions.

2. **Verificar que RMSLE esté en la lista de métricas precargadas.** Es el único punto que
   puede obligar a rehacer el diseño.
   Si no estuviera: el plan B es publicar el target ya transformado como `log1p(target)` y usar
   RMSE, que es matemáticamente equivalente — pero le quita la gracia al reto, porque regala
   parte de la solución. Antes de tomar ese camino, buscar bien: RMSLE es común en Kaggle.

3. **Subir los 5 archivos** de `datos-publicos/`.

4. **Subir `solution.csv`** en el campo de archivo de solución. Ya trae la columna `Usage`
   con el reparto 30/70 (822 Public / 1,893 Private).

5. **Pegar los textos** de [`../kaggle/texto-kaggle.md`](../kaggle/texto-kaggle.md).
   El editor de Kaggle organiza el Overview en secciones —*Description*, *Evaluation*,
   *Prizes*, *Citation*— y el archivo trae un bloque por cada una, más las descripciones
   por archivo para la pestaña **Data**. Completar lo que está `[entre corchetes]`.

6. **Configurar:** 5 envíos por día, equipos de hasta 3, acceso por enlace de invitación.

---

## Antes de abrir al público

- [ ] Subir `sample_submission.csv` tal cual como una submission y confirmar que puntúa.
      Debe dar un valor alto (predecir todo cero es la peor predicción posible).
- [ ] Subir el baseline fuerte y confirmar que da **≈ 0.845**. Si el leaderboard no cuadra con
      ese número, hay algo mal en el archivo de solución.
- [ ] Confirmar en la pestaña Data que `test.csv` no muestra ninguna columna `target`.
- [ ] Dejar la competencia en borrador hasta el día del hackathon.

El baseline de referencia, para generar ese CSV:

```python
import pandas as pd, numpy as np

train = pd.read_csv("train.csv")
test  = pd.read_csv("test.csv")

ult = train[train.t > train.t.max() - 36]
lm  = ult.groupby("system_id").target.apply(lambda x: np.log1p(x).mean())
glob = np.log1p(train.target).mean()

pred = np.expm1(test.system_id.map(lm).fillna(glob))
pd.DataFrame({"id": test.id, "target": pred}).to_csv("baseline.csv", index=False)
```

---

## Termómetro para detectar anomalías

Medido offline sobre el 70% privado real:

| Enfoque | RMSLE esperado |
|---|---|
| Predecir la mediana global | ~0.919 |
| Mediana por zona | ~0.875 |
| **Baseline fuerte** (media de log, 3 años) | **~0.847** |
| Modelo bien hecho | **~0.83** |

**Un equipo humanamente bueno llega a 0.82–0.85.** Un score sustancialmente mejor que 0.80 no
es talento: es señal para mirar de cerca. Ese umbral es la razón principal por la que la regla
del notebook reproducible existe.

Equipos separados por menos de **0.003** están dentro del ruido del leaderboard (σ ≈ 0.0035).
El top 3 es significativo; el orden exacto dentro del top 3 puede no serlo. Tenlo en cuenta al
premiar.

---

## Cómo auditar al top 3

Con `mapping_key.json` puedes revertir cualquier fila a su identidad original:

```python
import json, pandas as pd
k = json.load(open("mapping_key.json", encoding="utf-8"))
inv_sis = {v: a for a, v in k["map_sistema"].items()}
inv_t   = {str(v): a for a, v in k["map_t"].items()}

inv_sis["SYS_001"]   # -> código real de la zona
inv_t["114"]         # -> periodo real en formato AAAAMM
```

Además tienes una **reserva no publicada**: los periodos de enero y febrero de 2025 existen en
la fuente original pero no se entregaron ni se usaron para evaluar. Si un resultado resulta
sospechoso, puedes pedirle al equipo que prediga esos meses con su notebook y comparar. Nadie
puede tenerlos de antemano por la vía del leaderboard.

---

## Qué se enmascaró

| Original | Publicado |
|---|---|
| Códigos de zona y empresa | `SYS_###` / `EMP_##`, mapeo aleatorio |
| Nombres de zona y empresa | eliminados |
| Fechas `AAAAMM` | índice `t` relativo |
| Mes calendario | rotado 7 posiciones — `month=1` no es enero |
| Latitud / longitud | plano local rotado y escalado |
| Niveles de tensión | `VA`–`VF`, barajados |
| Segmentos y tarifas | `SA`–`SD`, `T01`–`T60`, barajados |
| Componentes por causa | `target_a/b/c`, orden barajado |
| Nombre del indicador | `target` |

**Los valores numéricos no se tocaron.** Es deliberado: se midió que cualquier ruido añadido lo
sufre igual el participante honesto y el que tuviera las respuestas, así que solo degradaría el
reto sin proteger nada. La anonimización sube el costo de *encontrar* la fuente; no es un muro.

---

## Reproducir todo desde cero

Los scripts están en [`../experiments/`](../experiments/):

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe pandas numpy scikit-learn

cd experiments
../.venv/Scripts/python 04_cold_start_estratificado.py   # elige las zonas ocultas (~5 min)
../.venv/Scripts/python 05_generar_csvs.py               # genera los CSV anonimizados
../.venv/Scripts/python 06_validar_entregables.py        # verifica que todo cuadra
```

Las semillas están fijas, así que la salida es idéntica en cada corrida. `05` necesita
`horalux.db`: la busca en `HORALUX_DB`, luego en `data/horalux.db`. La base pesa 756 MB y
`data/` está en `.gitignore`, así que no viaja con el repo.
