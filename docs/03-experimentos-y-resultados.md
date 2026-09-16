# 03 — Experimentos y resultados

Cómo sabemos que el reto funciona. Todos los números salen de
[`../experiments/`](../experiments/) y son reproducibles.

**Antes de citar cualquier cifra de aquí, mira si está marcada como 🟢 robusta o 🟡
preliminar.** Los números de este proyecto se han movido tres veces al corregir errores
propios (§7), y conviene saber cuáles ya aguantaron una revisión.

---

## 1. Montaje experimental


Se simula la competencia completa:

- **Train:** panel de interrupciones hasta 2023
- **Test:** los 12 meses de 2024 → 2,715 filas
- **Métrica:** RMSLE
- **Modelo de referencia:** `HistGradientBoostingRegressor` de scikit-learn (300 iteraciones,
  lr 0.05), promediado sobre 3 semillas

### La restricción que hace honesto el experimento

Las features son **estadísticos de la historia anterior al corte**, nunca lags cortos. Es
deliberado: en el reto real, para predecir diciembre de 2024 el dato más fresco tiene 12 meses
de antigüedad. No existe el atajo de "copiar el mes anterior".

Esto no es un detalle: **la primera versión del experimento sí usaba lags cortos y daba
RMSLE 0.799**. Ese número era fuga, no habilidad (§7).

---

## 2. 🟢 La escalera de baselines


`experiments/01_baselines.py`. Sin cold-start artificial (solo el 3% natural del panel).

| Enfoque | RMSLE | RMSE |
|---|---|---|
| Mediana global (el "no hacer nada") | 0.9192 | 11.47 |
| **GBM sobre SAIDI crudo** | **0.9159** | **10.72** |
| Mediana del sistema (3 años) | 0.8634 | 11.11 |
| `exp(media de log)` 3 años | 0.8294 | 11.03 |
| **GBM sobre `log1p(SAIDI)`** | **0.8163** | 11.03 |

**Hay escalera.** Del "no hacer nada" (0.919) al modelo bien hecho (0.816) hay mucho espacio,
y está poblado: existe un baseline intermedio fuerte (0.829) que un equipo despierto encuentra
en una tarde. Eso es exactamente lo que se quiere en 4 días.

---

## 3. 🟢 La trampa del log


Mira las dos filas en negrita de la tabla anterior. Es el mismo algoritmo, las mismas 59
features, el mismo cómputo. Lo único que cambia es si se entrena sobre el target crudo o sobre
`log1p` del target.

**Sobre el target crudo, el GBM empata con predecir una constante** (0.9159 vs 0.9192), pese a
todo su aparato. Sobre `log1p`, saca 0.8163.

Y hay un segundo filo que lo hace aún mejor como lección:

> **El GBM crudo es el MEJOR de todos en RMSE (10.72) y de los peores en RMSLE.**
> Las dos métricas ordenan al revés.

Un equipo que valide con RMSE porque "es la métrica de regresión de siempre" va a elegir
exactamente el peor modelo para el leaderboard, y va a estar convencido de que mejora.

La lección: **la pérdida que optimizas y la métrica con la que validas deben coincidir con la
métrica que te evalúa.** Se aprende viendo tu nombre debajo del baseline, no en una
diapositiva.

### Por qué pasa

El SAIDI tiene cola pesadísima (media 5.4, máximo 686, 11% de ceros). Entrenar con pérdida L2
sobre el target crudo hace que el modelo dedique toda su capacidad a acertar los pocos casos
catastróficos, porque son los que más contribuyen al error. Pero RMSLE mide error *relativo*:
lo que importa es acertar el orden de magnitud en los miles de casos normales. Son objetivos
casi opuestos.

---

## 4. 🟡 Aporte de las tablas auxiliares


`experiments/02_tablas_auxiliares.py`.

| Configuración | Global | Sistemas con historia | Sistemas SIN historia (n=84) |
|---|---|---|---|
| baseline (sin modelo) | 0.8294 | 0.8212 | 1.0564 |
| Solo interrupciones | 0.8186 | 0.8158 | 0.9032 |
| + subestaciones | 0.8170 | 0.8142 | 0.9010 |
| + consumo | 0.8189 | 0.8171 | 0.8730 |
| + ambas | 0.8163 | 0.8139 | 0.8860 |

