# goal.md — Reto Kaggle: predicción de calidad de suministro eléctrico

> Documento maestro. Define **qué** queremos construir con esta data, **por qué** este reto y
> no otro, y **con qué evidencia** se tomó cada decisión.
>
> Estado: diseño cerrado, construcción no iniciada · Actualizado 2026-09-04

**Documentación de apoyo** — empieza por [`docs/README.md`](docs/README.md) si te sumas al proyecto:

| Doc | Contenido |
|---|---|
| [01 — Auditoría de datos](docs/01-auditoria-datos.md) | Qué hay realmente en `horalux.db`. **Léelo antes de tocar cualquier tabla** |
| [02 — Diccionario de datos](docs/02-diccionario-datos.md) | Esquema origen y esquema destino, columna por columna |
| [03 — Experimentos y resultados](docs/03-experimentos-y-resultados.md) | La evidencia detrás de cada decisión, y el registro de correcciones |
| [04 — Fuga y anonimización](docs/04-fuga-y-anonimizacion.md) | El riesgo principal del reto y cómo lo mitigamos |
| [05 — Kaggle plataforma](docs/05-kaggle-plataforma.md) | Qué permite y qué no Community Competitions |
| [06 — Publicación](docs/06-publicacion.md) | Cómo abrir la competencia, paso a paso |
| [`kaggle/`](kaggle/) | **El entregable**: CSVs listos, textos para el wizard y guía del participante |
| [`experiments/`](experiments/) | Scripts reproducibles que producen todos los números |

---

## 1. Objetivo

Convertir `data/horalux.db` en un **reto de Kaggle Community Competition** para el hackathon
de estudiantes de Informática de la PUCP.

| Parámetro | Valor |
|---|---|
| Audiencia | Estudiantes PUCP, nivel principiante–intermedio en ML |
| Duración | ~4 días |
| Premio | S/ 50–100 (simbólico) |
| Plataforma | Kaggle Community Competitions (gratis, self-service) |
| Escala | Reto acotado: una sola métrica a optimizar |

El objetivo **no** es un reto masivo ni un proyecto de investigación. Es un reto acotado, justo
y con una lección clara, resoluble de verdad en 4 días.

---

## 2. El reto

**Predecir el SAIDI mensual de cada sistema eléctrico del Perú durante 2024, entrenando
únicamente con datos hasta 2023.**

El **SAIDI** (*System Average Interruption Duration Index*) mide las horas promedio sin
electricidad que sufre un usuario en un mes. Es el indicador oficial con el que el regulador
mide la calidad del servicio. Predecirlo es, literalmente, **predecir apagones** — que era la
intención original del reto — en la forma que sí es modelable con la data disponible.

- **Unidad de predicción:** un par (sistema eléctrico, mes de 2024)
- **Métrica:** RMSLE
- **Filas de test:** 2,715
- **Tipo:** regresión tabular con estructura temporal

### Por qué RMSLE y no RMSE

El SAIDI tiene cola pesadísima: media 5.4 horas, máximo 686, y el 11% de los meses son
exactamente 0. Con RMSE, el leaderboard lo decidirían un puñado de outliers catastróficos y el
reto sería una lotería. RMSLE mide **error relativo**: equivocarse por 2 horas en un sistema
que sufre 3 pesa lo mismo que equivocarse por 60 en uno que sufre 90. Es la métrica correcta
para el fenómeno, y habilita la lección central (§4).

---

## 3. Por qué este reto es bueno (evidencia medida)

No se eligió por intuición. Se simuló la competencia completa
([`experiments/01_baselines.py`](experiments/01_baselines.py)):

| Enfoque | RMSLE | RMSE |
|---|---|---|
| Predecir la mediana global | 0.9192 | 11.47 |
| **GBM por defecto sobre SAIDI crudo** | **0.9159** | **10.72** |
| Mediana del sistema (3 años) | 0.8634 | 11.11 |
| `exp(media de log)` de 3 años | 0.8294 | 11.03 |
| **GBM sobre `log1p(SAIDI)` + features + auxiliares** | **0.8163** | 11.03 |

