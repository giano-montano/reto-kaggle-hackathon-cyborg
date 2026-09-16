# Textos para publicar en Kaggle

Cada bloque va a un campo del wizard de Community Competitions. Copiar y pegar tal cual.
Lo que está `[entre corchetes]` hay que completarlo antes de publicar.

> ⚠️ **Este texto no debe dar pistas sobre la procedencia de los datos.** Si se edita, no añadir:
> - que los datos son reales, ni que los valores no fueron alterados;
> - el origen, el país, el regulador o cómo se reporta el indicador;
> - la palabra SAIDI/SAIFI ni su definición de manual ("por cliente promedio");
> - vocabulario sectorial (servicio particular, alumbrado público, generación/transmisión/distribución);
> - el truco del logaritmo.
>
> Describir la **estructura** de los datos está bien: cualquiera la ve abriendo los CSV.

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

## 3 · OVERVIEW (resumen corto)

```markdown
Predice el tiempo de interrupción eléctrica de cada zona de una red de distribución durante
los próximos 12 meses, a partir de su historial mensual. Hay zonas sin pasado, tablas
auxiliares por agregar y un horizonte que no admite atajos.
```

## 4 · DESCRIPTION

```markdown
## El problema

Tienes el historial de interrupciones de una red de distribución eléctrica: **232 periodos
mensuales consecutivos** por zona. Debes predecir el tiempo de interrupción de cada zona en
los **12 periodos siguientes**.

## Qué lo hace difícil

**Horizonte largo.** Para el último mes del test, tu dato más reciente tiene doce meses. Copiar
el mes anterior no es opción, y una validación que lo permita te dará un número optimista.

**Zonas sin pasado.** 42 de las 230 zonas del test no aparecen en el train (~18% de las filas).
Solo se pueden estimar por analogía con zonas parecidas: ahí entran las tablas auxiliares.

**La forma del target.** Grafica la distribución de `target` antes de entrenar nada. Esa forma
condiciona el modelo, la función de pérdida y la validación.

## Los datos

| Archivo | Filas | Qué es |
|---|---|---|
| `train.csv` | 41,569 | Historial con los valores reales |
| `test.csv` | 2,715 | Filas a predecir |
| `substations.csv` | 135,154 | Inventario de subestaciones (sin agregar) |
| `consumption.csv` | 755,460 | Clientes y consumo por zona, tarifa y periodo (sin agregar) |
| `sample_submission.csv` | 2,715 | Formato de entrega |

Las tablas auxiliares vienen sin agregar a propósito: resumirlas por zona y unirlas al panel
es parte del reto.

Identificadores, fechas, coordenadas y categorías están codificados. Se conservan la
estructura temporal y la geometría relativa entre zonas.
```

---

## 5 · EVALUATION (pestaña Evaluation)

````markdown
Las predicciones se evalúan con **RMSLE** (Root Mean Squared Logarithmic Error) entre el valor
predicho y el valor real. Menor es mejor.

$$\text{RMSLE} = \sqrt{\frac{1}{n}\sum_{i=1}^{n}\left(\ln(1+\hat{y}_i) - \ln(1+y_i)\right)^2}$$

donde $\hat{y}_i$ es la predicción y $y_i$ el valor real.

## Submission File

Para cada `id` del test debes predecir `target`, un número no negativo. El archivo debe tener
cabecera y el siguiente formato:

```
id,target
1,3.412
2,0.881
3,12.05
etc.
```
````

---

## 6 · DATA DESCRIPTION (pestaña Data)