**Lo robusto:** en sistemas sin historia, tener tablas auxiliares es mucho mejor que no
tenerlas (baseline 1.056 → modelo con auxiliares ~0.87–0.90). En sistemas con historia, el
aporte es marginal (0.8158 → 0.8139): veinte años del propio pasado ya lo dicen todo.

**Lo que NO se puede afirmar:** cuál de las dos tablas aporta más. Fíjate en que "+ consumo"
(0.8730) sale mejor que "+ ambas" (0.8860) en la última columna, lo cual no tiene sentido
causal — agregar información no puede empeorar sistemáticamente. Es ruido: **esa columna se
calcula sobre 84 filas.**

Por eso existe el experimento 3: agranda ese subconjunto a propósito para poder medirlo.

**Implicación de diseño:** con solo el 3% natural de sistemas sin historia, las tablas
auxiliares casi no mueven el resultado global (0.8186 → 0.8163). Si queremos que valga la pena
entregarlas, hay que subir el peso de ese subconjunto.

---

## 5. 🟡 Calibración del cold-start — la decisión más delicada


`experiments/03_cold_start.py`. Se esconde la historia completa de un % de sistemas: aparecen
en test pero no en train. Tres semillas por nivel, porque *qué* sistemas se esconden importa.

Dos cifras:
- **ventaja** = RMSLE(baseline) − RMSLE(GBM). Cuánto separa el reto al que modela bien.
- **σ** = desviación de esa ventaja al re-muestrear el 70% privado (200 bootstraps). Es el
  ruido del leaderboard.

| % oculto | baseline | GBM | ventaja | rango entre semillas | σ | señal/ruido |
|---|---|---|---|---|---|---|
| 0% (natural) | 0.8294 | 0.8163 | +0.0134 | — | 0.0028 | 4.8 |
| 10% | 0.8404 | 0.8220 | +0.0186 | +0.0163 .. +0.0221 | 0.0032 | 5.8 |
| **15%** | 0.8532 | 0.8337 | +0.0195 | **+0.0108 .. +0.0251** | 0.0032 | **6.1** |
| 20% | 0.8454 | 0.8289 | +0.0167 | +0.0090 .. +0.0228 | 0.0033 | 5.1 |
| 30% | 0.8764 | 0.8543 | +0.0223 | +0.0201 .. +0.0239 | 0.0039 | 5.7 |

En las 13 corridas, **el GBM le gana al baseline en el 100% de los splits privados
simulados.** El podio no lo decide el azar en ninguna configuración.

### 🟢 Lo que sí se puede afirmar

**Esconder historia mejora la discriminación.** Con 0% la señal/ruido es 4.8; con cualquier
nivel entre 10% y 30%, sube a 5.1–6.1. Tiene sentido: obliga a razonar por analogía física
usando las tablas auxiliares en vez de copiar el promedio del sistema.

### 🟡 Lo que NO se puede afirmar

**Que 15% sea el óptimo.** Mira la columna del rango: a 15%, la ventaja va de +0.0108 a
+0.0251 según qué sistemas toque esconder. **Esa dispersión es mayor que las diferencias entre
niveles.** Con 3 semillas no se puede distinguir 10% de 15% de 30%.

La conclusión útil es otra y es más accionable:

> **Importa más *cuáles* sistemas se esconden que *cuántos*.**

Esconder 34 sistemas grandes y bien medidos no produce el mismo reto que esconder 34 sistemas
chicos y ruidosos.

### Recomendación operativa

1. Fijar el nivel en **15%** — está en el medio del rango que funciona y no hay evidencia para
   afinar más.
2. **No sortear los sistemas al azar.** Elegirlos de forma estratificada (por tamaño, por
   empresa, por nivel de SAIDI) para que el subconjunto oculto sea representativo y no una
   colección de casos raros.
3. **Verificar la selección concreta antes de congelarla**: correr el experimento con ese
   conjunto exacto y comprobar que la ventaja cae en +0.018 .. +0.025. Si sale por debajo de
   +0.012, rehacer la selección.
