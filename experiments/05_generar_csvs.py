"""Experimento 5 - generacion de los CSV finales del reto, anonimizados.

Produce los archivos que se suben a Kaggle y los dos que se quedan en privado/.
Implementa la especificacion de docs/04 §4 y usa la seleccion de sistemas ocultos que
produce 04_cold_start_estratificado.py.

    python experiments/05_generar_csvs.py

Salida en kaggle/ dentro del repo:
  datos-publicos/train.csv               panel de interrupciones <=2023, sin la historia de los ocultos
  datos-publicos/test.csv                pares (sistema, mes) de 2024
  datos-publicos/substations.csv         inventario crudo de subestaciones
  datos-publicos/consumption.csv         consumo por sistema/periodo/tarifa/segmento <=2023
  datos-publicos/sample_submission.csv   plantilla
  privado/solution.csv            respuestas + columna Usage (30/70)
  privado/mapping_key.json        mapeos, semillas y lista de ocultos

privado/ NO se sube a Kaggle como dataset. Vive en el repo porque el repo es privado.
"""
import hashlib
import json
import os
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "kaggle"
SEL = Path(__file__).parent / "cold_start_seleccion.json"

# La base pesa 756 MB, asi que vive fuera del repo (data/ esta en .gitignore).
# Orden de busqueda: variable de entorno, data/ del repo, ruta conocida.
DB = next((p for p in [
    Path(os.environ["HORALUX_DB"]) if os.environ.get("HORALUX_DB") else None,
    REPO / "data" / "horalux.db",
    Path(r"C:\Users\danie\Downloads\giano\giano\horalux.db"),
] if p and p.exists()), None)
if DB is None:
    raise SystemExit("No encuentro horalux.db. Ponla en data/ o exporta HORALUX_DB=<ruta>.")

SEED = 20260906
CUT, TEST_YEAR = 2023, 2024
ROT_MES = 7          # desfase del calendario: month=1 no es enero
PUBLIC_FRAC = .30

# sha256 de los 35 sistemas ocultos que generaron los CSV publicados (ver 04)
HUELLA_CONGELADA = "2cd2b642262a"