*(Escalera medida sin cold-start artificial. Con el 15% de §5.3, toda la escalera sube ~0.02
pero conserva la misma forma — ver [doc 03 §5](docs/03-experimentos-y-resultados.md).)*

Tres propiedades verificadas:

**a) Hay una escalera real y poblada.** Del "no hacer nada" al modelo bien hecho hay mucho
espacio, y en el medio existe un baseline fuerte (0.829) que un equipo despierto encuentra en
una tarde. Eso es lo que se quiere en 4 días.

**b) El leaderboard discrimina.** Bootstrap del 70% privado, 200 repeticiones × 13
configuraciones: el modelo bien hecho le gana al baseline fuerte en el **100%** de los splits
simulados. El podio no lo decide el azar.

**c) Hay una trampa pedagógica genuina** (§4).

---

## 4. La lección central: la trampa del log

Mira las dos filas en negrita de la tabla anterior. Mismo algoritmo, mismas 59 features, mismo
cómputo. Lo único que cambia es entrenar sobre el target crudo o sobre `log1p` del target.

**Sobre el crudo, el GBM empata con predecir una constante** (0.9159 vs 0.9192), pese a todo su
aparato. Sobre `log1p`, saca 0.8163.

Y hay un segundo filo que lo hace aún mejor como lección:

> **El GBM crudo es el mejor de todos en RMSE (10.72) y de los peores en RMSLE.**
> Las dos métricas ordenan al revés.

Un equipo que valide con RMSE porque "es la métrica de regresión de siempre" elegirá
exactamente el peor modelo para el leaderboard, convencido de que está mejorando.

> **La pérdida que optimizas y la métrica con la que validas deben coincidir con la métrica
> que te evalúa.**

Es la lección más transferible del ML aplicado, y aquí no se aprende en una diapositiva: se
aprende viendo tu nombre debajo del baseline. Es la razón principal por la que se descartó el
framing de clasificación — al binarizar el target, la cola pesada desaparece y la trampa deja
de existir.

---

## 5. Diseño técnico

### 5.1 Datos entregados

| Archivo | Contenido | Filas aprox. |
|---|---|---|
| `train.csv` | Panel histórico de interrupciones hasta 2023 | ~48,000 |
| `substations.csv` | Subestaciones: capacidad, tensiones, ubicación relativa | ~135,000 |
| `consumption.csv` | Consumo por sistema/periodo/tarifa/segmento, hasta 2023 | 125,994 |
| `test.csv` | Pares (sistema, mes) de 2024 a predecir | 2,715 |
| `sample_submission.csv` | Formato de entrega | 2,715 |

Esquema completo en el [doc 02](docs/02-diccionario-datos.md). Se unen por código de sistema;
cobertura verificada: **98.4%** con subestaciones, **97.8%** con consumo.

El train incluye la **descomposición por causa** del SAIDI (generación / transmisión /
distribución) — dice si un sistema falla por su propia red o aguas arriba. **No se entrega para
el test**: la identidad `saidi = gen + tra + dis` se cumple en el 100% de las filas, así que
sería fuga directa del target.

### 5.2 Split temporal

- **Train:** hasta diciembre 2023
- **Test:** los 12 meses de 2024 (2,715 filas)
- **Leaderboard:** 30% público / 70% privado
- **Reserva:** enero–febrero 2025 existe en la base pero **no se publica**

Es un forecast honesto a 12 meses: para predecir diciembre de 2024, el dato más fresco tiene 12
meses de antigüedad. No hay atajo de "copiar el mes anterior".

### 5.3 Cold-start deliberado: 15% de sistemas sin historia

