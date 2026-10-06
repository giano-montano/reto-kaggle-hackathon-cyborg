# -*- coding: utf-8 -*-
"""Genera el reporte tecnico de cierre de ENIGMA como HTML listo para imprimir a PDF."""
import math, io, os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reporte.html")

# ---------------------------------------------------------------- paleta (validada)
BLUE   = "#2a78d6"
ORANGE = "#eb6834"
INK    = "#15150f"
INK2   = "#52514e"
MUTED  = "#8a8982"
RULE   = "#dcdbd5"
GRID   = "#ececE6"
SURF   = "#ffffff"
TINT   = "#f6f5f1"

# ---------------------------------------------------------------- datos
# Leaderboard final (privado, 70%) descargado con la API de Kaggle el 2026-10-05.
SCORES = [0.81764, 0.82468, 0.82500, 0.82546, 0.82681, 0.82752, 0.82790, 0.82853,
          0.83053, 0.83071, 0.83208, 0.83245, 0.83594, 0.87803, 0.95129, 0.98428]

# Referencias en el split privado, recalculadas al cierre desde kaggle/datos-publicos/ contra
# kaggle/privado/solution.csv. El notebook coincide con Kaggle al quinto decimal (0.87803).
REFS = [  # (valor, etiqueta, fila de etiqueta)
    (0.8308, "GBM sobre log1p — referencia del organizador", 0),
    (0.8454, "baseline fuerte: exp(media de log)",            1),
    (0.8780, "notebook de arranque",                          2),
    (0.9148, "predecir una constante",                        3),
]

HIST_RAW = [14111, 5564, 3795, 2853, 2193, 1755, 1478, 1309, 1181, 1054, 874, 798,
            549, 471, 406, 310, 283, 254, 213, 188, 159, 152, 122, 123, 87, 90, 81,
            76, 65, 65, 910]
HIST_LOG = [8026, 3402, 3419, 3453, 3411, 3232, 3103, 2811, 2837, 2645, 1915, 1210,
            804, 499, 309, 199, 107, 68, 35, 23, 21, 13, 14, 5, 4, 3, 1]

# Mediana mensual del SAIDI por anio, panel completo de interruption_records (2004 es parcial
# y se omite). Calculado desde experiments/csv/interruptions.csv.
YEAR_MED = [(2005, 1.42), (2006, 2.00), (2007, 2.58), (2008, 2.79), (2009, 2.98), (2010, 3.24),
            (2011, 2.83), (2012, 3.61), (2013, 3.07), (2014, 2.50), (2015, 2.53), (2016, 2.58),
            (2017, 2.11), (2018, 2.08), (2019, 1.87), (2020, 1.45), (2021, 1.61), (2022, 1.63),
            (2023, 1.73), (2024, 1.60)]

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

# ---------------------------------------------------------------- chart A: dot plot
def chart_leaderboard():
    W, L, R = 652, 30, 76
    TOP, ROW, BOT = 58, 15.5, 30
    n = len(SCORES)
    H = TOP + n * ROW + BOT
    x0, x1 = 0.8105, 0.9930
    pw = W - L - R
    def X(v):
        return L + (v - x0) / (x1 - x0) * pw

    s = ['<svg viewBox="0 0 %d %.0f" width="100%%" role="img" '
         'aria-label="Dot plot de los 16 scores finales, anonimizados, contra cuatro referencias">'
         % (W, H)]

    # franja de empate: del 2do al 8vo puesto, todos dentro de 0.004 (~2 sigmas)
    band_lo, band_hi = SCORES[1], SCORES[7]
    s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>'
             % (X(band_lo) - 3, TOP + ROW, X(band_hi) - X(band_lo) + 6, 7 * ROW, TINT))

    # lineas de referencia + etiquetas, una por renglon para que no se pisen
    for v, lab, row in REFS:
        xv = X(v)
        ly = 11 + row * 11.5
        s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.0f" stroke="%s" stroke-width="1" stroke-dasharray="3 3"/>'
                 % (xv, ly + 2, xv, TOP + n * ROW, MUTED))
        s.append('<text x="%.1f" y="%.1f" font-size="8" fill="%s" font-family="Segoe UI, system-ui, sans-serif">'
                 '%s <tspan fill="%s" font-family="Consolas, monospace" font-size="7.4">%.4f</tspan></text>'
                 % (xv + 4, ly, INK2, esc(lab), MUTED, v))

    # filas
    for i, sc in enumerate(SCORES):
        y = TOP + i * ROW + ROW / 2
        col = ORANGE if i == 0 else BLUE
        s.append('<line x1="%.0f" y1="%.1f" x2="%.0f" y2="%.1f" stroke="%s" stroke-width="1"/>'
                 % (L, y, W - R, y, GRID))
        s.append('<text x="%.0f" y="%.1f" font-size="8" fill="%s" text-anchor="end" font-family="Consolas, monospace">%d</text>'
                 % (L - 6, y + 3, MUTED, i + 1))
        # anillo de superficie de 2px sobre marcas que puedan solaparse
        s.append('<circle cx="%.1f" cy="%.1f" r="5.5" fill="%s"/>' % (X(sc), y, SURF))
        s.append('<circle cx="%.1f" cy="%.1f" r="4.5" fill="%s"/>' % (X(sc), y, col))
        w = "600" if i == 0 else "400"
        fc = INK if i == 0 else INK2
        # halo de superficie para que la linea punteada no atraviese el numero
        s.append('<text x="%.1f" y="%.1f" font-size="8.4" fill="%s" font-weight="%s" '
                 'font-family="Consolas, monospace" stroke="%s" stroke-width="2.6" '
                 'paint-order="stroke" stroke-linejoin="round">%.5f</text>'
                 % (X(sc) + 9, y + 3, fc, w, SURF, sc))

    # eje x
    ay = TOP + n * ROW + 1
    s.append('<line x1="%.0f" y1="%.0f" x2="%.0f" y2="%.0f" stroke="%s" stroke-width="1"/>'
             % (L, ay, W - R, ay, RULE))
    for t in [0.82, 0.84, 0.86, 0.88, 0.90, 0.92, 0.94, 0.96, 0.98]:
        s.append('<line x1="%.1f" y1="%.0f" x2="%.1f" y2="%.0f" stroke="%s" stroke-width="1"/>'
                 % (X(t), ay, X(t), ay + 4, RULE))
        s.append('<text x="%.1f" y="%.0f" font-size="7.6" fill="%s" text-anchor="middle" font-family="Consolas, monospace">%.2f</text>'
                 % (X(t), ay + 14, MUTED, t))
    s.append('<text x="%.0f" y="%.0f" font-size="7.8" fill="%s" font-family="Segoe UI, system-ui, sans-serif">RMSLE en el leaderboard privado — menos es mejor</text>'
             % (L, ay + 26, MUTED))
    s.append("</svg>")
    return "\n".join(s)

