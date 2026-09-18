# Qué pegar en cada sección de Kaggle

Estructura del editor: **Overview** es la página, y dentro van *Description*, *Evaluation*,
*Prizes* y *Citation*. Los diccionarios de columnas van aparte, en la pestaña **Data**, al subir
cada archivo.

Copiar el contenido de cada bloque ``` tal cual. Completar lo que está `[entre corchetes]`.

> ⚠️ Ningún texto menciona el origen real de los datos, la palabra SAIDI, ni el truco del
> logaritmo. Si editas, mantén esas tres omisiones.

---

# 1 · Título y subtítulo

**Title**
```
Grid Reliability Challenge
```

**Subtitle**
```
¿Cuántas horas estará sin luz cada zona de la red el próximo año?
```

---

# 2 · DESCRIPTION

```markdown
## Predecir apagones antes de que ocurran

Cuando se corta la luz en un barrio, alguien tiene que responder por ello. Las empresas
distribuidoras reportan cada mes, zona por zona, cuánto tiempo estuvo sin suministro un cliente
promedio. Con ese número los reguladores miden la calidad del servicio, imponen multas y
deciden dónde invertir.

El problema es que ese número se conoce **después**. Cuando el reporte llega, el apagón ya
ocurrió: la multa ya se ganó y la inversión llegó tarde.

**Tu tarea es adelantarlo un año.**

Recibes **232 periodos mensuales** de historia —unos diecinueve años de operación— y predices
los **12 siguientes** para cada zona de la red. Un operador que sabe en diciembre qué zonas van
a sufrir puede reforzar la red antes de que falle, en vez de explicar después por qué falló.

---

## Por qué no es una regresión más

**El horizonte es largo y honesto.** Para predecir el último mes del test, tu dato más fresco
tiene doce meses de antigüedad. No existe el atajo de copiar el mes anterior — y si tu
validación local sí lo permite, te dará un número optimista que el leaderboard no confirmará.

**Hay zonas sin pasado.** 42 de las 230 zonas del test no aparecen en el histórico: 500 filas,
el 18% de lo que debes predecir. No hay historia que mirar; solo se pueden estimar por analogía
con zonas parecidas.

**La forma del target manda.** Antes de entrenar nada, grafica la distribución de
`train.target` y compara su media con su mediana. Lo que veas ahí debería cambiar tus
siguientes decisiones: qué modelo, qué función de pérdida y cómo validar. Es lo primero que
conviene hacer y probablemente lo más rentable.

---

## Los datos

| Archivo | Filas | Qué es |
|---|---|---|
| `train.csv` | 41,569 | Historial de interrupciones, con los valores reales |
| `test.csv` | 2,715 | Las filas a predecir |
| `substations.csv` | 135,154 | Inventario de subestaciones |
| `consumption.csv` | 125,994 | Consumo por zona, periodo, tarifa y segmento |
| `sample_submission.csv` | 2,715 | Formato de entrega |

### La jerarquía

Tres niveles. Conviene tenerlos claros porque los archivos están a niveles distintos:

```
empresa  (company_id)        23 distribuidoras
  └── ZONA  (zone_id)        230 zonas en el test — LA UNIDAD QUE SE PREDICE
        └── subestación      de 1 a ~12,000 por zona
```

Una **zona** es un área de servicio: la red de una ciudad, la red rural de un distrito. Una
fila de `train` o `test` es **una zona en un periodo**, nunca una subestación.

En `substations.csv` cada fila **es** una subestación, pero su única columna de identidad es
`zone_id`, que dice a qué zona pertenece. Las dos tablas auxiliares están **por debajo** del
nivel que predices: hay que subirlas antes de unirlas.

---

## Cómo empezar

**1. Mira el target.** Un histograma de `train.target`, su media y su mediana. Empieza por ahí.

**2. Entiende la llave.** Cada fila de `train` y `test` es una zona (`zone_id`) en un periodo
(`t`). Esa pareja identifica todo.

**3. Agrega las auxiliares antes de unirlas.**

- `substations.csv` → resumir a **una fila por `zone_id`** (cuántas subestaciones, capacidad
  total, centro geográfico…) y unir por `zone_id`.
