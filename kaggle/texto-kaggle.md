# Textos para publicar en Kaggle

Cada bloque va a un campo del wizard de Community Competitions. Copiar y pegar tal cual.
Lo que está `[entre corchetes]` hay que completarlo antes de publicar.

> ⚠️ **Nada de este texto menciona el origen real de los datos, ni la palabra SAIDI, ni el
> truco del logaritmo.** Si se edita, mantener esas tres omisiones: el reto depende de ellas.

---

## 1 · TITLE

```
Grid Reliability Challenge
```

## 2 · SUBTITLE

```
¿Cuántas horas estará sin electricidad cada zona de la red el próximo año?
```

---

## 3 · DESCRIPTION (pestaña Overview)

```markdown
## El problema

Cuando se va la luz en un barrio, alguien tiene que responder por ello. Las empresas
distribuidoras de electricidad reportan cada mes, zona por zona, cuánto tiempo estuvo sin
suministro un cliente promedio. Con ese número los reguladores miden la calidad del servicio,
imponen multas y deciden dónde hay que invertir.

Tu tarea es predecirlo.

Se te entrega el historial completo de interrupciones de una red de distribución eléctrica
nacional: **232 periodos mensuales consecutivos** —unos diecinueve años de operación— para
cada zona de la red. Tienes que predecir las horas sin suministro de los **12 periodos
siguientes**.

## Por qué no es un ejercicio de regresión más

Tres cosas hacen a este problema distinto de lo que probablemente hayas visto:

**1. El horizonte es largo y honesto.** Para predecir el último mes del test, el dato más
fresco que tienes tiene doce meses de antigüedad. No existe el atajo de copiar el mes anterior.
Si tu validación local sí lo permite, te dará un número optimista que el leaderboard no va a
confirmar.

**2. Hay zonas sin pasado.** 42 de las 230 zonas del test no aparecen en el histórico: son
unas 500 filas, el 18% de lo que tienes que predecir. No hay historia que mirar, y la única
manera de estimarlas es razonar por analogía con zonas parecidas. Ahí es donde las tablas
auxiliares dejan de ser decorativas.

**3. La forma del target manda.** Antes de entrenar nada, grafica la distribución de la
columna `target`. No se parece a la de un ejercicio típico, y esa forma condiciona casi todas
las decisiones que vas a tomar después: qué modelo, qué función de pérdida y cómo validar.
Es lo primero que conviene hacer, y probablemente lo más rentable.

## Los datos

Cinco archivos. El panel principal viene listo para usar; las dos tablas auxiliares vienen
**sin agregar**, a propósito: hay una fila por subestación y una fila por (zona, tarifa,
periodo). Resumirlas al nivel de zona y unirlas al panel es parte del trabajo, y en un proyecto
real es la mitad del oficio.

| Archivo | Filas | Qué es |
|---|---|---|
| `train.csv` | 41,569 | Historial de interrupciones con los valores reales |
| `test.csv` | 2,715 | Las filas a predecir |
| `substations.csv` | 135,154 | Inventario de subestaciones (sin agregar) |
| `consumption.csv` | 755,460 | Consumo por zona, tarifa y periodo (sin agregar) |
| `sample_submission.csv` | 2,715 | Formato de entrega |

## Sobre los datos

Son registros operativos reales de una red de distribución eléctrica nacional, anonimizados
antes de publicarse: los identificadores de empresas y zonas se reemplazaron por códigos sin
significado, las fechas se convirtieron en índices relativos, las coordenadas se proyectaron
sobre un plano local de orientación arbitraria y las categorías se presentan sin etiqueta
descriptiva.

**Los valores numéricos no fueron alterados.** Las relaciones entre variables, la estructura
temporal y la geometría relativa entre zonas se conservan intactas: la anonimización no cambia
la dificultad ni la naturaleza del problema.
```

---

## 4 · EVALUATION (pestaña Evaluation)

```markdown
## Métrica

Las predicciones se evalúan con **RMSLE** (raíz del error cuadrático medio logarítmico).
Menor es mejor.

$$\text{RMSLE} = \sqrt{\frac{1}{n}\sum_{i=1}^{n}\left(\ln(1+\hat{y}_i) - \ln(1+y_i)\right)^2}$$

donde $\hat{y}_i$ es tu predicción y $y_i$ el valor real.

En Python:

```python
import numpy as np

