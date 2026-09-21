# Runbook — la competencia ya está abierta

> Escrito el 19 sep 2026, con la competencia pública. Regla que ordena todo lo demás:
> **lo que ya vio un participante no se cambia; lo que solo existe en tu cuenta, sí.**
> Un cambio de datos o de respuestas en caliente parte el leaderboard en dos y no hay forma
> de repararlo desde la interfaz de Community Competitions.

## Paso 0 — Saber qué hay publicado (antes de tocar nada)

Tu compa actualizó los CSV antes de abrir. Verifícalo desde fuera, como un participante:

1. Página de la competencia → pestaña **Data** → **Download All**. Descomprime en una carpeta.
2. `python experiments/11_verificar_datos_live.py <carpeta>`

Debe salir `OK` en los cinco archivos y `ids de test live == ids de solution: OK`. Referencia
de lo que hay en el repo:

| Archivo | Filas | Huella |
|---|---|---|
| `train.csv` | 41,569 | `6f65b9218fa4` |
| `test.csv` | 2,715 | `970b012b6a4b` |
| `substations.csv` | 135,154 | `09182423831a` |
| `consumption.csv` | 125,994 | `a321dbb3cefb` |
| `sample_submission.csv` | 2,715 | `6d699bd9d395` |

Si todo sale OK, el leaderboard puntúa bien y no hay nada más que tocar en los datos. Si algo
sale distinto, **no subas nada todavía**: lee el paso 3 primero.

## Paso 1 — El notebook de arranque (urgente)

Luma promete un notebook el primer día y todavía no hay ninguno público: los notebooks privados
no salen en la pestaña Code. La versión subida antes usaba `system_id`, así que tampoco sirve
con los CSV nuevos. La versión del repo ya corre de principio a fin y da **0.86707 público /
0.87803 privado**, exactamente lo que Kaggle te devolvió en la prueba de sandbox.

1. Pestaña **Code** de la competencia → **New Notebook**. Así nace con los datos de la
   competencia ya adjuntos.
2. **File → Import Notebook** → sube `kaggle/notebook-de-arranque.ipynb`.
3. **Run All**. Debe imprimir `consumption 125,994 filas` y escribir `submission.csv` con 2,715
   filas.
4. **Save Version → Save & Run All (Commit)** y espera a que termine.
5. **Share → Public**. Recién entonces aparece en la pestaña Code.
6. Anúncialo en el foro de la competencia y en los grupos.
7. Borra el notebook privado viejo para no confundirte de link.

No hace falta que envíes su `submission.csv` desde tu cuenta: ya sabes qué puntúa, y un envío
tuyo aparece en el leaderboard público.

## Paso 2 — Lo que ya NO se toca

| Cosa | Por qué |
|---|---|
| `solution.csv` | Re-puntuar una competencia activa depende del soporte de Kaggle, y Community Competitions no tiene soporte. Subir otra solución deja unos envíos puntuados con una respuesta y otros con otra. |
| `test.csv` y los `id` | Igual: rompe la correspondencia con las respuestas ya puntuadas. |
| La métrica | Cambiarla invalida todo lo enviado hasta ahora. |
| `train.csv` y las auxiliares | Quien ya escribió su código se queda con un notebook roto y sin culpa. |
| Fechas y límite de envíos | Se pueden editar, pero son el contrato que publicaste en Luma y en Rules. Solo si es imprescindible, y anunciándolo en el foro antes. |

**Nunca envíes `submission_perfecta.csv` ahora.** Un 0.00000 en el leaderboard público le dice
a todo el mundo que existe una respuesta exacta y que el organizador la tiene a mano. Esa
prueba ya se hizo antes de abrir y ya cumplió su función.

## Paso 3 — Si el paso 0 encuentra algo mal

Ordena por daño, no por prisa:

- **Diferencia cosmética** (orden de filas, formato de decimales, columna de más en una
  auxiliar): no toques nada. Documéntalo y sigue.
- **Datos públicos incompletos o con una columna que impide competir**: es el único caso que
  justifica re-subir. Anuncia en el foro **antes** de tocar nada, sube el archivo, y vuelve a
  anunciar cuando esté. La gente pierde trabajo; que al menos no pierda tiempo a ciegas.
- **`test.csv` no casa con `solution.csv`**: la competencia no puntúa lo que cree puntuar. Aquí
  sí hay que parar: anúncialo, y evalúa cerrar y reabrir con datos nuevos antes de que haya
  muchos envíos. Cuanto más tarde, más caro.

## Paso 4 — Lo que sí es seguro cambiar en caliente

Los textos: Overview, Description, Evaluation, **Data description**, Rules. Se editan cuando
quieras y no afectan a ningún envío. Si queda algo pendiente de la versión nueva de los datos
(nombres de columna, el conteo de `consumption.csv`), arréglalo ahí mismo.

El foro de la competencia es tu único canal: todo lo que respondas en privado a un participante
es una ventaja que los demás no tienen, y las Rules dicen justo eso.

## Paso 5 — Operar la semana

- **Termómetro** (privado): mediana global ~0.919 · notebook de arranque ~0.875 · baseline
  fuerte ~0.845 · modelo bueno ~0.83. **Un score claramente mejor que 0.80 es señal para
  auditar** (`docs/06`, "Cómo auditar"). Diferencias menores a ~0.004 son ruido.
- Si aparecen envíos de prueba tuyos en el leaderboard, en **Host → All Submissions** puedes
  ocultar tu equipo. La opción de invalidar envíos ajenos es conocida por fallar; no cuentes
  con ella.
- **26 sep, 5:00 pm:** sesión de cierre. La competencia cierra a las 5:30 pm (22:30 UTC) y el
  leaderboard privado se revela al cerrar. Anuncia al ganador como **provisional**.
- **Después del cierre:** pedir el código del envío final, verificar que controla la cuenta y
  añadir la **atribución a OSINERGMIN** (ODC-By) en la descripción de datos. Antes no: revela
  la fuente.

## Paso 6 — Higiene del repo

- El repo **contiene las respuestas** (`kaggle/privado/`, `experiments/csv/`) en el historial.
  No puede hacerse público ni compartirse con nadie que compita, ni siquiera "para ver el
  notebook".
- `kaggle/notebook-de-arranque.ipynb` está arreglado pero **sin commitear**.
- Sigue pendiente borrar `kaggle/~$ia_del_Participante.docx` y no repartir
  `Guia_del_Participante.docx` (tiene frases que delatan la fuente y reglas viejas).
