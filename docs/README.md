# Documentación del reto

Punto de entrada para quien se suma al proyecto. Si vienes llegando, **lee en este orden**:

| # | Documento | Qué responde | Léelo si… |
|---|---|---|---|
| — | [`../goal.md`](../goal.md) | Qué reto vamos a lanzar y por qué | siempre, es el documento maestro |
| 01 | [`01-auditoria-datos.md`](01-auditoria-datos.md) | Qué hay realmente dentro de `horalux.db` | vas a tocar la data |
| 02 | [`02-diccionario-datos.md`](02-diccionario-datos.md) | Qué significa cada columna de las tablas útiles | vas a construir features o los CSVs |
| 03 | [`03-experimentos-y-resultados.md`](03-experimentos-y-resultados.md) | Cómo sabemos que el reto funciona | dudas de alguna decisión de diseño |
| 04 | [`04-fuga-y-anonimizacion.md`](04-fuga-y-anonimizacion.md) | Por qué anonimizamos y cómo exactamente | vas a generar los CSVs finales |
| 05 | [`05-kaggle-plataforma.md`](05-kaggle-plataforma.md) | Qué permite y qué no Kaggle Community Competitions | vas a montar la competencia |

Los scripts que producen los números del doc 03 están en [`../experiments/`](../experiments/) y son
reproducibles.

---

## Estado actual (2026-09-04)

**Fase: diseño cerrado, construcción no iniciada.**

| Área | Estado |
|---|---|
| Auditoría de la base de datos | ✅ completa |
| Elección de target y métrica | ✅ decidida (SAIDI mensual, RMSLE) |
| Split temporal | ✅ decidido (train ≤2023, test 2024) |
| Tablas a entregar | ✅ decidido (interrupciones + subestaciones + consumo) |
| Verificación de que el reto discrimina | ✅ medida por bootstrap |
| Calibración del cold-start | ⚠️ ver doc 03 §5 — pendiente de fijar el % final |
| Estrategia anti-fuga | ✅ decidida, ⏳ sin implementar |
| Restricciones de Kaggle | ✅ confirmadas por el organizador |
| Script de generación de CSVs | ❌ no existe |
| Descripción y reglas del reto | ❌ no escritas |
| Notebook de arranque | ❌ no existe |

## Los tres hechos que más te ahorran tiempo

1. **La mayor parte de `horalux.db` no sirve.** De 756 MB y 8 tablas, solo 3 tablas
   (~5 MB en CSV) tienen calidad de ML. Las tablas de COES son escombros de un parseo
   fallido y dos tablas están vacías. Detalle en el doc 01 — **léelo antes de invertir
   tiempo en cualquier tabla.**

2. **El target sale de data pública.** Se puede descargar de `datosabiertos.gob.pe`. No hay
   defensa técnica perfecta; hay una estrategia de mitigación deliberada. Doc 04.

3. **Los números de este repo se han movido dos veces** al corregir errores propios
   (features con fuga; features 100% nulas). Antes de citar un número en una decisión,
   revisa en el doc 03 si está marcado como robusto o como pendiente de confirmar.

## Convenciones

- Los números de RMSLE se reportan siempre con 4 decimales y diciendo sobre qué subconjunto
  se calcularon.
- Todo experimento nuevo va a `experiments/` como script ejecutable, no como notebook, y su
  resultado se resume en el doc 03.
- Nada de lo que está en `data/` se versiona (ver `.gitignore`).