4. Guardar la semilla y la lista de sistemas ocultos junto al mapeo de anonimización.

### ✅ Resuelto — `experiments/04_cold_start_estratificado.py`

Se implementó la selección estratificada y se verificó. Estratos: tercil de nivel de SAIDI ×
tercil de tamaño (clientes), con tope de un tercio de los sistemas por empresa.

| Configuración | baseline | GBM | ventaja | señal/ruido |
|---|---|---|---|---|
| 0% (referencia) | 0.8294 | 0.8167 | +0.0129 | 4.8 |
| **estratificado, semilla 11** | **0.8513** | **0.8313** | **+0.0205** | **5.9** |
| estratificado, semilla 23 | 0.8575 | 0.8415 | +0.0160 | 4.8 |
| estratificado, semilla 20260906 | 0.8472 | 0.8340 | +0.0133 | 4.1 |
| aleatorio, semilla 7 | 0.8569 | 0.8377 | +0.0193 | 6.3 |
| aleatorio, semilla 13 | 0.8485 | 0.8398 | +0.0089 | 2.6 |
| aleatorio, semilla 29 | 0.8541 | 0.8296 | +0.0246 | 8.0 |

**Decisión:** semilla 11 — 35 sistemas, cumple el criterio (+0.0205 dentro de +0.018..+0.025),
representativo en los tres ejes (nivel 34/34/31%, tamaño 34/34/31%, 16 empresas distintas de 23,
máximo 6 sistemas de una misma). Lista congelada en `experiments/cold_start_seleccion.json`.

### ⚠️ Pero el criterio de aceptación tenía un defecto conceptual

Lo interesante está en la dispersión, no en la media:

- estratificado: +0.0133, +0.0160, +0.0205 → **rango 0.0072**
- aleatorio: +0.0089, +0.0193, +0.0246 → **rango 0.0157**

**La estratificación reduce la dispersión a la mitad con media equivalente** (+0.0166 vs
+0.0176). Eso es exactamente lo que debe hacer estratificar: bajar la varianza, no subir la media.

El problema es que el criterio +0.018..+0.025 se calibró sobre corridas **aleatorias**, y la
ventaja alta de esas corridas viene precisamente de haber escondido, por suerte, sistemas
difíciles donde el baseline se derrumba. Un conjunto oculto *representativo* no puede reproducir
ese resultado sin dejar de ser representativo. **Pedirle a la estratificación que caiga en la
cola afortunada del sorteo es contradictorio.**

Que la semilla 11 cumpla el criterio es conveniente, pero no debe leerse como validación del
criterio. El criterio defendible para el futuro es: **ventaja ≥ la referencia de 0% (+0.013) y
señal/ruido ≥ 4.5**, que las tres semillas estratificadas cumplen.

⚠️ Corolario para el doc 03 §5 original: la mejora de señal/ruido de 4.8 a 5.1–6.1 que se
atribuyó al cold-start **también estaba inflada por el sorteo**. Con selección estratificada la
señal/ruido queda en 4.1–5.9, es decir, alrededor de la referencia. **El cold-start no se
justifica por discriminación**, sino por §4: es lo único que vuelve necesarias a las tablas
auxiliares, y obliga a razonar por analogía en lugar de copiar el promedio del sistema. Esa
justificación sigue en pie y es suficiente.

---

## 6. 🟢 ¿El leaderboard discrimina?


La pregunta de fondo: con 2,715 filas de test y un 70% privado (~1,900 filas), ¿el ranking
final refleja calidad o azar?

Bootstrap: se re-muestrea 200 veces el 70% privado y se mide si el modelo bien hecho le gana
al baseline fuerte.

```
ventaja media  = +0.0134 a +0.0223 según configuración
sigma          = 0.0028 a 0.0044
gana en        = 100% de los splits, en las 13 corridas
```

**El tamaño del test es suficiente.** No hace falta ampliar la ventana temporal.