# ---------------------------------------------------------------- charts B/C: histogramas
def histogram(counts, w, h, ticks, note):
    L, Rr, T, B = 30, 6, 10, 26
    pw, ph = w - L - Rr, h - T - B
    n = len(counts)
    slot = pw / float(n)
    bw = max(2.2, slot - 2.0)
    mx = float(max(counts))
    s = ['<svg viewBox="0 0 %d %d" width="100%%" role="img" aria-label="%s">' % (w, h, esc(note))]
    base = T + ph
    # dos lineas de referencia discretas
    for frac in (0.5, 1.0):
        yy = base - frac * ph
        s.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="1"/>'
                 % (L, yy, w - Rr, yy, GRID))
        s.append('<text x="%d" y="%.1f" font-size="7" fill="%s" text-anchor="end" font-family="Consolas, monospace">%dk</text>'
                 % (L - 5, yy + 3, MUTED, int(mx * frac / 1000)))
    for i, c in enumerate(counts):
        bh = c / mx * ph
        if bh <= 0:
            continue
        x = L + i * slot + (slot - bw) / 2
        r = min(2.0, bw / 2)
        s.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="%.1f" fill="%s"/>'
                 % (x, base - bh, bw, bh, r, BLUE))
    s.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="1"/>'
             % (L, base, w - Rr, base, RULE))
    for idx, lab in ticks:
        xx = L + (idx + 0.5) * slot
        s.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s" stroke-width="1"/>'
                 % (xx, base, xx, base + 3, RULE))
        s.append('<text x="%.1f" y="%.0f" font-size="7" fill="%s" text-anchor="middle" font-family="Consolas, monospace">%s</text>'
                 % (xx, base + 12, MUTED, esc(lab)))
    s.append('<text x="%d" y="%.0f" font-size="7.4" fill="%s" font-family="Segoe UI, system-ui, sans-serif">%s</text>'
             % (L, base + 23, MUTED, esc(note)))
    s.append("</svg>")
    return "\n".join(s)

def chart_hist_raw():
    ticks = [(0, "0"), (5, "5"), (10, "10"), (15, "15"), (20, "20"), (25, "25"), (30, "30+")]
    return histogram(HIST_RAW, 310, 150, ticks, "target crudo — horas sin suministro al mes")

def chart_hist_log():
    ticks = []
    for k in range(7):
        idx = int(k / 0.25)
        if idx < len(HIST_LOG):
            hv = math.expm1(k)
            lab = "0" if k == 0 else ("%.1fh" % hv if hv < 10 else "%.0fh" % hv)
            ticks.append((idx, lab))
    return histogram(HIST_LOG, 310, 150, ticks, "el mismo target en log1p — mismas 41,569 filas")

def chart_trend():
    W, H, L, Rr, T, B = 652, 128, 30, 8, 12, 30
    pw, ph = W - L - Rr, H - T - B
    n = len(YEAR_MED)
    slot = pw / float(n)
    bw = slot - 7
    mx = 4.0
    base = T + ph
    s = ['<svg viewBox="0 0 %d %d" width="100%%" role="img" aria-label="Mediana mensual del SAIDI '
         'por a&ntilde;o, 2005 a 2024">' % (W, H)]
    for v in (1, 2, 3, 4):
        yy = base - v / mx * ph
        s.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="1"/>'
                 % (L, yy, W - Rr, yy, GRID))
        s.append('<text x="%d" y="%.1f" font-size="7" fill="%s" text-anchor="end" '
                 'font-family="Consolas, monospace">%dh</text>' % (L - 5, yy + 3, MUTED, v))
    for i, (yr, v) in enumerate(YEAR_MED):
        x = L + i * slot + (slot - bw) / 2
        bh = v / mx * ph
        col = ORANGE if yr == 2024 else BLUE
        s.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="2" fill="%s"/>'
                 % (x, base - bh, bw, bh, col))
        if yr in (2012, 2024):
            s.append('<text x="%.1f" y="%.1f" font-size="7.6" fill="%s" text-anchor="middle" '
                     'font-family="Consolas, monospace">%.2f</text>' % (x + bw / 2, base - bh - 4, INK2, v))
        if yr % 5 == 0 or yr == 2024:
            s.append('<text x="%.1f" y="%d" font-size="7" fill="%s" text-anchor="middle" '
                     'font-family="Consolas, monospace">%d</text>' % (x + bw / 2, base + 11, MUTED, yr))
    s.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="1"/>'
             % (L, base, W - Rr, base, RULE))
    s.append('<text x="%d" y="%d" font-size="7.4" fill="%s" font-family="Segoe UI, system-ui, sans-serif">'
             'mediana mensual del SAIDI de todas las zonas, por a&ntilde;o &mdash; horas sin suministro por cliente</text>'
             % (L, base + 24, MUTED))
    s.append("</svg>")
    return "\n".join(s)