- `consumption.csv` → resumir a `zone_id`, o a `zone_id` + `t` si quieres conservar el tiempo,
  y unir por esas mismas columnas.

Si las unes sin agregar primero, multiplicas las filas de tu panel. Una zona con 221
subestaciones y 122 periodos te deja 26,962 filas donde debía haber 122.

**4. Valida imitando el reto.** El train termina en `t = 232` y el test empieza en `t = 233`.
Reserva los últimos periodos del train, entrena con lo anterior y mídete ahí.

**5. Ataca aparte las zonas sin historia.** Son el 18% del test. Piensa qué las hace parecerse
a otras: el operador, el tamaño, la cercanía geográfica, el tipo de infraestructura.

---

## Antes de enviar

**Hay que predecir las 2,715 filas, sin excepciones.** No existe la opción de entregar solo las
zonas fáciles: una entrega incompleta se rechaza.

Y no todas las zonas traen el mismo apoyo. Hay **42 zonas que no aparecen en `train.csv`** —no
tienen ni un mes de historia—, **5 que faltan en `substations.csv`** y **otras 5, distintas, que
faltan en `consumption.csv`**. Ninguna zona se queda sin las dos auxiliares a la vez, pero dos
combinan falta de historia con una auxiliar ausente:

| La fila tiene… | Zonas | Filas | % del test |
|---|---|---|---|
| Historia + subestaciones + consumo | 180 | 2,135 | 78.6% |
| Historia, pero le falta una auxiliar | 8 | 80 | 2.9% |
| **Sin historia**, con ambas auxiliares | 40 | 476 | 17.5% |
| **Sin historia** y sin una auxiliar | 2 | 24 | 0.9% |

Decide desde el principio qué predices cuando falte información, porque si lo dejas para el
final vas a improvisar mal. Una cadena de respaldo razonable: si la zona tiene historia, úsala;
si no, recurre a lo que sepas de su operador o de sus vecinos geográficos; y si no tienes nada,
a un valor global sensato. Rellenar con `0` o dejar `NaN` es la peor opción posible.

**No confundas "no aparece" con "vale cero".** Que una zona no esté en `consumption.csv` no
significa que no tenga clientes: significa que no tenemos el dato.

**Cruza siempre por `id`.** `test.csv` viene barajado y `sample_submission.csv` viene ordenado.
Si pegas tus predicciones por posición de fila, cada una cae en la zona equivocada y el archivo
**no da error**: solo puntúa pésimo.

---

## Sobre los datos

Registros operativos reales de una red de distribución eléctrica nacional, anonimizados antes
de publicarse: identificadores reemplazados por códigos sin significado, fechas convertidas en
índices relativos, coordenadas proyectadas sobre un plano local de orientación arbitraria y
categorías sin etiqueta descriptiva.

**Los valores numéricos no fueron alterados.** Las relaciones entre variables, la estructura
temporal y la geometría relativa se conservan intactas: la anonimización no cambia la
dificultad ni la naturaleza del problema.
```

---

# 3 · EVALUATION

````markdown
## Métrica

Se evalúa con **RMSLE** (raíz del error cuadrático medio logarítmico). Menor es mejor.

$$\text{RMSLE} = \sqrt{\frac{1}{n}\sum_{i=1}^{n}\left(\ln(1+\hat{y}_i) - \ln(1+y_i)\right)^2}$$

```python
import numpy as np

def rmsle(y_true, y_pred):
    y_pred = np.clip(y_pred, 0, None)
    return np.sqrt(np.mean((np.log1p(y_pred) - np.log1p(y_true)) ** 2))
````

### Por qué RMSLE y no RMSE

El target es muy asimétrico: la mayoría de zonas registra valores bajos, una fracción de los
periodos vale exactamente cero, y existen episodios extremos de magnitud mucho mayor. Con un
error absoluto, el ranking lo decidirían unos pocos casos catastróficos y el reto sería una
lotería.

El logaritmo mide **error relativo**. Equivocarse por dos horas cuando el valor real es dos es
grave; equivocarse por dos horas cuando el valor real es cien es una predicción muy buena. Mismo
error absoluto, error logarítmico completamente distinto.

