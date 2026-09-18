# HANDOFF — estado al 2026-09-16

> Reemplaza al handoff del 2026-09-08. El paquete ya se revisó, los CSV están verificados y la
> competencia está montada en Kaggle, sin publicar todavía. Lo que queda es cerrar el Launch
> Checklist, lanzar el 19 y operar la semana.

**El usuario no es experto en ML.** Explícale el peso de cada decisión. Documento maestro:
`goal.md`. Textos del wizard: `kaggle/texto-kaggle.md`.

---

## 1. El evento (cerrado con el usuario)

| | |
|---|---|
| Nombre público | **ENIGMA** — reto de ML de Hack with DSC (DSC PUCP). Kaggle: *Grid Reliability Challenge* |
| Luma | https://luma.com/6403oinl |
| Apertura | sáb 19 sep 2026, kickoff virtual de 30 min |
| Cierre de envíos | sáb 26 sep 2026, **5:30 pm Perú = 22:30 UTC** |
| Cierre virtual | sáb 26 sep, 5:00 pm (Google Meet): leaderboard en vivo y anuncio del ganador |
| Formato | **Individual**, 5 envíos/día, 2 envíos seleccionables para el ranking final |
| Premio | **S/ 50** al primer puesto elegible del leaderboard privado |
| Elegibilidad | Pregrado (universidad o instituto) + inscrito en Luma antes del vie 25 sep, 11:59 pm, con username de Kaggle y correo institucional |
| Audiencia | Estudiantes principiante–intermedio (pandas + scikit-learn) |

⚠️ Los docs `goal.md`, `docs/05` y `docs/06` todavía dicen **4 días y equipos de 3**. Las bases
de arriba mandan. Solo afecta a los docs internos, no a lo publicado.

---

## 2. Qué está hecho y verificado

### CSV y solución (verificado el 2026-09-16 desde los archivos, no desde los docs)
- `experiments/06_validar_entregables.py` pasa: 41,569 / 2,715 filas, 42 zonas sin historia
  (500 filas, 18.4%), cobertura del join 98.4% / 97.8%, reparto 822 Public / 1,893 Private.
- `test.csv`, `sample_submission.csv` y `solution.csv` tienen los mismos `id`.
- En `b0addee` se regeneraron `test.csv` y `solution.csv`: los `id` viejos seguían el orden
  alfabético de los códigos reales (Spearman 0.99999). **Los nuevos no** (≈0). Los datos no
  cambiaron; los `id` sí, por completo. Los dos archivos van siempre juntos.

### Kaggle
- **`solution.csv` subido = el nuevo.** Confirmado con el envío de ceros en sandbox: Kaggle dio
  1.49172 público / 1.45938 privado. Offline contra el nuevo sale 1.49173 / 1.45939, y contra el
  viejo saldría 1.50064 / 1.45541.
- **Falta confirmar que `test.csv` subido también es el nuevo** (ver §3).
- RMSLE está disponible como métrica.

### Textos (`kaggle/texto-kaggle.md`, commit `1eb8f6e`)
- Overview, Description, Evaluation (formato de Kaggle), Data, Rules, Timeline y Prizes listos.
- Se quitó todo lo que ayudaba a identificar la fuente: "datos reales", "valores no
  alterados", la definición de SAIDI ("por cliente promedio"), reguladores y multas, "red
  nacional", y el vocabulario sectorial.
- `demand_sp` / `demand_ap` **no se renombraron** (ya estaban subidos); solo se neutralizó su
  descripción ("tipo 1 / tipo 2").
- Rules incluye una cláusula añadida: el ganador comparte el código de su envío final y debe
  poder reproducirse. Es la única defensa contra quien descargue las respuestas (ver §5). El
  usuario puede quitarla.

### Notebook de arranque (`kaggle/notebook-de-arranque.ipynb`)
- Encuentra los CSV solo: `/kaggle/input/**`, `.`, `datos-publicos/` o `kaggle/datos-publicos/`.
  Corre en Kaggle y en local (desde `kaggle/` o desde la raíz del repo).
- Ejecutado de principio a fin: su `submission.csv` da **0.8747 total · 0.8671 público ·
  0.8780 privado**.