```markdown
Todos los archivos se unen por `system_id`; `consumption.csv` además por `t`.

**Cobertura del join:** el 98.4% de las zonas del test aparece en `substations.csv` y el 97.8%
en `consumption.csv`. El resto dará nulos al unir; no fueron imputados.

---

### train.csv — 41,569 filas, 278 zonas, periodos 1 a 232

Una fila por zona y periodo.

| Columna | Tipo | Descripción |
|---|---|---|
| `system_id` | texto | Zona. Llave de unión con las tablas auxiliares |
| `company_id` | texto | Empresa que opera la zona. 23 empresas |
| `t` | entero | Índice de periodo, consecutivo. Cada unidad es un mes |
| `month` | entero | Posición en el ciclo anual (1–12). No corresponde al mes calendario |
| `target` | decimal | **Variable a predecir.** Tiempo de interrupción de la zona en el periodo, en horas. No negativo |
| `freq` | decimal | Frecuencia de interrupciones de la zona en el periodo |
| `target_a` | decimal | Componente de `target` del origen A |
| `target_b` | decimal | Componente de `target` del origen B |
| `target_c` | decimal | Componente de `target` del origen C |

`target_a + target_b + target_c = target`. Como historia, indican de dónde vienen las
interrupciones de cada zona, un rasgo que tiende a persistir. `freq` y `target_*` solo existen
en train.

---

### test.csv — 2,715 filas, 230 zonas, periodos 233 a 244

| Columna | Tipo | Descripción |
|---|---|---|
| `id` | entero | Identificador de fila, el que se entrega |
| `system_id` | texto | Zona |
| `company_id` | texto | Empresa |
| `t` | entero | Índice de periodo |
| `month` | entero | Posición en el ciclo anual |

**42 zonas no aparecen en train.** No es un error: es parte del reto.

---

### substations.csv — 135,154 filas, 792 zonas

**Una fila por subestación**: hay que agregarla por zona.

| Columna | Tipo | Descripción |
|---|---|---|
| `system_id` | texto | Zona de la subestación |
| `capacity` | decimal | Capacidad instalada |
| `demand_sp` | decimal | Demanda máxima, tipo 1 |
| `demand_ap` | decimal | Demanda máxima, tipo 2 |
| `voltage_class` | texto | Clase de tensión. Seis valores, `VA` a `VF` |
| `ownership` | texto | Tipo de propiedad, `A` o `B` |
| `x` | decimal | Coordenada horizontal, en km sobre un plano local |
| `y` | decimal | Coordenada vertical, mismo plano |

Origen y orientación del plano son arbitrarios: las posiciones absolutas no significan nada,
pero las distancias y vecindarios sí.

---

### consumption.csv — 755,460 filas, 374 zonas, periodos 209 a 232

**Una fila por (zona, tarifa, periodo)**: hay que agregarla. Cubre solo los últimos 24
periodos del train.

| Columna | Tipo | Descripción |
|---|---|---|
| `system_id` | texto | Zona |
| `t` | entero | Índice de periodo, misma escala que train |
| `tariff` | texto | Código de tarifa. 60 valores |
| `segment` | texto | Segmento de consumo. Cuatro valores, `SA` a `SD` |
| `customers` | entero | Clientes facturados |
| `kwh_per_customer` | decimal | Consumo promedio por cliente, en kWh |

---

### sample_submission.csv — 2,715 filas

| Columna | Tipo | Descripción |
|---|---|---|
| `id` | entero | Los mismos de `test.csv` |
| `target` | decimal | Tu predicción. No negativa |
```

---

## 7 · RULES (pestaña Rules)

````markdown
Esta competencia es parte del bloque de Inteligencia Artificial del programa **Hack with DSC** de DSC PUCP.

## Fechas

- **Apertura:** sábado 19 de septiembre de 2026.
- **Cierre de envíos:** sábado 26 de septiembre de 2026, 5:30 pm (hora de Perú, UTC−5).
- **Anuncio del ganador:** sábado 26 de septiembre de 2026, en la sesión de cierre virtual.

## Participación

- La competencia es **individual**. No se permite formar equipos.
- Una cuenta por persona. Enviar desde más de una cuenta es motivo de descalificación.
- Máximo **5 envíos por día**. El contador se reinicia a las 00:00 UTC (7:00 pm hora de Perú).
- Al cierre puedes seleccionar hasta **2 envíos** para el ranking final. Si no seleccionas
  ninguno, se toman automáticamente tus 2 mejores envíos del leaderboard público.

## Datos y código

- No se permite el uso de datos externos. Debes trabajar únicamente con los datos provistos en
  esta competencia.
- Puedes usar cualquier librería de código abierto.
- Puedes compartir código y hallazgos siempre que lo hagas de forma pública en el foro de esta
  competencia, accesible a todos los participantes. No está permitido compartir código o datos
  en privado con otros participantes.

## Evaluación

- La métrica de evaluación es **RMSLE** (Root Mean Squared Logarithmic Error), descrita en la
  pestaña Evaluation.
- El leaderboard público se calcula sobre un subconjunto del set de prueba y es visible durante
  toda la competencia.
- El leaderboard privado se calcula sobre el resto del set de prueba y se revela al cerrar la
  competencia. El ranking final se determina únicamente por el leaderboard privado.
- En caso de empate exacto, gana quien haya enviado primero.

## Premio

- **S/ 50** para el primer puesto del leaderboard privado que cumpla las condiciones de
  elegibilidad.
- Elegibilidad:
  - Ser actualmente estudiante de pregrado de cualquier universidad o instituto.
  - Estar inscrito en el formulario de Luma del programa Hack with DSC antes del viernes 25 de
    septiembre de 2026, 11:59 pm (hora de Perú), indicando tu username de Kaggle y tu correo
    institucional.
- Puedes competir y aparecer en el leaderboard sin inscribirte en Luma, pero no optarás al
  premio.
- Si el primer puesto no es elegible, el premio pasa al siguiente puesto elegible.
- No es necesario asistir a la sesión de cierre para recibir el premio.
- Antes del pago, el ganador deberá acreditar que controla la cuenta de Kaggle con la que
  compitió y compartir con la organización el código que generó su envío final. Un envío que
  no pueda reproducirse con ese código no es elegible.

## Disposiciones generales

- La organización se reserva la decisión final en cualquier caso no contemplado en estas reglas.
- Participar implica aceptar estas reglas.
- Consultas: [correo o canal de DSC].
````

---

## 8 · TIMELINE

```
Apertura              sábado 19 de septiembre de 2026
Cierre de envíos      sábado 26 de septiembre de 2026, 5:30 pm hora de Perú (22:30 UTC)
Anuncio del ganador   sábado 26 de septiembre de 2026, sesión de cierre virtual
```

## 9 · PRIZES

```
1er lugar   S/ 50

Sujeto a las condiciones de elegibilidad de la pestaña Rules.
```
