<div align="center">

# ⚡ ENIGMA: predecir apagones

**Una competencia de machine learning sobre 20 años de cortes de luz reales en el Perú.**<br>
Organizada con [Hack with DSC](https://hack-with-dsc.vercel.app/) (DSC PUCP), del 19 de septiembre al 3 de octubre de 2026.

[🏁 La competencia en Kaggle](https://www.kaggle.com/competitions/enigma-ml-competition) · [📑 Reporte técnico de cierre](cierre/ENIGMA-Reporte-Tecnico-de-Cierre.pdf)

</div>

---

## El reto

Predecir el **SAIDI** mensual de cada sistema eléctrico del país durante 2024, entrenando solo con datos hasta 2023. El SAIDI son las horas que un usuario promedio pasó sin luz ese mes, y es el indicador con el que OSINERGMIN mide la calidad del servicio.

Los participantes no sabían nada de eso: recibieron los datos anonimizados. Qué estaban prediciendo se reveló al cierre.

## Cómo se diseñó

- **Auditar antes de prometer.** Qué se podía modelar de verdad con esta data: [auditoría](docs/01-auditoria-datos.md) y [diccionario](docs/02-diccionario-datos.md).
- **Simular la competencia antes de abrirla.** Baselines, bootstrap del leaderboard y un umbral de sospecha fijado de antemano: [experimentos](docs/03-experimentos-y-resultados.md).
- **Encarecer la trampa.** El target era data pública, a una descarga de distancia. Identificadores, fechas, meses y coordenadas anonimizados: [fuga y anonimización](docs/04-fuga-y-anonimizacion.md).
- **Esconder una lección.** La métrica es RMSLE. El mismo modelo que empata con predecir una constante si se entrena sobre el target crudo, se vuelve de los mejores si se entrena sobre `log1p(target)`: [el diseño completo](goal.md).

## Cómo salió

| | RMSLE (leaderboard privado, menos es mejor) |
|---|---:|
| 🥇 Primer puesto | **0.8176** |
| Modelo de referencia del organizador | 0.8308 |
| Baseline fuerte, sin modelo | 0.8454 |
| Notebook de arranque | 0.8780 |
| Predecir una constante | 0.9148 |

16 participantes con envío válido. 13 superaron el baseline fuerte y 8 le ganaron al modelo del organizador. Del 2.º al 8.º puesto quedaron a menos de 0.004, un empate dentro del ruido de la métrica: está explicado en el [reporte de cierre](cierre/ENIGMA-Reporte-Tecnico-de-Cierre.pdf).

## Qué hay aquí

| Carpeta | Contenido |
|---|---|
| [`kaggle/`](kaggle/) | Lo que recibieron los participantes: datos, guía y notebook de arranque |
| [`kaggle/privado/`](kaggle/privado/) | Lo que no: la solución y la llave de anonimización. **Spoilers** |
| [`docs/`](docs/) | El razonamiento detrás de cada decisión |
| [`experiments/`](experiments/) | Los scripts de baselines, generación y validación. Parten de una base SQLite local que no está versionada |
| [`cierre/`](cierre/) | El reporte que se entregó a los participantes |

## Quiénes

Armado por **[Giano Montaño](https://github.com/giano-montano)** y refinado por **Daniel Malca**.

## Datos

Derivados de tres conjuntos publicados por **OSINERGMIN** en la Plataforma Nacional de Datos Abiertos del Perú, bajo licencia [Open Data Commons Attribution (ODC-BY)](https://opendatacommons.org/licenses/by/1-0/). Fueron anonimizados, recodificados y, en parte, agregados para la competencia.

- [Indicadores de calidad de suministro (SAIDI, SAIFI)](https://www.datosabiertos.gob.pe/dataset/indicadores-de-calidad-de-suministro-de-las-empresas-de-distribuci%C3%B3n-el%C3%A9ctrica-nivel)
- [Reporte del consumo de energía eléctrica](https://www.datosabiertos.gob.pe/dataset/reporte-del-consumo-de-energ%C3%ADa-el%C3%A9ctrica-kwh-mes-organismo-supervisor-de-la-inversi%C3%B3n-en)
- [Subestaciones de distribución de energía eléctrica](https://www.datosabiertos.gob.pe/dataset/subestaciones-de-distribuci%C3%B3n-de-energ%C3%ADa-el%C3%A9ctrica-organismo-supervisor-de-la-inversi%C3%B3n-en)