# ---------------------------------------------------------------- documento
CSS = """
@page { size: A4; margin: 16mm 15mm 14mm 15mm; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body {
  margin: 0; background: #fff; color: %(INK)s;
  font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
  font-size: 9.7pt; line-height: 1.52; font-feature-settings: "kern" 1;
}
h1 { font-size: 21pt; line-height: 1.12; margin: 0 0 6px; letter-spacing: -0.4px; font-weight: 650; }
h2 { font-size: 12.4pt; margin: 20px 0 7px; font-weight: 650; letter-spacing: -0.15px;
     break-after: avoid; page-break-after: avoid; }
h2 .num { color: %(ORANGE)s; font-family: Consolas, monospace; font-size: 10.5pt;
          margin-right: 7px; font-weight: 700; }
h3 { font-size: 10.2pt; margin: 14px 0 4px; font-weight: 650; break-after: avoid; }
p { margin: 0 0 8px; }
a { color: %(BLUE)s; text-decoration: none; border-bottom: 0.5px solid #b9d2f2; }
strong { font-weight: 650; }
code, .mono { font-family: Consolas, "Courier New", monospace; font-size: 0.92em; }
code { background: %(TINT)s; padding: 0.5px 3px; border-radius: 3px; }

.masthead { border-top: 3px solid %(INK)s; padding-top: 11px; margin-bottom: 16px; }
.kicker { font-size: 8pt; letter-spacing: 1.5px; text-transform: uppercase;
          color: %(ORANGE)s; font-weight: 700; margin-bottom: 9px; }
.sub { font-size: 11pt; color: %(INK2)s; margin: 0 0 11px; line-height: 1.4; }
.meta { font-size: 8pt; color: %(MUTED)s; font-family: Consolas, monospace;
        border-top: 1px solid %(RULE)s; padding-top: 7px; }

.lede { font-size: 10.4pt; line-height: 1.5; }
.lede p { margin-bottom: 9px; }

table { width: 100%%; border-collapse: collapse; margin: 9px 0 11px; font-size: 8.9pt;
        break-inside: avoid; page-break-inside: avoid; }
th { text-align: left; font-weight: 650; font-size: 7.8pt; letter-spacing: 0.4px;
     text-transform: uppercase; color: %(MUTED)s; border-bottom: 1px solid %(INK)s;
     padding: 0 7px 4px 0; }
td { padding: 4.5px 7px 4.5px 0; border-bottom: 0.5px solid %(RULE)s; vertical-align: baseline; }
td.n, th.n { text-align: right; font-family: Consolas, monospace; white-space: nowrap; }
tr.hl td { background: #fdf4ef; font-weight: 600; }
tr.hl td:first-child { box-shadow: inset 3px 0 0 %(ORANGE)s; padding-left: 7px; }
table caption { caption-side: bottom; text-align: left; font-size: 7.8pt; color: %(MUTED)s;
                padding-top: 5px; line-height: 1.4; }

figure { margin: 11px 0 13px; break-inside: avoid; page-break-inside: avoid; }
figcaption { font-size: 7.9pt; color: %(MUTED)s; line-height: 1.45; margin-top: 5px; }
figcaption b { color: %(INK2)s; font-weight: 650; }

.cols2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.callout { border-left: 3px solid %(ORANGE)s; background: %(TINT)s; padding: 9px 12px;
           margin: 11px 0; break-inside: avoid; font-size: 9.4pt; }
.callout .ttl { font-weight: 650; display: block; margin-bottom: 2px; }
.rule { border: 0; border-top: 1px solid %(RULE)s; margin: 16px 0 0; }
ul { margin: 0 0 9px; padding-left: 17px; }
li { margin-bottom: 3.5px; }
.kv { font-size: 8.9pt; }
.kv td:first-child { color: %(INK2)s; width: 37%%; }
.small { font-size: 8.4pt; color: %(INK2)s; }
.stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 9px; margin: 12px 0 14px;
         break-inside: avoid; }
.stat { border-top: 2px solid %(INK)s; padding-top: 6px; }
.stat .v { font-family: Consolas, monospace; font-size: 15pt; font-weight: 700;
           line-height: 1.05; letter-spacing: -0.6px; }
.stat .l { font-size: 7.6pt; color: %(MUTED)s; line-height: 1.3; margin-top: 3px; }
.sig { margin-top: 18px; padding-top: 10px; border-top: 1px solid %(RULE)s;
       font-size: 8.6pt; color: %(INK2)s; }
pre { background: %(TINT)s; border-left: 3px solid %(BLUE)s; padding: 9px 11px; margin: 10px 0;
      font-family: Consolas, "Courier New", monospace; font-size: 8.1pt; line-height: 1.45;
      white-space: pre-wrap; break-inside: avoid; page-break-inside: avoid; color: %(INK)s; }
pre .c { color: %(MUTED)s; }
pre b { color: %(ORANGE)s; font-weight: 700; }
h2.brk { margin-top: 20px; }
figure, table, .callout, .stats, ul { orphans: 3; widows: 3; }
p { orphans: 2; widows: 2; }
""" % dict(INK=INK, INK2=INK2, MUTED=MUTED, RULE=RULE, BLUE=BLUE, ORANGE=ORANGE, TINT=TINT)