> La métrica que te evalúa, la que usas para validar y la que tu modelo minimiza por dentro no
> son automáticamente la misma cosa. Cuando no coinciden, puedes mejorar en una mientras
> empeoras en la otra y darte cuenta tarde. Piensa qué está optimizando realmente tu modelo
> cuando llamas a `.fit()`.

---

## Formato de entrega

Un CSV con dos columnas y **2,715 filas** más la cabecera, con los mismos `id` de
`sample_submission.csv`: sin duplicados, sin faltantes, sin negativos.

```
id,target
1,3.412
2,0.881
3,12.05
etc.
```

Puntos de referencia:

| Qué envías | RMSLE |
|---|---|
| `sample_submission.csv` sin tocar (todo 0) | 1.4693 |
| La mediana del train en todas las filas | 0.9193 |
| Un modelo razonable | ~0.83 |

---

## Leaderboard

Durante la competencia solo ves tu puntaje sobre el **30%** de las filas (unas 800). El **70%**
restante permanece oculto y define la clasificación final, que se revela al cierre.

Ese 30% sirve para orientarte, no para afinar. Un modelo ajustado a fuerza de mirar el
leaderboard público suele perder posiciones cuando se revela el privado. Tu validación local es
la medida que importa.
```

---

# 4 · PRIZES

```markdown
| Puesto | Premio |
|---|---|
| 1° | [S/ __] |
| 2° | [S/ __] |
| 3° | [S/ __] |

Para cobrar hay que entregar un **notebook reproducible** que genere la predicción final a
partir únicamente de los archivos de esta competencia. Se envía por [canal] antes de [fecha] y
se revisa antes de premiar. Una predicción que no pueda reproducirse queda descalificada.
```

---

# 5 · CITATION

```markdown
[Nombre del organizador o del equipo]. Grid Reliability Challenge. Kaggle, [año].
https://kaggle.com/competitions/[slug]
```

---

# 6 · RULES

Si el editor ofrece campo de reglas, o si no, añadirlas al final de la Description.

```markdown
1. **Prohibido usar cualquier fuente de datos externa.** Toda predicción debe basarse
   únicamente en los archivos de esta competencia.
2. **Máximo 5 envíos por día.** Al cierre puedes seleccionar hasta 2 para el ranking final.
3. **Equipos de hasta 3 personas.** Un participante, un solo equipo. No se admiten cuentas
   múltiples.
4. **El archivo debe respetar el formato de `sample_submission.csv`:** los 2,715 identificadores,
   sin duplicados ni faltantes, sin valores negativos ni vacíos.
5. **Los premiados entregan notebook reproducible** (ver Prizes).

Los organizadores se reservan el derecho de revisar cualquier envío anómalo.
```

---

# 7 · Pestaña DATA — descripción de cada archivo

Kaggle deja poner una descripción por archivo al subirlos. Aquí va la de cada uno.

## train.csv

````markdown
Panel histórico. **Una fila por zona y periodo.** 41,569 filas · 278 zonas · periodos 1 a 232.

| Columna | Tipo | Descripción |
|---|---|---|
| `zone_id` | texto | Zona de la red. Llave de unión con las auxiliares |
| `company_id` | texto | Empresa que opera la zona. 23 empresas |
| `t` | entero | Índice de periodo, consecutivo. Cada unidad es un mes |
| `month` | entero | Posición en el ciclo anual (1–12). Captura estacionalidad. No es el mes calendario |
| `target` | decimal | **La variable a predecir.** Duración media de interrupción por usuario, en horas/usuario-mes |
| `freq` | decimal | Frecuencia media de interrupción por usuario, en interrupciones/usuario-mes |
| `target_a` | decimal | Porción de `target` originada en el primer nivel de la cadena eléctrica |
| `target_b` | decimal | Porción originada en el segundo nivel |
| `target_c` | decimal | Porción originada en el tercer nivel |

`target_a + target_b + target_c = target`. Por eso esas tres columnas, igual que `freq`,
**solo existen aquí**: en el test serían la respuesta. Como historia sí son útiles — dicen si
una zona falla por su propia red o por la que la alimenta.
```

