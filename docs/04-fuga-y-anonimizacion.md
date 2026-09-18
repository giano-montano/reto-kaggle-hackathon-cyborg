# 04 — Fuga de datos y anonimización

El problema más serio del reto y cómo lo estamos manejando. **Léelo completo antes de generar
los CSVs**: hay dos columnas que si se publican tal cual anulan todo el esfuerzo.

---

## 1. El problema

**El target del reto es data pública.**

Los indicadores SAIDI/SAIFI por empresa y sistema eléctrico están publicados por OSINERGMIN
en la [Plataforma Nacional de Datos Abiertos](https://www.datosabiertos.gob.pe/dataset/indicadores-de-calidad-de-suministro-de-las-empresas-de-distribuci%C3%B3n-el%C3%A9ctrica-nivel),
descargables en CSV, con exactamente las mismas columnas que tiene `horalux.db`. Lo mismo
aplica al reporte de consumo eléctrico y al de subestaciones, que también publica OSINERGMIN — y este último trae además un servicio ArcGIS que las dibuja sobre un mapa sin necesidad de descargar nada.

Es decir: **las respuestas del test están a una descarga de distancia.** Con 4 días, premio en
juego y estudiantes de informática, hay que asumir que alguien puede llegar ahí.

---

## 2. Por qué el notebook obligatorio no basta

La primera reacción es "pido notebook reproducible y listo". No alcanza, y conviene entender
exactamente por qué antes de confiar en esa medida.

**Lo que sí para:** al que descarga las respuestas y las sube tal cual. Sale con un score
perfecto (≈ 0.00) y sin código que lo explique. Es una confesión y se detecta sola.

**Lo que no para:** al competente. Quien tiene las respuestas no necesita pegarlas — tiene
algo mucho mejor, **un set de validación perfecto**. Puede probar 50 variantes de modelo y
conocer el score privado exacto de cada una antes de enviar, mientras el resto adivina desde
un leaderboard público ruidoso con submissions limitadas. Después escribe un notebook
completamente legítimo, con un score bueno pero no sospechoso.

**Esa ventaja es real, grande e indetectable.** No hay defensa técnica contra ella mientras el
target venga de data pública.

---

## 3. Lo que sí estamos haciendo

Tres capas, ninguna perfecta, que juntas hacen que el atajo cueste más de lo que rinde.

### Capa 1 — Anonimización: subir el costo de encontrar la fuente

La cadena que alguien tiene que completar es: sospechar que es data real → identificar el
dominio → identificar país y entidad → encontrar el portal → hacer el match por huella de
valores.

Sin anonimizar, la cadena se rompe sola: una columna llamada `saidi` en Google lleva a
OSINERGMIN en el primer resultado. Anonimizado, hay que hacer trabajo detectivesco real.

**Estimación honesta: 10–20%** de que alguien complete la cadena, y menos de que la
operacionalice. Son estudiantes de informática en un hackathon de 4 días, no veteranos de
Kaggle con el reflejo de auditar la procedencia de la data.

### Capa 2 — La regla escrita

En las reglas del reto: **"prohibido usar cualquier fuente de datos externa"**, sin decir cuál
es la fuente original.

El punto es convertir el atajo en una **infracción consciente** en vez de un descuido del
organizador. No es lo mismo "encontré esto y lo usé" que "sabía que estaba prohibido".

### Capa 3 — Notebook para cobrar el premio

Filtra al copy-paste (capa barata) y obliga a que el ganador pueda explicar lo que hizo, que
además es lo que queremos pedagógicamente.

### Y un termómetro

Sabemos que **un modelo humanamente bien hecho llega a ~0.82–0.85 RMSLE** (doc 03). No es una
regla automática, pero da un umbral calibrado: si alguien aparece con 0.35, hay que mirar de
cerca. Pocos organizadores tienen ese número antes de lanzar.

### Riesgo residual: se asume conscientemente

Con S/50–100 de premio, el cálculo de quien podría hacer trampa no cierra. Se acepta.

---

## 4. Especificación de la anonimización

Lo que hay que implementar. **Los dos puntos marcados ⚠️ son los que anulan todo si se
olvidan.**

### 4.1 Identificadores

| Original | Publicado | Nota |
|---|---|---|
| `cod_sist_elec` = `SE0133` | `system_id` = `SYS_041` | Mapeo aleatorio, no ordenado por el código original |
| `codigo_empresa` = `LDS` | `company_id` = `EMP_07` | Idem |
| `nom_sist_elec` = `LDS-LIMA SUR` | ❌ **eliminar** | Delata geografía y empresa |
| `nombre_sistema`, `nombre_empresa` | ❌ **eliminar** | Idem |

⚠️ El mapeo **no** debe ser alfabético ni preservar el orden del código original: si
`SE0001 → SYS_001`, el orden mismo es una pista.

### 4.2 Tiempo

| Original | Publicado |
|---|---|
| `año` = 2019, `mes` = 201903 | `t` = 183, `month` = 3 |

`t` es el índice del mes desde el inicio de la serie (1, 2, 3, …). Se **conserva** `month`
(1–12) para que la estacionalidad siga siendo aprendible — que es parte del reto.

⚠️ **También hay que eliminar `fecha_corte` y `fecha_emision`**, que son fechas absolutas en
formato `YYYYMMDD` y revientan el índice `t` de inmediato.

### 4.3 ⚠️ Coordenadas — el punto más fácil de olvidar

`substation_records` trae latitud y longitud **reales**:

```
latitud  : -18.35 .. -2.44
longitud : -81.31 .. -68.83
```

Ese rectángulo es exactamente Perú. **Un solo par pegado en Google Maps revienta toda la
anonimización en 10 segundos.**

Transformación propuesta — centrar, rotar y escalar:

```python
import numpy as np

def anonimizar_coords(lat, lon, seed):
    rng = np.random.default_rng(seed)
    theta = rng.uniform(0, 2 * np.pi)          # rotación secreta
    scale = rng.uniform(0.8, 1.25)             # escala secreta
    a = lat - lat.mean()
    b = (lon - lon.mean()) * np.cos(np.radians(lat.mean()))   # corregir la proyección
    x = scale * (a * np.cos(theta) - b * np.sin(theta))
    y = scale * (a * np.sin(theta) + b * np.cos(theta))
    return x, y
```

Se preserva **íntegro** lo que importa para el ML: las distancias relativas entre sistemas, y
por tanto la posibilidad de agrupar sistemas vecinos. Se pierde la identidad geográfica.

⚠️ **`coord_x` y `coord_y` (UTM) hay que eliminarlas también.** Son redundantes con lat/lon y
tan delatoras como ellas — una coordenada UTM con zona 18S es igual de identificable.

### 4.4 Columnas y nombres

| Original | Publicado |
|---|---|
| `saidi` | `target` |
| `saidi_gen` / `saidi_tra` / `saidi_dis` | `target_a` / `target_b` / `target_c` |
| `saifi` | `freq` |
| `tension_primaria` = `"22,9 kV"` | `voltage_primary` = `22.9` (numérico) |
| `propiedad` = `Distribuidora`/`Tercero` | `ownership` = `A`/`B` |
| `consumption_type` = `Residencial`… | `segment` = `R`/`C`/`I`/`A` |
| `source` | ❌ eliminar (`OSINERGMIN_CSV` lo dice todo) |

⚠️ Revisar que **ningún valor de texto** que sobreviva contenga acentos, nombres de empresa o
términos del sector eléctrico peruano.

### 4.5 Lo que NO se toca

- Los valores numéricos del target: no se perturban. Añadir ruido degradaría a todos por igual
  sin quitarle la ventaja a quien tenga las respuestas (seguiría ganando, solo que con un
  score peor). No sirve de nada.
- El orden temporal y la estacionalidad.
- Las magnitudes relativas de potencia, clientes y consumo.

---

## 5. Límite conocido de esta anonimización

Hay que decirlo claro para que nadie se confíe:

**Los valores de entrenamiento *son* los valores públicos reales.** Alguien que sospeche la
fuente puede hacer un join por valores flotantes y recuperar el mapeo completo de
`SYS_041 → SE0133` en unas 30 líneas de pandas: veinte años de SAIDI mensual es una huella
digital única por sistema.

**La anonimización es un rompemuelles, no un muro.** Su función es que la fuga requiera una
decisión deliberada de varios pasos, no un golpe de suerte al googlear un nombre de columna.

La alternativa que sí cerraría el hueco —perturbar los valores de train para romper el
match— tiene el problema de §4.5: no le quita la ventaja al que ya tiene las respuestas.
Se descartó.

---

## 6. Checklist antes de publicar

- [ ] Ningún `SE####`, código de empresa real o nombre de sistema en los CSVs
- [ ] Ningún año absoluto en ninguna columna (revisar `fecha_corte`, `fecha_emision`)
- [ ] `coord_x` / `coord_y` eliminadas
- [ ] `latitud` / `longitud` transformadas; verificar que el centroide no cae en Perú
- [ ] Ninguna columna llamada `saidi`, `saifi` o similar
- [ ] `grep -i` sobre los CSVs buscando: `osinerg`, `minem`, `peru`, `lima`, nombres de
      empresas, `SE0`
- [ ] Semilla de anonimización y mapeo de IDs guardados **fuera del repo público**
      (se necesitan para auditar al top 3)
- [ ] Enero–febrero 2025 excluidos de todo (reserva de verificación)