Se oculta el histórico completo de ~34 sistemas (≈400 de las 2,715 filas de test). Aparecen en
test pero no en train: no hay pasado que mirar, y la única forma de predecirlos es razonar por
analogía desde las tablas auxiliares.

Calibración con 3 semillas por nivel
([`experiments/03_cold_start.py`](experiments/03_cold_start.py)):

| % oculto | baseline | GBM | ventaja | rango entre semillas | señal/ruido |
|---|---|---|---|---|---|
| 0% (natural) | 0.8294 | 0.8163 | +0.0134 | — | 4.8 |
| 10% | 0.8404 | 0.8220 | +0.0186 | +0.0163 .. +0.0221 | 5.8 |
| **15%** | 0.8532 | 0.8337 | +0.0195 | **+0.0108 .. +0.0251** | **6.1** |
| 20% | 0.8454 | 0.8289 | +0.0167 | +0.0090 .. +0.0228 | 5.1 |
| 30% | 0.8764 | 0.8543 | +0.0223 | +0.0201 .. +0.0239 | 5.7 |

**Lo robusto:** esconder historia mejora la discriminación. Con 0%, señal/ruido = 4.8; con
cualquier nivel entre 10% y 30%, sube a 5.1–6.1.

**Lo que no se puede afirmar:** que 15% sea el óptimo. La dispersión entre semillas a un mismo
nivel (+0.0108 a +0.0251) es **mayor** que las diferencias entre niveles. La conclusión útil es
otra:

> **Importa más *cuáles* sistemas se esconden que *cuántos*.**

