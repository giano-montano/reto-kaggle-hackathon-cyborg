# 05 — Kaggle Community Competitions: qué permite y qué no

Lo que hay que saber para montar la competencia. Marcamos el origen de cada dato porque
algunas cosas están confirmadas y otras no.

---

## 1. Restricción confirmada: solo CSV

> ✅ **Confirmado por el organizador** revisando el wizard de creación.

Kaggle Community Competitions acepta **únicamente submissions por archivo CSV**. Los
participantes pueden usar el runtime de notebooks de Kaggle como entorno de cómputo, pero eso
es una comodidad, no un canal de entrega controlado.

**No existe el modo "Code Competition"** (donde Kaggle ejecuta el notebook del participante en
un entorno cerrado, sin internet y con límite de runtime, y esa ejecución *es* la submission).
Ese modo está reservado a las competencias oficiales.

### Qué implica para nuestro diseño

Tres consecuencias, en orden de importancia:

1. **No se puede impedir técnicamente el uso de datos externos.** El modo Code Competition es
   el único mecanismo que corta el acceso a internet durante la evaluación. Sin él, la regla
   de "no data externa" es una norma, no una restricción. Ver [doc 04](04-fuga-y-anonimizacion.md).

2. **El notebook reproducible hay que pedirlo fuera de Kaggle.** Un repo o un notebook público
   entregado por otro canal (correo, formulario, el Discord del hackathon), como requisito
   para cobrar el premio. Se revisa a mano y solo para el top 3: 30–60 minutos, una vez.

3. **No se puede limitar el hardware ni el tiempo de cómputo.** Irrelevante aquí: el dataset
   son ~5 MB y el reto se resuelve en una laptop.

---

## 2. Lo que sí ofrece

> Fuente: material público de Kaggle sobre Community Competitions.

| Función | Detalle |
|---|---|
| Costo | Gratis |
| Setup | Wizard self-service, sin aprobación de Kaggle |
| Hosting de datos | Se suben los CSVs al crear la competencia |
| Leaderboard | Público y privado, en tiempo real |
| Métricas | Lista precargada; **no se pueden definir métricas propias** |
| Scoring | Automático contra el archivo de solución |
| Foros | Sección de discusión por competencia |
| Acceso | Se comparte por enlace de invitación |
| Equipos | Permitidos, con tamaño máximo configurable |
| Submissions | Límite diario configurable (por defecto 5/día) |
| Premios | No los administra Kaggle. El pago corre por tu cuenta |

⚠️ **RMSLE tiene que estar en la lista de métricas precargadas.** Es una métrica común en
Kaggle y debería estar, pero **verifícalo en el wizard antes de dar el diseño por cerrado**:
si no estuviera, el plan B es entregar el target ya transformado como `log1p(SAIDI)` y usar
RMSE, que es matemáticamente equivalente — aunque le quita gracia al reto, porque regala la
solución de la trampa del log.

---

## 3. El archivo de solución

El mecanismo central: se sube un CSV privado con las respuestas y una columna `Usage` que
define el split del leaderboard.

```csv
id,target,Usage
1,3.412,Public
2,0.881,Private
3,12.05,Private
...
```

- `Usage = Public` → cuenta para el leaderboard visible durante la competencia
- `Usage = Private` → cuenta para el ranking final, revelado al cerrar
- (`Ignored` existe para excluir filas, no lo usamos)

**Nuestra configuración:** 30% Public / 70% Private, asignado al azar sobre las 2,715 filas de
test. El 70% privado da ~1,900 filas, suficiente para que el ranking final sea estable
(verificado por bootstrap en el [doc 03](03-experimentos-y-resultados.md)).

⚠️ Los `id` del archivo de solución tienen que coincidir exactamente con los de `test.csv` y
`sample_submission.csv`.

---

## 4. Configuración propuesta

| Parámetro | Valor | Por qué |
|---|---|---|
| Métrica | RMSLE | Ver [goal.md §2](../goal.md) |
| Split público/privado | 30 / 70 | Estándar de Kaggle |
| Submissions por día | 5 | ~20 en total en 4 días. Evita ganar por fuerza bruta contra el leaderboard público |
| Tamaño máximo de equipo | 3 | A definir según cómo se organice el hackathon |
| Acceso | Por enlace | Solo participantes del hackathon |
| Duración | 4 días | |

---

## 5. Pendientes de verificar en el wizard

- [ ] ¿RMSLE está en la lista de métricas precargadas?
- [ ] ¿Cuál es el límite de tamaño de los archivos de datos? (nuestro total es ~15 MB
      sin comprimir, así que casi seguro no es problema)
- [ ] ¿Se puede editar el archivo de solución después de crear la competencia, o hay que
      rehacerla? (importante si detectamos un error tarde)
- [ ] ¿La competencia se puede dejar en borrador y publicarla el día del hackathon?

---

## 6. Antes de abrir al público

- [ ] Verificar que `sample_submission.csv` obtiene un score válido al subirlo
- [ ] Verificar que el baseline fuerte (`exp(media de log)`) da ≈ 0.83–0.85 en el leaderboard.
      Si el número no cuadra con lo medido offline, algo está mal en el archivo de solución
- [ ] Verificar que el CSV de un modelo bien hecho da ≈ 0.82–0.84
- [ ] Confirmar que `test.csv` **no** contiene ninguna columna de target
- [ ] Correr el checklist de anonimización del [doc 04 §6](04-fuga-y-anonimizacion.md)