## test.csv

```markdown
Las filas a predecir. **Una fila por zona y periodo.** 2,715 filas · 230 zonas · periodos 233 a 244.

| Columna | Tipo | Descripción |
|---|---|---|
| `id` | entero | Identificador de la fila. Es lo que se entrega en la submission |
| `zone_id` | texto | Zona de la red |
| `company_id` | texto | Empresa que opera la zona |
| `t` | entero | Índice de periodo, misma escala que en train |
| `month` | entero | Posición en el ciclo anual |

**42 de estas zonas no aparecen en `train.csv`** (500 filas, el 18% del test). No tienen
historia propia: no es un error del dataset, es parte del reto.

Las filas vienen en orden aleatorio. Cruza siempre por `id`.
```

## substations.csv

```markdown
Inventario de infraestructura. **Una fila por subestación**, no por zona: hay que agregarla
antes de unirla. 135,154 filas · 792 zonas. Una zona tiene entre 1 y ~12,000 subestaciones.

| Columna | Tipo | Descripción |
|---|---|---|
| `zone_id` | texto | Zona a la que pertenece la subestación |
| `capacity` | decimal | Capacidad instalada de la subestación |
| `demand_sp` | decimal | Demanda máxima de servicio particular |
| `demand_ap` | decimal | Demanda máxima de alumbrado público |
| `voltage_class` | texto | Clase de tensión de operación. Seis valores, `VA` a `VF` |
| `ownership` | texto | `A` si es de la distribuidora, `B` si es de un tercero |
| `x` | decimal | Coordenada horizontal, en km sobre un plano local |
| `y` | decimal | Coordenada vertical, en el mismo plano |

El plano `x`/`y` conserva las distancias reales: dos subestaciones cercanas en el plano lo están
en la realidad. El origen y la orientación son arbitrarios, así que la posición absoluta no
significa nada, pero las distancias y los vecindarios sí.

No hay dimensión temporal: es una foto fija de la infraestructura.
```

## consumption.csv

```markdown
Demanda y clientes. **Una fila por (zona, periodo, tarifa, segmento)** — esas cuatro columnas
son clave única. 125,994 filas · 374 zonas · periodos 209 a 232 (los últimos 24 del histórico).
Entre 1 y 44 filas por zona-periodo, con mediana 15.

| Columna | Tipo | Descripción |
|---|---|---|
| `zone_id` | texto | Zona de la red |
| `t` | entero | Índice de periodo, misma escala que en train |
| `tariff` | texto | Código de opción tarifaria. 60 valores distintos |
| `segment` | texto | Segmento de consumo. Cuatro valores, `SA` a `SD` |
| `customers` | entero | Suministros facturados en esa combinación (puntos de servicio) |
| `kwh_per_customer` | decimal | Consumo promedio por suministro, en kWh |
```

## sample_submission.csv

```markdown
La plantilla de entrega. 2,715 filas, los mismos `id` de `test.csv`, del 1 al 2715.

| Columna | Tipo | Descripción |
|---|---|---|
| `id` | entero | Identificador de la fila |
| `target` | decimal | Tu predicción. Número no negativo |

Los ceros son un relleno para que el archivo sea válido desde el primer minuto: puedes subirlo
tal cual para probar el circuito de envío. Puntúa 1.4693, la peor predicción posible.

Reemplaza la columna `target` por tus predicciones, **cruzando por `id`** — este archivo viene
ordenado y `test.csv` viene barajado.
````

---

# Cobertura al unir (opcional, para la Description o la pestaña Data)

```markdown
No todas las zonas del test aparecen en todas las tablas. Los faltantes producen nulos al unir;
no fueron imputados.

| Tabla | Zonas del test | Filas del test |
|---|---|---|
| `train.csv` (tiene historia) | 188 / 230 · 81.7% | 2,215 / 2,715 · 81.6% |
| `substations.csv` | 225 / 230 · 97.8% | 2,671 / 2,715 · 98.4% |
| `consumption.csv` | 225 / 230 · 97.8% | 2,655 / 2,715 · 97.8% |

Hay que predecir las 2,715 filas de todas formas.
```