Matiz: esto mide baseline-vs-modelo-bueno, que es una brecha grande. **Equipos separados por
0.003 en el leaderboard están dentro del ruido** y su orden relativo es esencialmente azar.
Es normal en Kaggle, pero conviene tenerlo en cuenta al premiar: el top 3 es significativo,
el orden exacto dentro del top 3 puede no serlo.

---

## 7. 🟢 Verificación independiente sobre los CSV publicados


Reproducción de la escalera **solo desde `kaggle/datos-publicos/`**, puntuada contra
`kaggle/privado/solution.csv`, sin tocar `horalux.db` ni `experiments/csv/`. Es la
comprobación que más vale: mide el reto que van a recibir los participantes, no el que
describen los scripts.

| Enfoque | RMSLE | RMSE | Public | Private | solo zonas frías |
|---|---|---|---|---|---|
| Mediana global | 0.9193 | 11.42 | 0.9296 | 0.9148 | 0.8660 |
| Mediana por zona (3 años) — *el notebook de arranque* | 0.8747 | 11.15 | 0.8766 | 0.8839 | 0.9035 |
| **`exp(media de log)` 3 años — baseline fuerte** | **0.8513** | 11.08 | 0.8555 | 0.8495 | 0.9035 |
| **GBM sobre target crudo — la trampa** | **0.9563** | **10.80** | 0.9551 | 0.9568 | 1.0184 |
| **GBM sobre `log1p` + auxiliares — modelo bueno** | **0.8321** | 11.07 | 0.8365 | 0.8302 | 0.8477 |

**La escalera está poblada y en el orden correcto**: 0.919 → 0.875 → 0.851 → 0.832. Hay tres
peldaños entre "no hacer nada" y "bien hecho", y el notebook de arranque cae exactamente en el
segundo.

**La trampa del log es más fuerte de lo documentado.** Con el cold-start del 15% aplicado, el
GBM crudo da **0.9563**: no "empata con no hacer nada" (0.9193) como decía la Corrección 3,
sino que queda **0.037 por debajo de predecir una constante**. Entrenar sobre el target crudo
es literalmente peor que no modelar. El titular de la Corrección 3 valía para la escalera sin
cold-start; con cold-start la trampa vuelve a morder fuerte.

**Y el doble filo sigue intacto:** el GBM crudo es el **mejor de todos en RMSE (10.80)** y el
peor en RMSLE. Las dos métricas ordenan al revés, que es lo que hace la lección memorable.

**Ventaja y ruido** (bootstrap con reemplazo, 200 repeticiones sobre el 70% privado):

```
ventaja (baseline fuerte − modelo bueno) = +0.0193 en privado
sigma                                    =  0.0059
senal/ruido                              =  3.4
el modelo bueno gana en                  =  100% de los remuestreos
```

Para separar **dos equipos buenos entre sí** el ruido relevante es otro y es más chico, porque
sus predicciones están correlacionadas: la σ de la *diferencia* entre dos GBM bien hechos con
hiperparámetros distintos es **0.0015 – 0.0020**. Es decir, dos equipos separados por menos de
**~0.004** están dentro de dos sigmas. La guía de premiación de
[doc 06](06-publicacion.md) usa 0.003, que es del orden correcto.

### Cold-start, verificado

- 35 sistemas ocultos a propósito + 7 sin historia de forma natural = **42 sistemas, 500 filas
  de test (18.4%)**
- Ninguno de los 42 tiene fila alguna en `train.csv`, y los 42 aparecen en `test.csv`
- **Todos tienen al menos una tabla auxiliar**: ninguno quedó fuera de `substations.csv` *y* de
  `consumption.csv` a la vez, así que ninguno es impredecible por construcción
- Sobre las zonas frías, el modelo bueno (0.8477) le saca **0.056** al baseline (0.9035): ahí
  es donde las auxiliares dejan de ser decorativas, que era exactamente el objetivo de §5

Script: se reconstruyó desde cero para esta verificación; `06_validar_entregables.py` cubre
solo los baselines sin modelo.

---

## 8. Registro de correcciones

Siete veces un resultado resultó estar mal. Se documentan porque la lección es reutilizable
y porque explican por qué en este proyecto la postura es verificar, no confiar.

### ❌ Corrección 1 — fuga por lags (RMSLE 0.799 → no válido)

