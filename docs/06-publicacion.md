# 06 — Publicación del reto

Todo lo necesario para abrir la competencia. **Este documento es para el organizador, no para
los participantes.**

El paquete completo está en [`../kaggle/`](../kaggle/):

```
kaggle/
├── texto-kaggle.md               <- copiar y pegar en cada campo del wizard
├── Guia_del_Participante.docx    <- opcional, para repartir en el hackathon
├── notebook-de-arranque.ipynb    <- se publica como notebook de la competencia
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

7. **Publicar el notebook de arranque.** `kaggle/notebook-de-arranque.ipynb` carga los cinco
   archivos, arma una validación temporal honesta, mide el baseline de la mediana por zona y
   escribe un `submission.csv` válido. Da **0.8747** en el leaderboard — el segundo peldaño de
   la escalera, deliberadamente por encima del baseline fuerte (0.845).
   Súbelo como notebook de la competencia (`Code` → `New Notebook`, adjuntar los datos de la
   competencia y pegar el contenido) o repártelo como archivo. **No revela el log-transform**:
   solo usa `np.log1p` dentro de la función de métrica oficial, que ya está publicada en la
   pestaña Evaluation.

---

## Antes de abrir al público

Tres submissions de prueba, en este orden. Los tres números están medidos offline contra el
`solution.csv` real, así que si el leaderboard no coincide, el problema está en lo que subiste.

- [ ] **`sample_submission.csv` tal cual.** Debe puntuar y dar un valor alto (predecir todo
      cero es lo peor posible). Confirma que el emparejamiento por `id` funciona.
- [ ] **El notebook de arranque** (`kaggle/notebook-de-arranque.ipynb`) → **≈ 0.8747**.
- [ ] **El baseline fuerte** (código abajo) → **≈ 0.8456**.

Si los dos últimos caen donde deben, el `solution.csv` está bien y el reto está calibrado.
Si dan cualquier otra cosa, **no abras la competencia**: revisa que subiste el `solution.csv`
de `kaggle/privado/` y no otro archivo.

- [ ] Confirmar en la pestaña Data que `test.csv` no muestra ninguna columna `target`.
- [ ] Confirmar que `train.csv`, `test.csv` y `solution.csv` que subiste salen de la **misma**
      generación (los tres van juntos; ver "Reproducir todo desde cero").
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
| **GBM entrenado sobre el target crudo** (la trampa) | **~0.956** |
| Mediana por zona — *lo que da el notebook de arranque* | ~0.875 |
| **Baseline fuerte** (media de log, 3 años) | **~0.847** |
| Modelo bien hecho | **~0.83** |

Fíjate en la segunda fila: un equipo que entrene un GBM sin pensar en la métrica va a quedar
**por debajo de predecir una constante**. Es la lección central del reto y se va a ver en el
leaderboard los primeros dos días. No la arregles: es el producto pedagógico.

**Un equipo humanamente bueno llega a 0.82–0.85.** Un score sustancialmente mejor que 0.80 no
es talento: es señal para mirar de cerca. Ese umbral es la razón principal por la que la regla
del notebook reproducible existe.

Equipos separados por menos de **~0.004** están dentro de dos sigmas del ruido del leaderboard:
la σ de la *diferencia* entre dos modelos buenos con hiperparámetros distintos, medida por
bootstrap sobre el 70% privado real, es **0.0015–0.0020**. El top 3 es significativo; el orden
exacto dentro del top 3 puede no serlo. Tenlo en cuenta al premiar.

*(Un σ ≈ 0.0035 aparecía en versiones anteriores de estos documentos. Salía de un remuestreo
sin reemplazo que subestimaba la varianza; ver [doc 03 §8, Corrección 6](03-experimentos-y-resultados.md).)*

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

⚠️ **`04_cold_start_estratificado.py` NO reproduce la selección congelada en otro entorno.**
`pd.qcut` y el orden de `groupby` cambian entre versiones de pandas, así que una corrida nueva
elige **otros** sistemas ocultos (en la última prueba: 36 sistemas, de los que solo 21 coinciden
con los 35 congelados). Detalle en [doc 03 §8, Corrección 7](03-experimentos-y-resultados.md).

**La fuente de verdad es `experiments/cold_start_seleccion.json`**, no el script. Está
verificada extremo a extremo sobre los CSV publicados. Hay dos protecciones puestas:

- `04` ya no pisa ese archivo: si su corrida no coincide, avisa y escribe en
  `cold_start_seleccion.NUEVA.json`.
- `05` comprueba una huella sha256 de la lista y **aborta** si no es la que generó los CSV.

Para regenerar los CSV publicados (idempotente, no hace falta correr `04`):

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe pandas numpy scikit-learn

cd experiments
../.venv/Scripts/python 05_generar_csvs.py               # regenera los CSV anonimizados
../.venv/Scripts/python 06_validar_entregables.py        # verifica que todo cuadra
```

`05` necesita `horalux.db`: la busca en `HORALUX_DB`, luego en `data/horalux.db`. La base pesa
756 MB y `data/` está en `.gitignore`, así que no viaja con el repo.

**Si de verdad quieres rehacer el reto desde cero** (por ejemplo, el año que viene con otro año
de corte): corre `04`, copia `cold_start_seleccion.NUEVA.json` sobre el congelado, actualiza
`HUELLA_CONGELADA` en `05` y vuelve a subir `train.csv`, `test.csv` y `solution.csv` a Kaggle.
Los tres van juntos: cambiar uno solo rompe el reto en silencio.
