# HANDOFF — para la siguiente sesión

> Escrito el 2026-09-08 al cierre de la sesión de diseño, **antes** de revisar el material que
> acaba de entregar el compañero. Quien lo escribió no leyó ese material: lo inventarió pero no
> lo abrió, a propósito, para que la revisión la haga alguien con la cabeza fresca.

---

## 1. El encargo

Ha llegado el paquete completo del compañero: análisis, scripts de generación, CSVs listos y
textos para Kaggle. La siguiente sesión tiene que hacer tres cosas, en este orden:

1. **Analizar y verificar** todo lo que llegó, contra los criterios de aceptación de §5.
2. **Dar el visto bueno final al usuario** — un veredicto claro: lanzable / lanzable con
   arreglos / no lanzable, con la lista de arreglos si los hay.
3. **Dejar todo preparado** para configurar el wizard de Kaggle y lanzar.

**El usuario no es experto en ML.** Sabe las bases y maneja el lenguaje, nada más. Explícale el
peso de cada decisión y los trade-offs; no des por sentado nada que no esté en los docs.

⚠️ **La postura correcta es verificar, no confiar.** Los docs del repo ahora dicen "✅ resuelto"
en varias filas que en la sesión anterior estaban abiertas. Eso es una afirmación del
compañero, no un hecho verificado. Todo el valor de esta siguiente sesión está en comprobarlo
de verdad — sobre todo porque en este proyecto **ya se han caído cuatro resultados** que
parecían sólidos (§6).

---

## 2. Qué hay que leer y en qué orden

```
1. goal.md                 documento maestro: el reto, la evidencia, las decisiones
2. docs/README.md          índice + tabla de estado por área
3. docs/03-...             la evidencia y el registro de correcciones  ← el más importante
4. docs/04-...             especificación de anonimización + checklist §6
5. docs/06-publicacion.md  NUEVO (del compañero): la guía de lanzamiento paso a paso
6. kaggle/texto-kaggle.md  NUEVO: los textos para el wizard
```

Los docs 01, 02 y 05 son de consulta puntual: auditoría de la base, diccionario de datos y
restricciones de la plataforma.

---

## 3. Qué llegó (inventariado, no leído)

Commit `3c5b64b` "data pa publicar", +942,731 líneas.

### Entregables para publicar — `kaggle/datos-publicos/`

| Archivo | Filas | Tamaño | Esperado según diseño |
|---|---|---|---|
| `train.csv` | 41,569 | 2.3 MB | ~48,000 → **ver nota** |
| `test.csv` | 2,715 | 72 KB | 2,715 ✅ |
| `sample_submission.csv` | 2,715 | 28 KB | 2,715 ✅ |
| `substations.csv` | 135,154 | 5.4 MB | 135,154 ✅ |
| `consumption.csv` | 755,460 | 19 MB | ~755,000 ✅ |

**Nota sobre `train.csv`:** 41,569 filas contra las ~48,000 estimadas. La diferencia (~6,400)
es consistente con haber borrado la historia de ~34 sistemas para el cold-start
(34 × ~190 meses ≈ 6,460). **Encaja, pero hay que confirmarlo**, no darlo por bueno.

### Privado — `kaggle/privado/`

- `solution.csv` (2,715 filas) — las respuestas + la columna `Usage`
- `mapping_key.json` — la llave que revierte la anonimización

### Nuevos scripts — `experiments/`

- `04_cold_start_estratificado.py` — resuelve el pendiente bloqueante de la sesión anterior
- `05_generar_csvs.py` — genera los entregables
- `06_validar_entregables.py` — validaciones propias del compañero
- `cold_start_seleccion.json` — la selección congelada de sistemas ocultos

### Textos

- `kaggle/texto-kaggle.md` — textos para el wizard
- `kaggle/Guia_del_Participante.docx` — guía para los estudiantes

---

## 4. ⚠️ Seguridad del repositorio — verificado, y con una consecuencia permanente

Este repo contiene **las respuestas del reto** y **la llave de la anonimización**, y ambas
están **commiteadas en el historial de git**:

```
experiments/csv/interruptions.csv   COMMITEADO  ← panel sin anonimizar, incluye 2024
kaggle/privado/solution.csv         COMMITEADO  ← las respuestas
kaggle/privado/mapping_key.json     COMMITEADO  ← revierte la anonimización
```

Estado actual verificado: **`github.com/giano-montano/reto-kaggle-hackathon-cyborg` es
PRIVADO.** ✅ Ahora mismo está contenido.

Las consecuencias que la siguiente sesión debe dejarle claras al usuario:

1. **El repo no puede volverse público nunca**, ni siquiera después del hackathon si se quiere
   reutilizar el reto el próximo año.
2. **No se puede invitar como colaborador a nadie que vaya a competir**, ni a un profesor que
   luego comparta el enlace.
3. **Borrar los archivos después no sirve**: quedan en el historial de git. Sacarlos exigiría
   reescribir el historial (`git filter-repo`) y forzar el push.

No es un error — está documentado como decisión consciente en `docs/README.md`. Pero es una
restricción operativa permanente y conviene que el usuario la tenga presente antes de compartir
el repo con alguien para "que le ayude".