El primer experimento construía `lag1`, `lag2`, `lag3` con `groupby('sis').shift(k)` sobre el
panel completo. Para una fila de junio de 2024, `lag1` era **mayo de 2024** — un valor del
periodo de test. Daba 0.799, que parecía excelente.

**Cómo se detectó:** al preguntarse qué información tendría realmente disponible un
participante para predecir diciembre.

**Arreglo:** `build(df, cut, target_year)` solo usa filas con `anio <= cut`.

### ❌ Corrección 2 — features 100% nulas (invalidó una conclusión de diseño)

El experimento de tablas auxiliares usaba `AVG(max_demanda_total)` y `AVG(factor_carga)` de
`substation_records`. Ambas columnas son **NULL en las 135,154 filas**. El modelo entrenaba
con dos columnas de NaN.

**Consecuencia:** con las features empobrecidas, al 30% de cold-start el baseline y el modelo
empataban, y se concluyó que *"al 30% el reto se rompe"*. Con las features corregidas, al 30%
la ventaja es +0.0223, perfectamente sana. **La conclusión de diseño era falsa.**

**Cómo se detectó:** al contar nulos por columna para escribir el diccionario de datos.

**Lección:** imprime la nulidad de tus features antes de confiar en cualquier resultado.

### ❌ Corrección 3 — la trampa del log era menos dramática de lo dicho

Con un set de features reducido, el GBM crudo daba ~1.03, o sea **peor** que la mediana
global. Con el set completo (59 features, incluidas las auxiliares) da 0.9159: **empata** con
la mediana global.

La trampa sigue siendo real y sigue siendo la mejor lección del reto, pero el titular correcto
es *"tira todo tu esfuerzo a la basura"*, no *"te deja peor que no hacer nada"*.

**Lección:** un resultado que suena demasiado redondo merece una segunda corrida antes de
convertirse en argumento.

### ⚠️ Corrección 4 — una semilla no es evidencia

La primera calibración del cold-start corrió **una sola semilla por nivel** y produjo un perfil
con un máximo aparente en 15%. Al correr tres semillas, la dispersión resultó mayor que las
diferencias entre niveles: ese máximo era ruido.

**Lección:** si el resultado depende de una elección arbitraria, corre varias y reporta la
dispersión.

---

### ❌ Corrección 5 — la ganancia de discriminación del cold-start estaba inflada

El §5 original concluía que esconder historia sube la señal/ruido de 4.8 a 5.1–6.1. Ese rango
salía de **conjuntos ocultos sorteados al azar**, y la ventaja de un sorteo depende mucho de si
tocó esconder sistemas difíciles o fáciles.

Al medir con conjuntos **estratificados** (representativos por construcción), la señal/ruido
queda en 4.1–5.9: alrededor de la referencia sin cold-start, no por encima.

**Cómo se detectó:** al implementar la selección estratificada que pedía el propio §5, y
encontrar que no cumplía el criterio de aceptación que el propio §5 había fijado.

**Lección:** un criterio de aceptación calibrado sobre corridas aleatorias no es aplicable a una
selección deliberada. La aleatoriedad no solo añade ruido — al elegir el mejor sorteo se está
seleccionando el resultado, y eso sesga hacia arriba.

**Qué NO cambia:** el cold-start se mantiene, porque su justificación real es la del §4 (hacer
que las tablas auxiliares importen), no la discriminación.

---

---

### ❌ Corrección 6 — el bootstrap subestimaba el ruido en ~1.8x

`03_cold_start.py` y `04_cold_start_estratificado.py` estimaban σ **submuestreando el 70% de
las filas sin reemplazo**. Eso no es un bootstrap: mide la varianza de un subconjunto de una
población finita, que vale `s²/m · (1 − m/n)` en vez de `s²/m`. Con m/n = 0.70 el factor es
0.30, o sea **σ sale 1.8 veces más chico** del que corresponde.

**Consecuencia:** todas las cifras de señal/ruido publicadas antes están infladas por ese
factor. Las de §5 (4.8 → 5.1–6.1) y las de la tabla estratificada (4.1–5.9) hay que leerlas
divididas entre ~1.8.