def main():
    rng = np.random.default_rng(SEED)
    con = sqlite3.connect(DB)

    panel = pd.read_sql("""
        SELECT mes/100 AS anio, mes%100 AS mes_real, mes AS ym,
               codigo_empresa AS emp, cod_sist_elec AS sis,
               saidi, saifi, saidi_gen AS sg, saidi_tra AS st, saidi_dis AS sd
        FROM interruption_records WHERE mes/100 <= 2024""", con)
    subs = pd.read_sql("""
        SELECT cod_sistema AS sis, potencia_instalada AS cap,
               max_demanda_sp AS d_sp, max_demanda_ap AS d_ap,
               tension_primaria AS tension, propiedad AS prop,
               latitud AS lat, longitud AS lon
        FROM substation_records WHERE cod_sistema IS NOT NULL AND cod_sistema <> ''""", con)
    # El diccionario oficial del dataset de facturacion tiene 13 campos; horalux.db dejo
    # fuera CTARIFA (codigo del grupo de tarifas). Sin esa columna, las filas que comparten
    # (sistema, periodo, tarifa, uso) son indistinguibles entre si: solo el 5.7% tenia clave
    # unica. Se colapsan sumando suministros y reponderando el consumo medio, que es lo que
    # cualquier agregacion habria hecho de todos modos. Verificado en el experimento 09:
    # los totales no cambian y el modelo tampoco (0.8154 en ambos casos).
    cons = pd.read_sql(f"""
        SELECT electrical_system_code AS sis, year_month AS ym,
               tariff_code AS tarifa, consumption_type AS tipo,
               SUM(COALESCE(customer_count, 0)) AS clientes,
               SUM(COALESCE(customer_count, 0) * COALESCE(average_kwh_per_customer, 0)) AS energia
        FROM consumption_records
        WHERE year_month <= {CUT}12 AND electrical_system_code IS NOT NULL
          AND electrical_system_code <> ''
        GROUP BY 1, 2, 3, 4""", con)
    cons["kwh_cli"] = cons.energia / cons.clientes.replace(0, np.nan)
    con.close()

    ocultos = set(json.loads(SEL.read_text(encoding="utf-8"))["sistemas_ocultos"])

    # 04 no reproduce bit a bit entre entornos: una corrida nueva da otro conjunto de ocultos.
    # Los CSV que ya estan publicados salieron de ESTA seleccion; si cambia, train.csv deja de
    # corresponder con el solution.csv subido a Kaggle y el reto queda roto en silencio.
    huella = hashlib.sha256("|".join(sorted(ocultos)).encode()).hexdigest()[:12]
    if huella != HUELLA_CONGELADA:
        raise SystemExit("\n".join([
            "",
            "La seleccion de sistemas ocultos NO es la que genero los CSV publicados.",
            f"  esperada {HUELLA_CONGELADA}",
            f"  obtenida {huella}  ({len(ocultos)} sistemas)",
            "Restaura experiments/cold_start_seleccion.json desde git antes de continuar.",
            "Si de verdad quieres rehacer el reto desde cero, actualiza HUELLA_CONGELADA y ten",
            "presente que hay que volver a subir test.csv, train.csv y solution.csv a Kaggle.",
        ]))

    # --- mapeos de identidad: aleatorios, no ordenados por el codigo original ---
    sis_all = sorted(set(panel.sis) | set(subs.sis) | set(cons.sis))
    emp_all = sorted(panel.emp.unique())
    M_sis = dict(zip(sis_all, [f"SYS_{i:03d}" for i in rng.permutation(len(sis_all)) + 1]))
    M_emp = dict(zip(emp_all, [f"EMP_{i:02d}" for i in rng.permutation(len(emp_all)) + 1]))

    # --- tiempo: indice relativo + mes rotado ---
    ym_all = sorted(panel.ym.unique())
    M_t = {ym: i + 1 for i, ym in enumerate(ym_all)}
    rot = lambda m: (m - 1 + ROT_MES) % 12 + 1

    # --- coordenadas: centrar, rotar y escalar (docs/04 §4.3) ---
    theta, escala = rng.uniform(0, 2 * np.pi), rng.uniform(0.8, 1.25)
    lat0, lon0 = subs.lat.mean(), subs.lon.mean()
    a = subs.lat - lat0
    b = (subs.lon - lon0) * np.cos(np.radians(lat0))
    subs["x"] = escala * (a * np.cos(theta) - b * np.sin(theta)) * 110.57
    subs["y"] = escala * (a * np.sin(theta) + b * np.cos(theta)) * 110.57

    # --- categorias barajadas, sin termino delator ---
    tens = sorted(subs.tension.dropna().unique())
    M_tens = dict(zip(rng.permutation(tens), [f"V{c}" for c in "ABCDEF"[:len(tens)]]))
    M_prop = {"Distribuidora": "A", "Tercero": "B"}
    tipos = sorted(cons.tipo.dropna().unique())
    M_tipo = dict(zip(rng.permutation(tipos), [f"S{c}" for c in "ABCD"[:len(tipos)]]))
    tarifas = sorted(cons.tarifa.dropna().astype(str).unique())
    M_tar = dict(zip(rng.permutation(tarifas), [f"T{i:02d}" for i in range(1, len(tarifas) + 1)]))

    # --- orden de las componentes de causa, barajado ---
    orden = list(rng.permutation(["sg", "st", "sd"]))

    (OUT / "datos-publicos").mkdir(parents=True, exist_ok=True)
    (OUT / "privado").mkdir(parents=True, exist_ok=True)

    def comun(d):
        return pd.DataFrame({
            "zone_id": d.sis.map(M_sis), "company_id": d.emp.map(M_emp),
            "t": d.ym.map(M_t), "month": d.mes_real.map(rot)})

    # --- train: historia <=2023 menos la de los sistemas ocultos ---
    tr_src = panel[(panel.anio <= CUT) & ~panel.sis.isin(ocultos)]
    train = comun(tr_src).assign(
        target=tr_src.saidi.values, freq=tr_src.saifi.values,
        target_a=tr_src[orden[0]].values, target_b=tr_src[orden[1]].values,
        target_c=tr_src[orden[2]].values)
    train = train.sort_values(["zone_id", "t"]).reset_index(drop=True)
    train.to_csv(OUT / "datos-publicos/train.csv", index=False, float_format="%.4f")

    # --- test / solution / sample_submission ---
    # Se baraja ANTES de numerar: si los id se asignan sobre el orden (sis, ym), el propio
    # orden de los id reconstruye el ranking alfabetico de los codigos de sistema originales
    # (min(id) por sistema), que es justo lo que docs/04 §4.1 pide no filtrar.
    # Generador aparte para no alterar el flujo de `rng` ni el resto de los archivos.
    te_src = (panel[panel.anio == TEST_YEAR]
              .sample(frac=1, random_state=np.random.default_rng(SEED + 1))
              .reset_index(drop=True))
    test = comun(te_src)
    test.insert(0, "id", np.arange(1, len(test) + 1))
    test = test.sample(frac=1, random_state=SEED).reset_index(drop=True)
    test.to_csv(OUT / "datos-publicos/test.csv", index=False)

    usage = np.where(rng.random(len(te_src)) < PUBLIC_FRAC, "Public", "Private")
    sol = pd.DataFrame({"id": np.arange(1, len(te_src) + 1),
                        "target": te_src.saidi.values, "Usage": usage})
    sol.to_csv(OUT / "privado/solution.csv", index=False, float_format="%.4f")
    sol[["id"]].assign(target=0.0).to_csv(OUT / "datos-publicos/sample_submission.csv", index=False)

    # --- auxiliares sin agregar a nivel zona: subirlas es parte del ejercicio ---
    pd.DataFrame({
        "zone_id": subs.sis.map(M_sis), "capacity": subs.cap,
        "demand_sp": subs.d_sp, "demand_ap": subs.d_ap,
        "voltage_class": subs.tension.map(M_tens), "ownership": subs.prop.map(M_prop),
        "x": subs.x.round(3), "y": subs.y.round(3),
    }).sort_values("zone_id").to_csv(OUT / "datos-publicos/substations.csv", index=False,
                                       float_format="%.6g")

    pd.DataFrame({
        "zone_id": cons.sis.map(M_sis), "t": cons.ym.map(M_t),
        "tariff": cons.tarifa.astype(str).map(M_tar), "segment": cons.tipo.map(M_tipo),
        "customers": cons.clientes, "kwh_per_customer": cons.kwh_cli.round(2),
    }).sort_values(["zone_id", "t"]).to_csv(OUT / "datos-publicos/consumption.csv", index=False,
                                              float_format="%.6g")

    # --- llave privada ---
    (OUT / "privado/mapping_key.json").write_text(json.dumps({
        "_aviso": "SECRETO. Necesario para auditar al top 3. No subir a Kaggle. Mantener el repo privado.",
        "seed": SEED, "rotacion_mes": ROT_MES,
        "coords": {"theta": theta, "escala": escala, "lat0": lat0, "lon0": lon0},
        "orden_componentes": {"target_a": orden[0], "target_b": orden[1], "target_c": orden[2]},
        "sistemas_ocultos_originales": sorted(ocultos),
        "sistemas_ocultos_publicados": sorted(M_sis[s] for s in ocultos),
        "reserva_no_publicada": "2025-01 y 2025-02",
        "map_sistema": M_sis, "map_empresa": M_emp,
        "map_t": {str(k): v for k, v in M_t.items()},
        "map_tension": M_tens, "map_tarifa": M_tar, "map_segmento": M_tipo,
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"train.csv             {len(train):>7,} filas  ({train.zone_id.nunique()} sistemas)")
    print(f"test.csv              {len(test):>7,} filas  ({test.zone_id.nunique()} sistemas)")
    print(f"substations.csv       {len(subs):>7,} filas")
    print(f"consumption.csv       {len(cons):>7,} filas")
    print(f"solution.csv          {len(sol):>7,} filas  "
          f"({(usage == 'Public').sum()} Public / {(usage == 'Private').sum()} Private)")
    frios = set(test.zone_id) - set(train.zone_id)
    print(f"\nsistemas ocultos a proposito: {len(ocultos)}  |  "
          f"sin historia en train: {len(frios)} sistemas, "
          f"{test.zone_id.isin(frios).sum()} filas de test "
          f"({test.zone_id.isin(frios).mean():.1%})")
    print(f"salida: {OUT}")


if __name__ == "__main__":
    main()