def rmsle(y_true, y_pred):
    y_pred = np.clip(y_pred, 0, None)
    return np.sqrt(np.mean((np.log1p(y_pred) - np.log1p(y_true)) ** 2))
```

## Por qué RMSLE y no RMSE

El target es muy asimétrico: la mayoría de zonas registra valores bajos, una fracción
importante de los periodos vale exactamente cero, y existen episodios extremos de magnitud
mucho mayor. Con un error absoluto convencional, el ranking lo decidirían unos pocos casos
catastróficos y el reto sería una lotería.

El logaritmo mide **error relativo** en lugar de absoluto. Equivocarse por dos horas cuando el
valor real es dos es un error grave; equivocarse por dos horas cuando el valor real es cien es
una predicción muy buena. Ambos casos tienen el mismo error absoluto y un error logarítmico
completamente distinto.

> Vale la pena detenerse aquí. La métrica que te evalúa, la que usas para validar y la que tu
> modelo minimiza por dentro no son automáticamente la misma cosa. Cuando no coinciden, es
> perfectamente posible mejorar en una mientras empeoras en la otra, y darte cuenta tarde.
> Piensa qué está optimizando realmente tu modelo cuando llamas a `.fit()`.

## Leaderboard público y privado

Durante la competencia solo verás tu puntaje sobre el **30%** de las filas del test. El **70%**
restante permanece oculto y define la clasificación final, que se revela al cierre.

Ese 30% son unas 800 filas: suficiente para orientarte, insuficiente para afinar contra él.
Un modelo ajustado a fuerza de mirar el leaderboard público suele perder posiciones cuando se
revela el privado. La forma correcta de medirte es construir tu propia validación con el train,
imitando la estructura del reto: entrena con los periodos antiguos y evalúate con los recientes.

## Formato de entrega

Un CSV con dos columnas y 2,715 filas más la cabecera. Los `id` deben ser exactamente los de
`sample_submission.csv`, sin duplicados ni faltantes.

```
id,target
1,3.412
2,0.881
3,12.05
```

Se rechazan archivos con valores negativos, vacíos o no numéricos.
```

---

## 5 · DATA DESCRIPTION (pestaña Data)