- Ya está subido a Kaggle y corrió. **No revela el log-transform.**

---

## 3. Pendiente antes de lanzar (en orden)

- [ ] **Commitear** el arreglo de rutas del notebook (sin commitear al escribir esto) y
      re-subirlo a Kaggle: **File → Import Notebook**, reemplazando el anterior.
- [ ] **Prueba de sandbox con el notebook** para confirmar que el `test.csv` subido es el nuevo.
      Su `submission.csv` está en el notebook guardado → pestaña/panel **Output** →
      `/kaggle/working/submission.csv` (descargar, o **Submit** desde ahí). Debe dar
      **≈0.8671 público / ≈0.8780 privado**. Si da ≳1.2, los `id` de `test.csv` no casan con
      `solution.csv`: re-subir `test.csv` del repo.
- [ ] Opcional: baseline fuerte (código en `docs/06`) → **≈0.8459 público / ≈0.8454 privado**.
- [ ] **Dataset Description** (pestaña Data): pegar la sección 6 de `texto-kaggle.md`.
- [ ] **Licencia:** la fuente del target es **ODC-By** (verificado en datosabiertos.gob.pe).
      Elegir "ODC Attribution License (ODC-By)" si aparece; nunca CC0 ni dominio público. La
      atribución a la fuente se añade **al cierre** (§4), porque hacerlo antes la revela.
      Licencias de subestaciones (MINEM) y consumo: no verificadas.
- [ ] Wizard: **tamaño máximo de equipo = 1**, 5 envíos/día, 2 envíos seleccionables, deadline
      **22:30 UTC** del 26 sep.
- [ ] Completar `[correo o canal de DSC]` en Rules.
- [ ] **Luma:** cambiar "Te damos un problema **real** de datos": regala el primer paso para
      encontrar la fuente. Confirmar que el formulario pide username de Kaggle y correo
      institucional.
- [ ] **No repartir `Guia_del_Participante.docx`**: tiene todas las frases delatoras que se
      quitaron de Kaggle y reglas viejas (equipos de 3, 4 días). O reescribirla desde
      `texto-kaggle.md`.
- [ ] Borrar del repo `kaggle/~$ia_del_Participante.docx` (archivo de bloqueo de Word
      commiteado por error).

## 4. Durante y después

- **19 sep:** hacer público el notebook y compartir el link en el kickoff (Luma lo promete).
- **Termómetro** (privado): mediana global ~0.919 · GBM sobre target crudo ~0.956 (la trampa,
  es buscada) · notebook de arranque ~0.878 · baseline fuerte ~0.845 · modelo bueno ~0.83.
  **Un score claramente mejor que 0.80 es señal para auditar** (`docs/06`, "Cómo auditar").
- Diferencias menores a ~0.004 entre dos participantes están dentro del ruido.
- **26 sep, al cierre:** pedir el código al ganador (regla del premio), verificar que controla la
  cuenta y **añadir la atribución a OSINERGMIN** en la descripción de datos (ODC-By). Revelar
  la fuente ahí sirve además como cierre pedagógico.
- Reserva de auditoría: ene–feb 2025 no se publicó (`docs/06`).

## 5. Riesgos aceptados — no reabrir

1. **El target es data pública.** La anonimización es un rompemuelles, no un muro. Quien
   encuentre la fuente tiene un set de validación perfecto, y eso es indetectable. Mitigación:
   textos sin pistas, regla de no usar datos externos, código obligatorio para cobrar y premio
   simbólico. Detalle en `docs/04`.
2. **El repo contiene las respuestas** (`kaggle/privado/`, `experiments/csv/`) en el historial
   de git. Es privado y **no puede hacerse público ni compartirse con nadie que compita**.
3. Community Competitions solo acepta CSV: el código se revisa a mano, solo para el ganador.

## 6. Decisiones cerradas

Target SAIDI mensual · métrica RMSLE · train ≤2023 / test 2024 · 30/70 público/privado ·
3 tablas · cold-start estratificado congelado en `experiments/cold_start_seleccion.json` (la
fuente de verdad, no el script `04`) · anonimización sin perturbar valores · individual ·
S/ 50. Justificación en `goal.md` y `docs/03`–`docs/04`.