HTML = """<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<title>ENIGMA Reporte de Cierre</title>
<style>@@CSS@@</style></head>
<body>

<header class="masthead">
  <div class="kicker">Hack with DSC &middot; Reporte t&eacute;cnico de cierre</div>
  <h1>ENIGMA: ML Challenge</h1>
  <p class="sub">Lo que de verdad estuvieron prediciendo: 20 a&ntilde;os de cortes de luz reales
  del sistema el&eacute;ctrico peruano, publicados por el Estado.</p>
  <div class="meta">5 de octubre de 2026 &middot; competencia individual, 19 sep &ndash; 3 oct &middot; 16 participantes con env&iacute;o v&aacute;lido &middot;
  2,715 predicciones por env&iacute;o &middot; m&eacute;trica RMSLE &middot; leaderboard final privado (70% del test)</div>
</header>

<div class="lede">
<p><strong>No era un dataset sint&eacute;tico, ni un juguete de clase, ni una versi&oacute;n recortada de algo
de Kaggle.</strong> La columna <code>target</code> que estuvieron intentando predecir es el
<strong>SAIDI mensual</strong> &mdash; <em>System Average Interruption Duration Index</em> &mdash; de cada
sistema el&eacute;ctrico del Per&uacute;: las horas que un cliente promedio de esa zona estuvo sin
electricidad durante ese mes. Es el indicador oficial con el que OSINERGMIN mide la calidad del
servicio el&eacute;ctrico, impone multas y decide d&oacute;nde exigir inversi&oacute;n.</p>

<p>Los datos los publica OSINERGMIN en la Plataforma Nacional de Datos Abiertos del Estado
peruano, bajo licencia abierta ODC-BY. Son descargables por cualquiera, ahora mismo, en CSV.
Durante dos semanas estuvieron trabajando sobre un problema real, con n&uacute;meros reales, de un
pa&iacute;s real.</p>
</div>

<div class="stats">
  <div class="stat"><div class="v">685.9</div><div class="l">horas sin luz en el peor
    mes del hist&oacute;rico &mdash; 28 d&iacute;as completos</div></div>
  <div class="stat"><div class="v">2.26</div><div class="l">horas al mes en la zona
    t&iacute;pica (mediana de train)</div></div>
  <div class="stat"><div class="v">11.7%</div><div class="l">de los meses-zona con
    cero interrupciones</div></div>
  <div class="stat"><div class="v">20</div><div class="l">a&ntilde;os de panel mensual, de
    septiembre de 2004 a diciembre de 2024</div></div>
</div>

<h2><span class="num">1</span>De d&oacute;nde sali&oacute; cada archivo</h2>

<p>Los cinco CSV de la competencia se construyeron desde tres datasets p&uacute;blicos de OSINERGMIN.
Nada se simul&oacute; y <strong>el target no se toc&oacute;</strong>: cada hora de corte es la reportada por
las empresas distribuidoras al regulador. Lo &uacute;nico que se transform&oacute; fue lo necesario para
esconder el origen (abajo), y el consumo se agreg&oacute; por zona, periodo, tarifa y segmento.</p>

<table>
<thead><tr><th>Archivo que recibieron</th><th>Dataset p&uacute;blico de origen</th><th class="n">Filas recibidas</th></tr></thead>
<tbody>
<tr><td><code>train.csv</code> / <code>test.csv</code></td>
    <td><a href="https://www.datosabiertos.gob.pe/dataset/indicadores-de-calidad-de-suministro-de-las-empresas-de-distribuci%C3%B3n-el%C3%A9ctrica-nivel">Indicadores de Calidad de Suministro (SAIDI, SAIFI)</a></td>
    <td class="n">41,569 + 2,715</td></tr>
<tr><td><code>consumption.csv</code></td>
    <td><a href="https://www.datosabiertos.gob.pe/dataset/reporte-del-consumo-de-energ%C3%ADa-el%C3%A9ctrica-kwh-mes-organismo-supervisor-de-la-inversi%C3%B3n-en">Reporte del consumo de energ&iacute;a el&eacute;ctrica (kWh-mes)</a></td>
    <td class="n">125,994</td></tr>
<tr><td><code>substations.csv</code></td>
    <td><a href="https://www.datosabiertos.gob.pe/dataset/subestaciones-de-distribuci%C3%B3n-de-energ%C3%ADa-el%C3%A9ctrica-organismo-supervisor-de-la-inversi%C3%B3n-en">Subestaciones de Distribuci&oacute;n de Energ&iacute;a El&eacute;ctrica</a></td>
    <td class="n">135,154</td></tr>
</tbody>
<caption>Los tres bajo licencia Open Data Commons Attribution (ODC-BY). <code>consumption.csv</code> sale
de 1,118,911 registros de origen, agregados. El portal responde
HTTP 418 a <code>curl</code> y <code>wget</code>: hay que descargar desde el navegador.</caption>
</table>

<h3>Qu&eacute; se anonimiz&oacute;, y por qu&eacute;</h3>
<p>Las respuestas del test estaban, literalmente, a una descarga de distancia. Con dos semanas,
premio en juego y leaderboard p&uacute;blico, eso era el riesgo n&uacute;mero uno del reto. La defensa no fue
t&eacute;cnica &mdash; no existe una perfecta &mdash; sino de <strong>costo</strong>: subir lo suficiente el precio
de encontrar la fuente para que modelar saliera m&aacute;s barato que investigar.</p>
<ul>
<li><strong>Identificadores</strong> &rarr; <code>SYS_###</code> y <code>EMP_##</code>, con mapeo aleatorio.</li>
<li><strong>Fechas</strong> &rarr; un &iacute;ndice entero <code>t</code>, sin a&ntilde;o de referencia: el train
termina en <code>t=232</code> y el test ocupa de 233 a 244.</li>
<li><strong>Mes calendario</strong> &rarr; rotado un desplazamiento fijo. <code>month=1</code> no era
enero. La estacionalidad se conserva intacta, pero no se pod&iacute;a cruzar con un calendario externo.</li>
<li><strong>Coordenadas</strong> &rarr; proyectadas a un plano local, rotadas y escaladas: la geometr&iacute;a
relativa entre subestaciones sobrevive, la ubicaci&oacute;n real no.</li>
<li><strong>Columnas delatoras</strong> (<code>source = OSINERGMIN_CSV</code>, nombres de sistemas y
empresas, fechas absolutas, coordenadas UTM) &rarr; eliminadas. Tarifas, tensiones y segmentos
&rarr; recodificados. SAIDI y SAIFI &rarr; renombrados a <code>target</code> y <code>freq</code>. Se
verific&oacute; que los CSV publicados no contuvieran ninguno de los t&eacute;rminos que revelan el origen.</li>
</ul>
<p>&iquest;Aguant&oacute;? Lo que se puede afirmar es m&aacute;s modesto que un s&iacute;. Nadie subi&oacute; un score
cercano a <span class="mono">0.00000</span>, que es lo que da pegar las respuestas tal cual. Pero
quien encontrara la fuente no necesitaba pegarlas: le bastaba con usarlas como validaci&oacute;n
perfecta, y eso no deja huella en el score. No hubo revisi&oacute;n de c&oacute;digo, as&iacute; que nadie puede
certificarlo en ning&uacute;n sentido. Lo que s&iacute; se ve es que ning&uacute;n env&iacute;o se sale de lo que un modelo
honesto alcanza: el mejor, <span class="mono">0.81764</span>, queda a 0.013 del modelo de referencia
y por encima de 0.80, el umbral que se fij&oacute; antes de abrir como se&ntilde;al para auditar.</p>

<h2 class="brk"><span class="num">2</span>El problema, en serio</h2>

<p>El SAIDI se conoce <em>despu&eacute;s</em>. Cuando el reporte mensual llega al regulador, el apag&oacute;n ya
ocurri&oacute;: la multa ya se gan&oacute; y la inversi&oacute;n en reforzar la red lleg&oacute; tarde. Un operador que sepa
en diciembre qu&eacute; zonas van a sufrir el a&ntilde;o siguiente puede mover mantenimiento preventivo y
presupuesto <em>antes</em> de que la red falle.</p>

<h3>Qu&eacute; mide exactamente el n&uacute;mero</h3>

<p>El diccionario oficial del dataset lo define como la <em>duraci&oacute;n de interrupci&oacute;n media por
usuario</em>, en horas por usuario y por mes. Es un promedio ponderado por clientes afectados: 2 horas
de SAIDI pueden ser un corte de 2 horas que dej&oacute; sin luz a toda la zona, o uno de 20 horas que
afect&oacute; a uno de cada diez clientes. El n&uacute;mero no distingue entre las dos cosas. Su pareja es el
<strong>SAIFI</strong>, la frecuencia: cu&aacute;ntas interrupciones sufri&oacute; en promedio cada usuario. Desde 2020,
el mes-zona t&iacute;pico tiene alrededor de una interrupci&oacute;n por usuario (mediana 0.98), y cada corte dura
en mediana unas 2.1 horas.</p>

<p>El dato oficial, adem&aacute;s, separa el SAIDI por origen de la falla, y la suma de las tres partes da
el total exacto en las 51,006 filas. En 2024, el 49% de las horas vino de la red de
<strong>distribuci&oacute;n</strong> (la que llega a la calle), el 36% de <strong>transmisi&oacute;n</strong> (las l&iacute;neas
de alta tensi&oacute;n que alimentan a la zona) y el 15% de <strong>generaci&oacute;n</strong>. Son tres problemas
distintos: una falla de distribuci&oacute;n suele ser local, una de transmisi&oacute;n puede dejar sin luz a
todo lo que esa l&iacute;nea alimenta, y sin generaci&oacute;n no hay energ&iacute;a que distribuir.</p>

<h3>C&oacute;mo se ve el problema por dentro</h3>

<ul>
<li><strong>Unos pocos meses se llevan la mitad de las horas.</strong> El 10% de los meses-zona
concentra el 50% de todas las horas sin luz del hist&oacute;rico; el 1% peor, el 17%.</li>
<li><strong>Los extremos son otra cosa.</strong> El r&eacute;cord, 685.9 horas, es un mes de 2009 en el que
todo el SAIDI vino de generaci&oacute;n: no fall&oacute; la red, faltaba la energ&iacute;a. Seis de los ocho peores
meses del hist&oacute;rico vienen casi enteros de generaci&oacute;n, y cinco de ellos son del mismo sistema,
en 2006 y 2009.</li>
<li><strong>Las zonas son muy desiguales.</strong> En 2024 la zona mediana acumul&oacute; 34 horas sin luz en
el a&ntilde;o. El 10% mejor, menos de 12; el 10% peor, m&aacute;s de 90. La peor, 1,180 horas: 49 d&iacute;as. Ese
10% de zonas peores carg&oacute; con el 36% de todas las horas del pa&iacute;s.</li>
<li><strong>Lo que persiste es la zona, no el mes.</strong> El orden de las zonas por horas anuales se
repite de un a&ntilde;o a otro (correlaci&oacute;n de rangos entre 0.65 y 0.78 desde 2019), y el 71% de las
zonas del 10% peor de 2023 sigui&oacute; en el 25% peor de 2024. Un mes suelto, en cambio, predice mal al
siguiente: en escala logar&iacute;tmica, su correlaci&oacute;n con el mes que viene es 0.40, y con el mismo mes
del a&ntilde;o siguiente, 0.34.</li>
<li><strong>Hay estaci&oacute;n.</strong> Entre 2010 y 2024, la mediana del peor mes del calendario (2.80 h)
casi duplica la del mejor (1.47 h).</li>
</ul>

<figure>
@@CHART_TREND@@
<figcaption><b>Veinte a&ntilde;os de calidad de servicio.</b> La mediana subi&oacute; hasta 3.61 horas en 2012 y
desde entonces cay&oacute; a menos de la mitad: 1.60 en 2024. Parte del cambio es composici&oacute;n &mdash; el
panel pas&oacute; de unas 165 zonas en 2005 a unas 230 &mdash;, pero la direcci&oacute;n de la &uacute;ltima d&eacute;cada es
clara. La media no baj&oacute; tanto (de 7.9 h en 2009 a 4.4 h en 2024), porque la cola de meses
catastr&oacute;ficos sigue ah&iacute;.</figcaption>
</figure>

<p>Esa es la raz&oacute;n del horizonte de 12 meses, que se siente inc&oacute;modo y lo es a prop&oacute;sito. Un
pron&oacute;stico del mes siguiente no sirve para planificar, porque el mantenimiento y la inversi&oacute;n se
deciden con meses de anticipaci&oacute;n. Y el horizonte largo cuesta menos de lo que parece: como el mes
anterior apenas dice m&aacute;s que el mismo mes del a&ntilde;o anterior, lo predecible a un a&ntilde;o vista es casi
lo mismo que a un mes, el <strong>nivel de la zona y su forma estacional</strong>. Los eventos sueltos
&mdash;el transformador que se quema, la l&iacute;nea que cae&mdash; no los anticipa nadie. Para predecir
diciembre de 2024, su dato m&aacute;s fresco ten&iacute;a doce meses de antig&uuml;edad, igual que lo tendr&iacute;a el
planificador real.</p>

<table class="kv">
<tbody>
<tr><td>Unidad de predicci&oacute;n</td><td>un par (zona de la red, mes de 2024)</td></tr>
<tr><td>Corte temporal</td><td>entrenar con &le; 2023, predecir los 12 meses de 2024</td></tr>
<tr><td>Filas de test</td><td>2,715 &mdash; 230 zonas &times; 12 meses, menos huecos del panel</td></tr>
<tr><td>Empresas</td><td>23 distribuidoras; de 1 a 36 zonas cada una</td></tr>
<tr><td>Filas de train</td><td>41,569, de septiembre de 2004 a diciembre de 2023</td></tr>
<tr><td>Zonas sin historia en train</td><td>42 zonas &middot; 500 filas &middot; <strong>18.4% del test</strong></td></tr>
<tr><td>M&eacute;trica</td><td>RMSLE (error cuadr&aacute;tico medio sobre logaritmos)</td></tr>
<tr><td>Divisi&oacute;n del leaderboard</td><td>30% p&uacute;blico durante la competencia, 70% privado al cierre</td></tr>
</tbody>
</table>

<div class="callout"><span class="ttl">Las 42 zonas sin pasado no fueron un accidente.</span>
Siete aparecen de forma natural: sistemas el&eacute;ctricos que figuran por primera vez en el
reporte de 2024 y no tienen ni un mes de hist&oacute;rico. A esas se les sumaron 35 escondidas a prop&oacute;sito, con una selecci&oacute;n
estratificada para que fueran representativas y no un sorteo afortunado. Se verific&oacute; que las 42
tuvieran al menos una tabla auxiliar &mdash; ninguna qued&oacute; fuera de <code>substations.csv</code> y de
<code>consumption.csv</code> a la vez &mdash; para que ninguna fuera impredecible por construcci&oacute;n.</div>

<h2 class="brk"><span class="num">3</span>Lo que pas&oacute; en el leaderboard</h2>

<p>Cuatro referencias, puntuadas contra el mismo <code>solution.csv</code> que usa Kaggle: predecir
una constante, la mediana global (<span class="mono">0.9148</span> en privado); el notebook de
arranque, que predice la mediana de los &uacute;ltimos tres a&ntilde;os de cada zona (<span class="mono">0.8780</span>);
un baseline fuerte sin modelo, <code>exp</code> de la media de <code>log1p</code> en esos mismos tres
a&ntilde;os (<span class="mono">0.8454</span>); y el GBM del organizador, descrito al final
(<span class="mono">0.8308</span>).</p>

<figure>
@@CHART_LB@@
<figcaption><b>Los 16 env&iacute;os finales, anonimizados, contra las cuatro referencias.</b>
En naranja el primer puesto. La franja sombreada marca un empate: del 2&ordm; al 8&ordm;, siete
participantes dentro de 0.0039 de RMSLE, menos de dos sigmas del ruido entre modelos parecidos. Lo
que el eje muestra como un orden, la estad&iacute;stica no lo puede confirmar. El 14&ordm; cae exactamente
sobre la l&iacute;nea del notebook de arranque.</figcaption>
</figure>

<div class="stats">
  <div class="stat"><div class="v">13/16</div><div class="l">superaron el notebook de arranque; el 14&ordm; lo iguala</div></div>
  <div class="stat"><div class="v">13/16</div><div class="l">superaron el baseline fuerte sin modelo</div></div>
  <div class="stat"><div class="v">8/16</div><div class="l">superaron el GBM de referencia del organizador</div></div>
  <div class="stat"><div class="v">2/16</div><div class="l">quedaron por debajo de predecir una constante</div></div>
</div>

<p><strong>El ganador le gan&oacute; al organizador.</strong> El modelo de referencia que se us&oacute; para
validar que el reto fuera resoluble marca 0.8308 en privado; el primer puesto marc&oacute;
<strong>0.81764</strong>, y ocho participantes quedaron por debajo de esa referencia. El reto no ten&iacute;a
techo conocido, y lo levantaron.</p>

<h3>La parte inc&oacute;moda: buena parte del orden es ruido</h3>

<p>Esto hay que decirlo con nombre propio, porque es la lecci&oacute;n estad&iacute;stica del evento. Se midi&oacute;
por bootstrap (200 remuestreos con reemplazo del 70% privado) cu&aacute;nto ruido tiene la m&eacute;trica. Para
comparar un modelo bueno contra un baseline, la &sigma; es 0.0049 y la ventaja de 0.015 es se&ntilde;al
limpia: 3.1 de se&ntilde;al/ruido, gana en el 100% de los remuestreos. Pero <strong>para comparar dos
participantes buenos entre s&iacute; el ruido relevante es otro y es m&aacute;s chico</strong>, porque sus
predicciones est&aacute;n correlacionadas: la &sigma; de la <em>diferencia</em> entre dos GBM bien hechos con
hiperpar&aacute;metros distintos es de 0.0013 a 0.0020. Entre enfoques muy distintos es mayor, as&iacute; que
esa es la vara m&aacute;s fina posible.</p>

<p>Consecuencia directa: <strong>dos participantes separados por menos de ~0.004 est&aacute;n
empatados</strong> dentro de dos sigmas, incluso con esa vara. Los puestos 2 y 3 difieren en
0.00032: eso no es una posici&oacute;n, es la semilla del random. Del 2&ordm; al 8&ordm; hay 0.0039 en
total, as&iacute; que esos siete est&aacute;n empatados entre s&iacute;. Del 2&ordm; al 13&ordm; ning&uacute;n salto entre
vecinos supera 0.0035: cada uno est&aacute; empatado con el de al lado, aunque el 2&ordm; y el 13&ordm;, a 0.011,
s&iacute; se distinguen. La brecha m&aacute;s grande del grupo de arriba es la del 1&ordm; al 2&ordm;: 0.0070.</p>

<p>No es un defecto del reto; es c&oacute;mo se ve un leaderboard honesto con 1,893 filas en el split
privado. La conclusi&oacute;n &uacute;til no es &laquo;qued&eacute; 6&ordm; en vez de 3&ordm;&raquo;, es <strong>&laquo;entr&eacute; al pelot&oacute;n
que resolvi&oacute; el problema&raquo;</strong>. Y para los dos env&iacute;os por encima de 0.9148, la secci&oacute;n siguiente
explica la forma m&aacute;s com&uacute;n de terminar ah&iacute;.</p>

<h2><span class="num">4</span>Lecci&oacute;n 1 &mdash; la m&eacute;trica no es la funci&oacute;n de p&eacute;rdida</h2>

<p>El texto de la competencia dec&iacute;a, antes de cualquier consejo de modelado: <em>&laquo;grafica la
distribuci&oacute;n de <code>train.target</code> y compara su media con su mediana. Lo que veas ah&iacute;
deber&iacute;a cambiar tus siguientes decisiones&raquo;</em>. Esto es lo que hab&iacute;a que ver:</p>

<figure>
<div class="cols2">
  <div>@@CHART_RAW@@</div>
  <div>@@CHART_LOG@@</div>
</div>
<figcaption><b>Izquierda:</b> el target crudo. Media 5.59 h, mediana 2.26 h, m&aacute;ximo 685.9 h,
percentil 99 en 45.2 h. La &uacute;ltima barra acumula todo lo que pasa de 30 horas.
<b>Derecha:</b> el mismo vector en <code>log1p</code>, con el eje etiquetado en horas reales.
Una cola imposible se convierte en algo casi manejable, con un pico aparte en el 11.7% de ceros.</figcaption>
</figure>

<p>Un GBM por defecto minimiza error cuadr&aacute;tico <strong>sobre la escala en que le das el
target</strong>. Si le entregan el SAIDI crudo, el gradiente est&aacute; dominado por un pu&ntilde;ado de
meses catastr&oacute;ficos: el modelo gasta toda su capacidad en acertarle a las 686 horas y abandona
la zona t&iacute;pica &mdash;la mitad de las filas est&aacute; por debajo de 2.26 horas y el 99% por debajo de
45&mdash;, que es donde vive el RMSLE. El resultado medido es brutal: <strong>0.9537, peor que
predecir una constante</strong> (0.9193). Entrenar sobre el target crudo fue literalmente peor que no modelar.</p>

<div class="callout"><span class="ttl">Y ac&aacute; est&aacute; el doble filo que hace la lecci&oacute;n inolvidable.</span>
Ese mismo GBM crudo tiene <strong>el mejor RMSE de todo lo que se midi&oacute;</strong>: 10.78, contra
11.05 del GBM sobre <code>log1p</code>, 11.13 del notebook y 11.42 de la constante. Y el peor RMSLE.
Las dos m&eacute;tricas ordenan a los modelos al rev&eacute;s. No hab&iacute;a
un modelo &laquo;mejor&raquo; en abstracto: hab&iacute;a un modelo mejor <em>para la m&eacute;trica del reto</em>. Si
alguien valid&oacute; localmente con <code>mean_squared_error</code> por costumbre, su validaci&oacute;n le
dijo que iba ganando mientras el leaderboard le dec&iacute;a lo contrario &mdash; y la validaci&oacute;n no estaba
rota, estaba respondiendo otra pregunta.</div>

<p>La regla que se llevan: <strong>la funci&oacute;n de p&eacute;rdida con la que entrenas tiene que ser la
m&eacute;trica con la que te eval&uacute;an</strong>, o una transformaci&oacute;n mon&oacute;tona de ella. Para RMSLE, eso
significa entrenar sobre <code>log1p(y)</code> y revertir con <code>expm1</code> al final. Son
dos l&iacute;neas de c&oacute;digo y valen 0.12 de RMSLE: m&aacute;s de seis veces la distancia entre el 1&ordm; y
el 13&ordm; del leaderboard (0.018).</p>

<h2 class="brk"><span class="num">5</span>Lecci&oacute;n 2 &mdash; el 18% que no ten&iacute;a pasado</h2>

<p>Las 42 zonas sin historia eran 500 de las 2,715 filas del test. Cualquier estrategia basada en
&laquo;mira el pasado de esta zona&raquo; se queda muda ah&iacute;. El baseline fuerte, que en todo el test marca
0.8456 y es el mejor enfoque sin modelo,
<strong>sube a 0.8737 en las zonas fr&iacute;as</strong>, peor que predecir una constante global, que ah&iacute;
marca 0.8660. Sin historia, la media hist&oacute;rica no existe y el respaldo global no sabe nada de la
zona.</p>

<p>Ah&iacute; es donde <code>substations.csv</code> y <code>consumption.csv</code> dejaban de ser
decoraci&oacute;n. Son las dos &uacute;nicas fuentes de informaci&oacute;n sobre una zona que nunca apareci&oacute; en
<code>train.csv</code>: cu&aacute;ntas subestaciones tiene, de qu&eacute; capacidad, c&oacute;mo est&aacute;n distribuidas en
el espacio, cu&aacute;ntos clientes y cu&aacute;nto consumo. Con eso se puede estimar por analog&iacute;a &mdash; &laquo;esta zona
se parece a aquellas, que sufren tanto&raquo; &mdash; que es lo &uacute;nico disponible cuando no hay serie temporal
que extrapolar. El mismo GBM <em>sin</em> las tablas auxiliares marca 0.8796 en las zonas fr&iacute;as:
tampoco le gana a la constante. Con ellas baja a <strong>0.857</strong>. Con solo 500 filas el n&uacute;mero
es ruidoso (promediando 10 semillas en vez de 3 sale 0.850), pero el orden no cambia.</p>

<p>Medido en todo el test, las auxiliares valen 0.009 de RMSLE (0.8413 &rarr; 0.8325), y
<strong>la mitad de esa mejora sale del 18% de filas sin historia</strong>: por fila, ah&iacute; valen m&aacute;s
de cuatro veces lo que valen en una zona con pasado. Quien trat&oacute; las tablas auxiliares como
opcionales no perdi&oacute; mucho donde hab&iacute;a historia; perdi&oacute; justo donde no hab&iacute;a otra cosa.</p>

<h2 class="brk"><span class="num">6</span>Lo que no vieron: 756 MB para 11 MB de CSV</h2>

<p>Los cinco CSV limpios que recibieron salieron de una base SQLite de <strong>756 MB con 8
tablas y 2.2 millones de registros nominales</strong>. Esto es lo que hab&iacute;a dentro:</p>

<table>
<thead><tr><th>Tabla</th><th class="n">Filas</th><th>Veredicto</th></tr></thead>
<tbody>
<tr class="hl"><td><code>interruption_records</code></td><td class="n">51,006</td><td>El coraz&oacute;n del reto. Panel casi perfecto, 2004&ndash;2025, sin un solo nulo</td></tr>
<tr><td><code>substation_records</code></td><td class="n">135,154</td><td>Usable, con dos columnas 100% nulas</td></tr>
<tr><td><code>consumption_records</code></td><td class="n">1,118,911</td><td>Usable a medias: cuatro columnas 100% nulas</td></tr>
<tr><td><code>coes_data_records</code></td><td class="n">942,564</td><td><strong>Inutilizable.</strong> Escombros de un parseo fallido: el 42% de los registros y casi la mitad de los 756 MB. El campo con los datos est&aacute; vac&iacute;o en las 942,564 filas</td></tr>
<tr><td><code>coes_interruption_events</code></td><td class="n">2,041</td><td>Buena calidad, inservible: muy chica y desalineada temporalmente (2014&ndash;2017)</td></tr>
<tr><td><code>grid_load_records</code></td><td class="n">0</td><td>Vac&iacute;a</td></tr>
<tr><td><code>minem_statistics</code></td><td class="n">0</td><td>Vac&iacute;a</td></tr>
<tr><td><code>dataset_metadata</code></td><td class="n">0</td><td>Vac&iacute;a</td></tr>
</tbody>
<caption>Tres tablas vac&iacute;as pese a estar declaradas en el esquema, y una tabla rota ocupando
casi la mitad del archivo.</caption>
</table>

<p>De 756 MB, lo aprovechable cab&iacute;a en <strong>unos 11 MB de CSV</strong>: los cinco que
recibieron. Es el trabajo que en un reto de dos semanas no les pod&iacute;amos pedir, pero que en un
proyecto real es la mitad del proyecto: auditar tabla por tabla, contar nulos columna por columna, y
aceptar que casi la mitad de lo que descargaste no es data. El atajo m&aacute;s caro de este reto habr&iacute;a sido asumir que un archivo
grande contiene informaci&oacute;n grande.</p>

<h2><span class="num">7</span>Si quieren seguir jugando con esto</h2>

<p>Los tres datasets est&aacute;n en los enlaces de la secci&oacute;n 1 y se pueden descargar sin registro. Con
la fuente real en la mano se abren cosas que el reto anonimizado cerraba a prop&oacute;sito:</p>

<ul>
<li><strong>Los meses vuelven a ser meses.</strong> Con el calendario real se pueden cruzar
temporada de lluvias, fen&oacute;meno de El Ni&ntilde;o y datos de SENAMHI. Una pista: marzo de 2017, el mes
del Ni&ntilde;o Costero, est&aacute; entre los ocho peores del hist&oacute;rico. Cu&aacute;nto del SAIDI es clima es una
pregunta abierta, y el reto les quit&oacute; esa variable de las manos.</li>
<li><strong>Las zonas vuelven a ser lugares.</strong> Con lat/lon reales entran altitud, densidad
poblacional del INEI, ruralidad, y vecindad geogr&aacute;fica real entre sistemas &mdash; que es exactamente
lo que hac&iacute;a falta para las 42 zonas sin pasado.</li>
<li><strong>Las columnas recuperan su nombre.</strong> <code>freq</code> era el SAIFI, la
<em>frecuencia</em> oficial de interrupciones, y <code>target_a</code>, <code>target_b</code> y
<code>target_c</code> eran el SAIDI desglosado por origen de la falla: distribuci&oacute;n, transmisi&oacute;n y
generaci&oacute;n. SAIDI &divide; SAIFI es la duraci&oacute;n promedio por corte, que separa &laquo;muchos cortes
cortos&raquo; de &laquo;un corte largu&iacute;simo&raquo;: dos problemas de red distintos, con soluciones distintas.</li>
<li><strong>Y hay datos hasta febrero de 2025.</strong> El reto cort&oacute; en 2024 para tener respuestas
que reservar. Ustedes ya no tienen esa restricci&oacute;n.</li>
</ul>

<p>Si alguien construye algo con esto &mdash;un dashboard de calidad de suministro, un modelo de
priorizaci&oacute;n de mantenimiento, un an&aacute;lisis de inequidad territorial en el acceso a electricidad&mdash;
comp&aacute;rtanlo en el grupo. Es un problema p&uacute;blico con data p&uacute;blica y nadie lo tiene resuelto.</p>

<h2 style="break-before: page; page-break-before: always; margin-top: 0"><span class="num">8</span>El modelo de referencia, completo</h2>

<p>Para cerrar, la receta exacta del 0.8308, la que ocho participantes superaron. No tiene ning&uacute;n
truco: son 59 features, un <code>HistGradientBoostingRegressor</code> de scikit-learn con
par&aacute;metros casi por defecto, y la transformaci&oacute;n logar&iacute;tmica.</p>

<pre><span class="c"># 1 &middot; Features: estad&iacute;sticos de la historia de cada zona hasta un a&ntilde;o de corte.
#     media, mediana, std, p90, m&aacute;x, % de ceros, media de log1p, n de observaciones,
#     SAIFI medio, y qu&eacute; fracci&oacute;n del SAIDI viene de transmisi&oacute;n vs distribuci&oacute;n
#     (son reg&iacute;menes de falla distintos y persistentes). En tres ventanas: todo, 3 a&ntilde;os
#     y el &uacute;ltimo a&ntilde;o. + media log por mes del a&ntilde;o, por zona&times;mes y por empresa, + tendencia.
# 2 &middot; + el mes, + 13 columnas de substations.csv (n de subestaciones, potencia instalada,
#     media y m&aacute;x, demanda m&aacute;xima, centroide x/y y su dispersi&oacute;n, n de tensiones&hellip;)
#     + 7 de consumption.csv (clientes, kWh, share residencial/industrial, y los ratios
#     por cliente: potencia/cliente, kWh/cliente). Total: 59 features.
# 3 &middot; Train: 11 cortes anuales (features hasta 2012 &rarr; target 2013, &hellip;, 2022 &rarr; 2023).
#     Test: features hasta 2023 &rarr; 2024. Ning&uacute;n lag corto, en ning&uacute;n lado.

from sklearn.ensemble import HistGradientBoostingRegressor
import numpy as np

m = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, min_samples_leaf=40,
                                  l2_regularization=1.0, random_state=seed)
<b>m.fit(X_tr, np.log1p(y_tr))</b>                           <span class="c"># entrenar en escala log</span>
<b>pred = np.clip(np.expm1(m.predict(X_te)), 0, None)</b>    <span class="c"># volver, sin negativos</span>

<span class="c"># Promediado sobre 3 semillas  &rarr;  RMSLE 0.8308 en el split privado.</span></pre>

<p>Las dos l&iacute;neas resaltadas son la diferencia entre 0.8308 y 0.9548. Todo lo dem&aacute;s &mdash;las 59
features, las tablas auxiliares, el <em>ensembling</em> de semillas&mdash; vale menos que eso.</p>

<hr class="rule">
<div class="sig">
<p><strong>Gracias por competir.</strong> Diecis&eacute;is participantes subieron un env&iacute;o v&aacute;lido; trece
superaron el notebook de arranque y ocho superaron el modelo con el que validamos que el reto
tuviera soluci&oacute;n. Para un reto de dos semanas, con una m&eacute;trica poco familiar, un horizonte de
doce meses y un 18% de zonas sin historia, ese es un resultado del que se puede presumir.</p>
<p class="small">Datos: OSINERGMIN, v&iacute;a la Plataforma Nacional de Datos Abiertos del Estado
peruano (datosabiertos.gob.pe), licencia ODC-BY. Los indicadores se reproducen sin alteraci&oacute;n de
sus valores num&eacute;ricos. Este reporte no est&aacute; afiliado a OSINERGMIN ni lo representa.
El leaderboard se muestra anonimizado a prop&oacute;sito; el ranking con nombres est&aacute; publicado en
Kaggle. Scores descargados de la API de Kaggle el 5 de octubre de 2026; las cifras de referencia se
recalcularon al cierre desde los CSV publicados, contra el mismo <code>solution.csv</code>.</p>
</div>

</body></html>
"""

HTML = (HTML.replace("@@CSS@@", CSS)
            .replace("@@CHART_LB@@", chart_leaderboard())
            .replace("@@CHART_RAW@@", chart_hist_raw())
            .replace("@@CHART_LOG@@", chart_hist_log())
            .replace("@@CHART_TREND@@", chart_trend()))

with io.open(OUT, "w", encoding="utf-8") as f:
    f.write(HTML)
print("escrito:", OUT, len(HTML), "bytes")