⚠️ Por eso los sistemas ocultos **no deben sortearse al azar**: hay que elegirlos de forma
estratificada (por tamaño, empresa y nivel de SAIDI) y **verificar esa selección concreta**
antes de congelarla. Detalle y criterio de aceptación en el
[doc 03 §5](docs/03-experimentos-y-resultados.md#5--calibración-del-cold-start--la-decisión-más-delicada).
**Es el principal pendiente técnico.**

### 5.4 Por qué se entregan las tablas auxiliares

Su aporte es asimétrico ([`experiments/02_tablas_auxiliares.py`](experiments/02_tablas_auxiliares.py)):

| Tablas | Global | Con historia | Sin historia (n=84) |
|---|---|---|---|
| baseline sin modelo | 0.8294 | 0.8212 | 1.0564 |
| Solo interrupciones | 0.8186 | 0.8158 | 0.9032 |
| + subestaciones | 0.8170 | 0.8142 | 0.9010 |
| + consumo | 0.8189 | 0.8171 | 0.8730 |
| + ambas | 0.8163 | 0.8139 | 0.8860 |

En sistemas con 20 años de historia **no aportan casi nada** (0.8158 → 0.8139): el propio
pasado ya lo dice todo. En sistemas sin historia la brecha contra el baseline es enorme
(1.056 → ~0.87–0.90).

⚠️ La última columna se calcula sobre 84 filas y **no permite rankear las tablas entre sí** —
que "+ consumo" salga mejor que "+ ambas" es ruido, no causalidad.

Por eso van junto con §5.3: subir el cold-start es lo que convierte las auxiliares de
decorativas en necesarias. Y enseñan la mitad del oficio real de un data scientist —
joins y construcción de features desde tablas heterogéneas, no solo llamar `.fit()`.

### 5.5 Anonimización

Los datos son públicos (§7), así que la anonimización sube el costo de encontrarlos: IDs
opacos, índice temporal `t`, nombres de columna sin término delator y **coordenadas
transformadas**.

⚠️ Las lat/lon de `substation_records` son reales y caen exactamente en el rectángulo de Perú:
un solo par en Google Maps revienta todo. Especificación completa y checklist en el
[doc 04 §4](docs/04-fuga-y-anonimizacion.md).

---

## 6. Reglas y premiación

1. **Prohibido usar cualquier fuente de datos externa.** La regla se enuncia sin revelar cuál
   es la fuente original.
2. **Máximo 5 submissions por día** (~20 en total). Evita ganar por fuerza bruta contra el
   leaderboard público.
3. **El premio exige entregar un notebook reproducible.** Kaggle Community Competitions
   **solo acepta submissions por CSV** — confirmado en el wizard; el modo "Code Competition"
   no existe ahí. Así que el entregable se pide **fuera de Kaggle** y se revisa a mano solo
   para el top 3: 30–60 minutos, una vez. Ver [doc 05](docs/05-kaggle-plataforma.md).
4. **Termómetro:** un modelo humanamente bien hecho llega a **~0.82–0.85 RMSLE**. Un score
   sustancialmente mejor no es talento, es señal para mirar de cerca.

### Riesgo residual — dicho con honestidad

**No hay defensa técnica perfecta**, porque el target viene de data pública. El notebook filtra
al que copia y pega (score perfecto + cero código = confesión), pero **no** al competente: quien
tenga las respuestas dispone de un set de validación perfecto, puede elegir entre 50 variantes
conociendo el score privado de cada una, y luego escribir un notebook legítimo.

La mitigación combina costo y norma: anonimización que hace el hallazgo improbable (~10–20%
estimado), una regla escrita que convierte el atajo en infracción consciente y no en descuido
del organizador, y un premio lo bastante simbólico como para que el cálculo no cierre. Se asume
el riesgo residual conscientemente. Análisis completo en el
[doc 04](docs/04-fuga-y-anonimizacion.md).

---

## 7. Hallazgos sobre la data

Resumen; el detalle está en el [doc 01](docs/01-auditoria-datos.md).

**De 756 MB, lo aprovechable son ~5 MB en CSV.** Tres correcciones al `DATA_REALITY_CHECK.md`
original:

- **Tres tablas están vacías** (`grid_load_records`, `minem_statistics`, `dataset_metadata`):
  0 filas pese a estar documentadas.
- **`coes_data_records` (942,564 filas, el 82% de los registros) es inutilizable.** 98.9% sin
  título de tabla, 100% sin `row_data_json`, cero filas con fecha, y campos cruzados —
  `equipment_name` contiene floats, `value_1_name` dice `Unnamed: 0`. El parser leyó los 470
  Excel sin recuperar cabeceras. **No es data: son escombros de un parseo fallido**, y
  recuperarlos exige rehacer el parseo desde los Excel originales.
- **Columnas 100% nulas en tablas que sí sirven:** `kwh_consumed`, `department`, `province` y
  `district` en consumo; `max_demanda_total` y `factor_carga` en subestaciones. Todas
  reconstruibles o sustituibles, pero **hay que saberlo**: usarlas equivale a entrenar con
  columnas de NaN, y eso ya nos costó una conclusión de diseño equivocada
  ([doc 03 §7](docs/03-experimentos-y-resultados.md#7-registro-de-correcciones)).

### Qué significa esto para el "moat"

El activo diferencial que se buscaba proteger — los 470 Excel de COES integrados — **no existe
en estado utilizable**, y este reto **no usa una sola fila de COES**. No hay nada que proteger
ahí.

Pero eso no invalida el reto, porque **la exclusividad de la data nunca fue lo que lo hace
bueno**. Titanic es data pública. House Prices es data pública. Casi todo Kaggle lo es. Lo que
hace bueno a un reto es que la tarea sea limpia, el split honesto, el leaderboard
discriminativo y la lección memorable — y esas cuatro cosas están medidas (§3, §4).

**Lo verdaderamente inédito aquí es el reto, no la data.** Nadie ha convertido estos CSVs del
portal del Estado en una tarea de ML bien planteada: definir el target, armar el split temporal
honesto, verificar que existe señal, calibrar la dificultad al público y medir el techo
alcanzable. Ese es el aporte, y es reutilizable más allá de este hackathon — el mismo diseño
sirve el próximo año cambiando el año de corte.

---

## 8. Criterios de éxito

1. Al menos un equipo supera claramente el baseline fuerte (< 0.85 RMSLE).
2. Al menos un equipo cae en la trampa del log y la corrige durante los 4 días. La curva de
   aprendizaje visible en el leaderboard es el producto pedagógico real.
3. El top 3 privado no coincide exactamente con el público — señal de que el split discrimina
   y de que hubo sobreajuste castigado, sin ser lotería.
4. Los notebooks del top 3 son reproducibles y muestran razonamiento, no solo `.fit()`.

⚠️ Al premiar, recordar que **equipos separados por menos de ~0.003 están dentro del ruido**
(σ ≈ 0.003). El top 3 es significativo; el orden exacto dentro del top 3 puede no serlo.

---

## 9. Estado de construcción

**Bloqueante:** ✅ **resuelto** — ver [doc 03 §5](docs/03-experimentos-y-resultados.md)
- [x] Selección estratificada de los sistemas ocultos + verificación
      (`experiments/04_cold_start_estratificado.py`, semilla 11: **35 sistemas congelados**,
      ventaja **+0.019**, representativo en nivel, tamaño y empresa).
      ⚠️ El script **no reproduce esa lista en otro entorno**; la lista congelada es la fuente
      de verdad ([doc 03 §8, Corrección 7](docs/03-experimentos-y-resultados.md))

**Generación de datos:** ✅ **hecha y verificada de forma independiente**
- [x] Script `horalux.db` → 5 CSVs anonimizados (`experiments/05_generar_csvs.py`)
- [x] `solution.csv` con la columna `Usage` (822 Public / 1,893 Private)
- [x] Semilla, mapeo de IDs y lista de ocultos en `kaggle/privado/mapping_key.json`
- [x] **Verificación extremo a extremo desde los CSV publicados**
      ([doc 03 §7](docs/03-experimentos-y-resultados.md)): escalera 0.919 → 0.875 → 0.851 →
      0.832, trampa del log en 0.956, ventaja +0.019 con el modelo bueno ganando en el 100%
      de los remuestreos
- [x] Anonimización auditada: cero términos delatores en los 5 CSV, cero nulos, coordenadas no
      geolocalizables, mapeo de IDs sin correlación con el orden original
- [x] Cold-start verificado: 42 zonas / 500 filas (18.4%), todas con al menos una tabla auxiliar

**Textos y materiales:** ✅ **listos**
- [x] Textos del wizard (`kaggle/texto-kaggle.md`), guía del participante (`.docx`)
- [x] **Notebook de arranque** (`kaggle/notebook-de-arranque.ipynb`): carga, validación temporal
      honesta y baseline de la mediana. Ejecuta de principio a fin y da **0.8747**, sin revelar
      el log-transform

**Montaje en Kaggle:** ⬜ pendiente del organizador — [doc 06](docs/06-publicacion.md)
- [ ] Verificar que RMSLE está en las métricas precargadas del wizard
- [ ] Subir los 5 CSV + `solution.csv`, pegar los textos, configurar 5 envíos/día
- [ ] Validar contra el leaderboard real que el baseline fuerte da ≈0.845

## Anexo: inventario de `horalux.db`

| Tabla | Filas | Periodo | Uso en el reto |
|---|---|---|---|
| `interruption_records` | 51,006 | 2004 – 2025/02 | ⭐ target + train |
| `consumption_records` | 1,118,911 | 2022 – 2024 | auxiliar (4 columnas nulas) |
| `substation_records` | 135,154 | snapshot 2023 | auxiliar (2 columnas nulas) |
| `coes_data_records` | 942,564 | — | ❌ inutilizable |
| `coes_interruption_events` | 2,041 | 2014 – 2017 | ❌ muy chica, ventana desalineada |
| `grid_load_records` | 0 | — | ❌ vacía |
| `minem_statistics` | 0 | — | ❌ vacía |
| `dataset_metadata` | 0 | — | ❌ vacía |