**Los números correctos**, medidos con bootstrap con reemplazo sobre los CSV ya publicados:

| | ventaja | σ | señal/ruido | gana en |
|---|---|---|---|---|
| baseline fuerte vs GBM sobre log1p, 70% privado | **+0.019** | **0.006** | **3.4** | **100%** |

**Qué NO cambia:** la ventaja en sí (+0.019 a +0.021) siempre se midió bien, el modelo bueno
le gana al baseline en el 100% de los remuestreos, y la selección congelada sigue siendo
válida. Lo que cambia es cuánta confianza declarar: señal/ruido 3.4, no 5.9.

**Cómo se detectó:** al reproducir el termómetro desde cero contra `kaggle/datos-publicos/` y
obtener σ = 0.0059 donde el script reportaba 0.0035.

**Arreglo:** `replace=True` en el bootstrap de `04_cold_start_estratificado.py`.

**Lección:** submuestrear sin reemplazo se parece a un bootstrap y no lo es. Si tu σ sale
sospechosamente chico, revisa el remuestreo antes que el modelo.

---

### ❌ Corrección 7 — la selección estratificada no es reproducible entre entornos

`04_cold_start_estratificado.py` es determinista **dentro** de un entorno, pero no entre
entornos: `pd.qcut` y el orden de `groupby` cambian entre versiones de pandas, y el
`rng.permutation` que sigue recorre entonces otro orden.

Al re-ejecutarlo (pandas 2.3.1 / numpy 2.2.1) sale un conjunto de **36 sistemas de los que
solo 21 coinciden** con los 35 congelados que generaron los CSV publicados. Además el reparto
por celda usaba `.round()` independiente en cada una de las 9 celdas, así que la suma no era
`N_HIDE`: pidiendo 34 devolvía 36.

**Por qué importa:** `05_generar_csvs.py` lee esa lista. Si alguien re-corre `04` y luego `05`,
el `train.csv` deja de corresponder con el `solution.csv` que ya está subido a Kaggle — y no
falla nada, simplemente el reto queda roto en silencio.

**Arreglos aplicados:**
- El reparto por celda pasa a **mayor resto**, así la suma es exactamente `N_HIDE`.
- `04` **ya no pisa** `cold_start_seleccion.json`: si la corrida no coincide con la congelada,
  avisa y escribe en `cold_start_seleccion.NUEVA.json`.
- `05` verifica una **huella sha256** de la lista y aborta si no es la que generó los CSV.

**La selección congelada de 35 sistemas es la fuente de verdad**, no el script que la produjo.
Está verificada extremo a extremo sobre los CSV publicados (§7), que es lo que de verdad
importa.

**Lección:** "las semillas están fijas" no es lo mismo que "es reproducible". Si un artefacto
tiene que sobrevivir, congélalo y verifícalo con una huella; no confíes en poder regenerarlo.

---

## 9. Pendientes experimentales

Todos cerrados. Se dejan con su resultado porque el rastro importa.

- [x] **Selección estratificada de los sistemas ocultos y verificación** (§5) — hecha,
      congelada en `experiments/cold_start_seleccion.json` y verificada sobre los CSV
      publicados (§7). Ver también la Corrección 7: el script no la reproduce entre entornos,
      la lista congelada es la fuente de verdad
- [x] **Confirmar la escalera con el conjunto oculto definitivo** — §7: 0.919 → 0.875 → 0.851
      → 0.832, con la trampa en 0.956
- [x] **Verificar que la transformación de coordenadas no degrada las features geográficas** —
      es una semejanza (rotación + escala uniforme), así que las distancias relativas se
      conservan exactas salvo un factor global. Las features de vecindad valen lo mismo antes
      y después. El coste está en el doc 04 §5, no en el modelo
- [x] **Producir el CSV del baseline fuerte y del modelo de referencia** — el baseline fuerte
      está en [doc 06](06-publicacion.md); el notebook de arranque
      (`kaggle/notebook-de-arranque.ipynb`) produce el peldaño de la mediana por zona y da
      **0.8747**, que es el que verá el organizador al probar el leaderboard
