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

⚠️ **Este paso no está hecho.** Es el principal pendiente técnico antes de generar los CSVs.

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

## 7. Registro de correcciones

Tres veces un resultado resultó estar mal. Se documentan porque la lección es reutilizable.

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

## 8. Pendientes experimentales

- [ ] **Selección estratificada de los sistemas ocultos y verificación** (§5). Bloquea la
      generación de los CSVs
- [ ] Confirmar la escalera con el conjunto oculto definitivo, no con uno aleatorio
- [ ] Verificar que la transformación de coordenadas (doc 04) no degrada el aporte de las
      features geográficas
- [ ] Producir el CSV del baseline fuerte y el del modelo de referencia, para validarlos
      contra el leaderboard real una vez creada la competencia (doc 05 §6)