```markdown
Cinco archivos. Todos se unen por `system_id`; `consumption.csv` además por `t`.

**Cobertura del join:** el 98.4% de las zonas del test aparece en `substations.csv` y el
97.8% en `consumption.csv`. El resto producirá nulos al unir: el tratamiento queda a tu
criterio, no fueron imputados.

---

### train.csv — 41,569 filas, 278 zonas, periodos 1 a 232

El panel histórico. Una fila por zona y periodo.

| Columna | Tipo | Descripción |
|---|---|---|
| `system_id` | texto | Zona de la red. Llave de unión con las tablas auxiliares |
| `company_id` | texto | Empresa que opera la zona. 23 empresas; varias zonas por empresa |
| `t` | entero | Índice de periodo, consecutivo. Cada unidad es un mes |
| `month` | entero | Posición dentro del ciclo anual, de 1 a 12. Sirve para capturar estacionalidad. No corresponde al mes calendario |
| `target` | decimal | **La variable a predecir.** Horas sin suministro por cliente en el periodo. No negativo |
| `freq` | decimal | Número de interrupciones por cliente en el periodo. Información histórica, no se predice |
| `target_a` | decimal | Porción de `target` originada en el primer nivel de la cadena eléctrica |
| `target_b` | decimal | Porción originada en el segundo nivel |
| `target_c` | decimal | Porción originada en el tercer nivel |

Las tres columnas `target_*` descomponen el indicador según dónde se originó la interrupción,
y suman el total. Por eso **solo existen en `train.csv`**: en el test serían la respuesta. Como
historia sí son útiles — dicen si una zona falla por su propia red o por la red que la
alimenta, que son regímenes distintos y persistentes.

Lo mismo aplica a `freq`: está en el histórico, no en el test.

---

### test.csv — 2,715 filas, 230 zonas, periodos 233 a 244

| Columna | Tipo | Descripción |
|---|---|---|
| `id` | entero | Identificador de la fila. Es lo que se entrega en la submission |
| `system_id` | texto | Zona de la red |
| `company_id` | texto | Empresa que opera la zona |
| `t` | entero | Índice de periodo |
| `month` | entero | Posición dentro del ciclo anual |

**42 de estas zonas no aparecen en `train.csv`** — unas 500 filas, el 18% del test. No tienen
historia propia. No es un error del dataset: es parte del reto.

---

### substations.csv — 135,154 filas, 792 zonas

Inventario de infraestructura. **Una fila por subestación**, no por zona: hay que agregarla.

| Columna | Tipo | Descripción |
|---|---|---|
| `system_id` | texto | Zona a la que pertenece la subestación |
| `capacity` | decimal | Capacidad instalada de la subestación |
| `demand_sp` | decimal | Demanda máxima de servicio particular |
| `demand_ap` | decimal | Demanda máxima de alumbrado público |
| `voltage_class` | texto | Clase de tensión de operación. Seis valores, `VA` a `VF` |
| `ownership` | texto | `A` si es de la distribuidora, `B` si es de un tercero |
| `x` | decimal | Coordenada horizontal, en kilómetros sobre un plano local |
| `y` | decimal | Coordenada vertical, en el mismo plano |

El plano `x`/`y` conserva la geometría relativa: dos subestaciones cercanas en el plano lo
están en la realidad. El origen y la orientación son arbitrarios, así que la posición absoluta
no significa nada, pero las distancias y los vecindarios sí.

---

### consumption.csv — 755,460 filas, 374 zonas, periodos 209 a 232

Demanda y clientes. **Una fila por (zona, tarifa, periodo)**, no por zona: hay que agregarla.
Cubre solo los últimos 24 periodos del histórico.

| Columna | Tipo | Descripción |
|---|---|---|
| `system_id` | texto | Zona de la red |
| `t` | entero | Índice de periodo, en la misma escala que en train |
| `tariff` | texto | Código de tarifa aplicada. 60 valores distintos |
| `segment` | texto | Segmento de consumo. Cuatro valores, `SA` a `SD` |
| `customers` | entero | Clientes facturados en esa combinación |
| `kwh_per_customer` | decimal | Consumo promedio por cliente, en kWh |

---

### sample_submission.csv — 2,715 filas

| Columna | Tipo | Descripción |
|---|---|---|
| `id` | entero | Los mismos identificadores de `test.csv` |
| `target` | decimal | Tu predicción. Número no negativo |
```

---

## 6 · RULES (pestaña Rules)

```markdown
1. **Prohibido usar cualquier fuente de datos externa.** Toda predicción debe basarse
   únicamente en los archivos entregados en esta competencia.

2. **Máximo 5 envíos por día.** Al cierre puedes seleccionar hasta 2 envíos para el ranking
   final. Si no seleccionas, se toman tus 2 mejores del leaderboard público.

3. **Equipos de hasta 3 personas.** Cada participante pertenece a un solo equipo y no se
   admiten cuentas múltiples.

4. **El archivo de entrega debe respetar el formato de `sample_submission.csv`:** mismos
   identificadores, sin duplicados ni faltantes, sin valores negativos ni vacíos.

5. **Para cobrar el premio hay que entregar un notebook reproducible** que genere la predicción
   final a partir únicamente de los archivos de la competencia. Se entrega por
   [canal: correo / formulario / Discord] antes de [fecha] y se revisa antes de premiar.
   Una predicción que no pueda reproducirse queda descalificada.

Los organizadores se reservan el derecho de revisar cualquier envío que resulte anómalo.
```

---

## 7 · TIMELINE

```
Apertura            [fecha y hora]
Cierre de equipos   [fecha y hora]
Cierre de envíos    [fecha y hora]
Resultados          [fecha y hora]
```

## 8 · PRIZES

```
1er lugar   [S/ __]
2do lugar   [S/ __]
3er lugar   [S/ __]

Sujeto a la entrega del notebook reproducible (regla 5).
```