---

## 5. Agenda de verificación

Esto es el núcleo del encargo. Cada bloque trae su criterio de aceptación.

### A. Integridad estructural

- [ ] `test.csv`, `sample_submission.csv` y `solution.csv` tienen **los mismos `id`**, mismo
      conteo y sin duplicados
- [ ] `solution.csv` tiene columna `Usage` con valores solo en {`Public`, `Private`} y una
      proporción ≈ 30/70
- [ ] `test.csv` **NO** contiene `target`, `target_a/b/c` ni `freq`
- [ ] `train.csv` **NO** contiene filas del periodo de test (2024) ni de la reserva (2025)
- [ ] `consumption.csv` está cortado en 2023 (no debe tener el periodo de test)

### B. Anonimización — checklist del [doc 04 §6](docs/04-fuga-y-anonimizacion.md)

- [ ] `grep -i` sobre **los 5 CSVs públicos** buscando: `SE0`, `osinerg`, `minem`, `peru`,
      `lima`, `saidi`, `saifi`, y los códigos de empresa reales (`HID`, `LDS`, `ELC`, `EOR`,
      `ESE`, `ENO`, `EDN`…). **Cero coincidencias.**
- [ ] Ninguna columna `coord_x` / `coord_y`
- [ ] Ninguna fecha absoluta: sin `fecha_corte`, `fecha_emision`, ni años `20xx` en columna alguna
- [ ] Existe `t` (índice temporal) y `month` ∈ [1,12]
- [ ] **Las coordenadas transformadas NO caen en Perú.** Comprobar que el rango de `x`/`y` no
      se solapa con lat ∈ [-18.35, -2.44], lon ∈ [-81.31, -68.83]. Este es el punto más fácil
      de que se haya escapado
- [ ] El mapeo de IDs no es alfabético ni preserva el orden de los códigos originales

### C. El termómetro — reproducir la escalera sobre los CSVs publicados

**Esta es la verificación que más vale.** Si los tres números salen, la generación está bien;
si no, algo se rompió en el camino. Se corre contra `kaggle/privado/solution.csv`:

| Enfoque | RMSLE esperado | Si sale muy distinto |
|---|---|---|
| `exp(media de log)` 3 años (baseline fuerte) | **0.83 – 0.86** | la generación alteró la distribución |
| GBM sobre `log1p` + auxiliares (modelo bueno) | **0.82 – 0.84** | idem |
| GBM sobre target crudo (la trampa) | **0.91 – 0.92** | la trampa pedagógica se perdió |

- [ ] Los tres caen en rango
- [ ] La **ventaja** (baseline − modelo bueno) cae en **+0.018 .. +0.025**. Si sale por debajo
      de +0.012, la selección de cold-start hay que rehacerla ([doc 03 §5](docs/03-experimentos-y-resultados.md))

### D. Cold-start

- [ ] Los sistemas listados en `experiments/cold_start_seleccion.json` **no tienen ni una fila**
      en `train.csv` y **sí** aparecen en `test.csv`
- [ ] Son ~34 sistemas / ~400 filas de test (15%)
- [ ] La selección es estratificada de verdad (por nivel de SAIDI y tamaño), no un sorteo
      simple disfrazado
- [ ] Ningún sistema oculto quedó también fuera de `substations.csv` / `consumption.csv` — si
      un sistema no tiene historia **ni** datos auxiliares, es impredecible y solo añade ruido

### E. Textos y reglas

- [ ] Las reglas incluyen: prohibido usar datos externos · máx. 5 submissions/día · notebook
      reproducible como requisito para cobrar el premio
- [ ] Los textos **no revelan la fuente** (nada de OSINERGMIN, MINEM, Perú, SAIDI)
- [ ] Los textos **no regalan la solución del log-transform** — es la lección central del reto
- [ ] La guía del participante explica el esquema de las 3 tablas y cómo se unen

### F. Pendiente conocido

`docs/README.md` marca que **falta el notebook de arranque (`.ipynb`)**; el `.docx` trae el
código de carga pero no el notebook. Hay que producirlo: carga de datos + baseline de la
mediana, **sin** el log-transform.

### G. En el wizard de Kaggle (requiere al usuario)

- [ ] **RMSLE está en la lista de métricas precargadas.** Si no estuviera, el plan B está en el
      [doc 05 §2](docs/05-kaggle-plataforma.md) — pero degrada el reto, así que hay que saberlo antes
- [ ] El dataset entra en el límite de tamaño (total ≈ 27 MB sin comprimir; `consumption.csv`
      solo ya son 19 MB)
- [ ] Se puede dejar la competencia en borrador y publicarla el día del hackathon

---

## 6. Por qué desconfiar: cuatro resultados que ya se cayeron

Está en [`docs/03 §7`](docs/03-experimentos-y-resultados.md), pero es tan relevante para esta
revisión que se repite aquí:

| # | Qué pasó | Cómo se detectó |
|---|---|---|
| 1 | **Fuga por lags.** `groupby().shift()` sobre el panel completo metía valores de 2024 dentro de 2024. Daba RMSLE 0.799, "excelente" | Preguntándose qué información tendría *realmente* un participante |
| 2 | **Features 100% nulas.** `max_demanda_total` y `factor_carga` son NULL en las 135,154 filas. El modelo entrenaba con NaN, y eso hizo concluir —falsamente— que "al 30% de cold-start el reto se rompe" | Contando nulos por columna al escribir el diccionario |
| 3 | **La trampa del log era menos dramática.** Con features reducidas el GBM crudo daba 1.03 ("peor que no hacer nada"); con el set completo da 0.9159 ("empata con no hacer nada") | Al reproducir con el pipeline definitivo |
| 4 | **Una semilla no es evidencia.** La calibración del cold-start con una sola semilla mostraba un óptimo en 15%. Con tres semillas, la dispersión resultó mayor que las diferencias entre niveles: el óptimo era ruido | Corriendo 3 semillas por nivel |

**Las dos reglas que salen de ahí:**
- Imprime la nulidad de tus features antes de confiar en cualquier resultado.
- Si un resultado depende de una elección arbitraria (semilla, umbral), corre varias y reporta
  la dispersión.

---

## 7. Decisiones cerradas — no reabrir sin motivo nuevo

Ya se discutieron con el usuario y están cerradas. Reabrirlas gasta su tiempo:

| Decisión | Valor | Dónde está la justificación |
|---|---|---|
| Target | SAIDI mensual por sistema | goal.md §2 |
| Métrica | RMSLE (no RMSE, no AUC) | goal.md §2, §4 |
| Split | train ≤2023, test = 2024 completo | goal.md §5.2 |
| Leaderboard | 30% público / 70% privado | goal.md §5.2 |
| Tablas | interrupciones + subestaciones + consumo | goal.md §5.4 |
| Cold-start | 15%, selección estratificada | doc 03 §5 |
| Anti-fuga | anonimizar + regla escrita + notebook | doc 04 §3 |
| Reserva | ene–feb 2025 no se publica | goal.md §5.2 |

---

## 8. Riesgos aceptados conscientemente

No son problemas a resolver; son decisiones tomadas con los ojos abiertos. **No los replantees
como si fueran hallazgos nuevos.**

1. **El target viene de data pública** (`datosabiertos.gob.pe`). No hay defensa técnica
   perfecta. El notebook obligatorio filtra al que copia y pega, **no** al competente — quien
   tenga las respuestas dispone de un set de validación perfecto y puede escribir un notebook
   legítimo. Se mitiga con anonimización (~10–20% de que alguien complete la cadena), regla
   escrita y un premio lo bastante simbólico. Análisis completo en el doc 04 §2.

2. **Kaggle Community Competitions solo acepta CSV** (confirmado por el usuario en el wizard).
   No existe modo "Code Competition", así que el notebook se pide fuera de Kaggle y se revisa a
   mano solo para el top 3.

3. **Equipos separados por menos de ~0.003 RMSLE están dentro del ruido** (σ ≈ 0.003). El top 3
   es significativo; el orden exacto *dentro* del top 3 puede no serlo. Tenerlo en cuenta al
   premiar.

---

## 9. Qué entregar al final de la siguiente sesión

1. **Un veredicto explícito**: lanzable / lanzable con arreglos / no lanzable — con la lista
   concreta de arreglos y su prioridad.
2. **El resultado de la agenda §5**, diciendo qué se verificó de verdad y qué no se pudo.
3. **El notebook de arranque** (`.ipynb`) si sigue faltando.
4. **Los arreglos aplicados**, si los hubo.
5. **Una guía de lanzamiento accionable** para el usuario: qué pega en cada campo del wizard,
   en qué orden, y qué comprueba después de crear la competencia (subir
   `sample_submission.csv` y verificar que puntúa; subir el baseline y verificar que da
   ≈0.83–0.86 — si el leaderboard no coincide con lo medido offline, el `solution.csv` está mal).

---

## 10. Contexto del proyecto que no está en los archivos

- **Audiencia:** estudiantes de Informática de la PUCP, principiante–intermedio en ML.
- **Formato:** hackathon de ~4 días, premio S/ 50–100 (simbólico).
- **El objetivo real es pedagógico**, no competitivo: que se lleven la lección de que la
  pérdida que optimizas debe coincidir con la métrica que te evalúa. Si algún arreglo pone en
  riesgo esa lección, no es un buen arreglo.
- **De los 756 MB de `horalux.db`, solo ~5 MB sirven.** Las tablas de COES (942,564 filas, el
  82% del archivo) son escombros de un parseo fallido: campos cruzados, sin cabeceras
  recuperadas, sin fechas. El reto no usa ni una fila de ahí. Si el material nuevo del
  compañero propone incorporarlas, contrastar primero con el [doc 01](docs/01-auditoria-datos.md).
- **El valor del proyecto no es la data —es el reto.** Los CSVs originales llevan años en el
  portal del Estado; lo que no existía es el target definido, el split honesto, la señal
  verificada y el techo medido. Eso es reutilizable el próximo año cambiando el año de corte.
