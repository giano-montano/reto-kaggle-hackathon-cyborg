"""Experimento 7 - las columnas que descartamos, ¿aportaban algo?

Pregunta: de todo lo que se dejo fuera de los CSV publicados, hay algo que mejore la
prediccion y que por tanto deberiamos entregar (enmascarado)?

Se prueba bloque por bloque contra el mismo GBM del experimento 1, con tres semillas,
porque una sola no es evidencia (docs/03 §7, correccion 4).

Candidatos, todos con 0% de nulos en la fuente:
  saifi_dec   descomposicion de SAIFI por causa (publicamos la de SAIDI, no la de SAIFI)
  tension_sec tension secundaria de las subestaciones (7 valores)
  grupo       company_group: PRIVADAS / PUBLICAS / MUNICIPAL
  tarifa_niv  nivel de tension de la tarifa (BT / MT / AT) derivado de tariff_description
  tarifa_ord  tramo de consumo ordinal ("De 1 a 30 kW.h" < "De 31 a 100" < ...)

No se prueban las que son 100% NULL (max_demanda_total, factor_carga, department,
province, district, kwh_consumed, billing_amount, average_billing_per_customer) ni las
constantes (fecha_corte, source): no hay nada que medir.

    python experiments/07_columnas_descartadas.py
"""
import re
import sqlite3

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from common import (load_panel, load_aux, attach_aux, build, feature_names,
                    baseline_logmean, rmsle)

DB = "../data/horalux.db"
CUT, TEST_YEAR = 2023, 2024
TRAIN_CUTS = range(2012, 2023)
SEEDS = range(3)

ORDEN = ["De 1 a 30", "De 31 a 100", "De 101 a 140", "De 101 a 150", "De 141 a 150",
         "De 151 a 300", "De 301 a 500", "De 501 a 750", "De 751 a 1000", "Exceso de 1000"]


def candidatos():
    con = sqlite3.connect(DB)

    # --- SAIFI descompuesto, agregado por sistema sobre la historia ---
    sf = pd.read_sql(f"""
        SELECT cod_sist_elec AS sis,
               SUM(saifi_tra)/(SUM(saifi)+.01) AS sf_tra,
               SUM(saifi_dis)/(SUM(saifi)+.01) AS sf_dis,
               SUM(saifi_gen)/(SUM(saifi)+.01) AS sf_gen
        FROM interruption_records WHERE mes/100<={CUT} GROUP BY 1""", con)

    # --- tension secundaria: reparto por sistema ---
    ts = pd.read_sql("""
        SELECT cod_sistema AS sis, tension_secundaria AS v, COUNT(*) n
        FROM substation_records WHERE cod_sistema<>'' GROUP BY 1,2""", con)
    ts = (ts.pivot_table(index="sis", columns="v", values="n", fill_value=0)
            .pipe(lambda d: d.div(d.sum(axis=1), axis=0)))
    ts.columns = [f"ts_{i}" for i in range(ts.shape[1])]
    ts = ts.reset_index()

    # --- company_group ---
    gr = pd.read_sql("""
        SELECT electrical_system_code AS sis, company_group AS g, SUM(customer_count) c
        FROM consumption_records WHERE electrical_system_code<>'' GROUP BY 1,2""", con)
    gr = gr.sort_values("c").drop_duplicates("sis", keep="last")[["sis", "g"]]
    gr["grupo"] = gr.g.astype("category").cat.codes
    gr = gr[["sis", "grupo"]]

    # --- tarifa: nivel de tension y tramo ordinal ---
    tf = pd.read_sql(f"""
        SELECT electrical_system_code AS sis, tariff_description AS d,
               SUM(customer_count) c
        FROM consumption_records
        WHERE year_month<={CUT}12 AND electrical_system_code<>'' GROUP BY 1,2""", con)
    con.close()

    def nivel(d):
        if re.search(r"\bAT\b", d): return 2
        if re.search(r"\bMT\b", d): return 1
        return 0
    tf["niv"] = tf.d.map(nivel)
    tf["ord"] = tf.d.map(lambda d: next((i for i, o in enumerate(ORDEN) if d.startswith(o)), np.nan))

    tot = tf.groupby("sis").c.sum()
    niv = (tf.assign(w=tf.niv * tf.c).groupby("sis").w.sum() / tot).rename("tarifa_niv")
    mt = (tf[tf.niv > 0].groupby("sis").c.sum() / tot).fillna(0).rename("tarifa_mt_share")
    orden = (tf.dropna(subset=["ord"]).assign(w=lambda d: d["ord"] * d.c)
               .groupby("sis").w.sum() / tf.dropna(subset=["ord"]).groupby("sis").c.sum()
             ).rename("tarifa_ord")

    return {"saifi_dec": sf, "tension_sec": ts, "grupo": gr,
            "tarifa_niv": pd.concat([niv, mt], axis=1).reset_index(),
            "tarifa_ord": orden.reset_index()}


def correr(tr, va, feats, y):
    p = np.mean([
        np.clip(np.expm1(HistGradientBoostingRegressor(
            max_iter=300, learning_rate=.05, min_samples_leaf=40,
            l2_regularization=1., random_state=s
        ).fit(tr[feats], np.log1p(tr.saidi.values)).predict(va[feats])), 0, None)
        for s in SEEDS], axis=0)
    return rmsle(y, p)


def main():
    df, (sub, cons) = load_panel(), load_aux()
    cand = candidatos()

    tr0 = attach_aux(pd.concat([build(df, c, c + 1) for c in TRAIN_CUTS]), sub, cons)
    va0 = attach_aux(build(df, CUT, TEST_YEAR), sub, cons)
    y = va0.saidi.values
    base_feats = feature_names(tr0)

    print(f"base: {len(base_feats)} features, test {len(va0)} filas, "
          f"{len(SEEDS)} semillas promediadas\n")
    base = correr(tr0, va0, base_feats, y)
    print(f"{'bloque anadido':<28} {'features':>9} {'RMSLE':>8} {'delta':>9}")
    print("-" * 58)
    print(f"{'(solo las publicadas)':<28} {len(base_feats):>9} {base:>8.4f} {'-':>9}")

    res = {}
    for nom, tabla in cand.items():
        tr = tr0.merge(tabla, on="sis", how="left")
        va = va0.merge(tabla, on="sis", how="left")
        nuevas = [c for c in tabla.columns if c != "sis"]
        f = base_feats + nuevas
        r = correr(tr, va, f, y)
        res[nom] = r - base
        print(f"{nom:<28} {len(nuevas):>9} {r:>8.4f} {r-base:>+9.4f}")

    tr, va = tr0.copy(), va0.copy()
    todas = []
    for tabla in cand.values():
        tr = tr.merge(tabla, on="sis", how="left")
        va = va.merge(tabla, on="sis", how="left")
        todas += [c for c in tabla.columns if c != "sis"]
    r = correr(tr, va, base_feats + todas, y)
    print("-" * 58)
    print(f"{'TODAS juntas':<28} {len(todas):>9} {r:>8.4f} {r-base:>+9.4f}")

    print(f"\nbaseline sin modelo: {rmsle(y, baseline_logmean(va0)):.4f}")
    print("\nDelta negativo = mejora. Como referencia, la distancia entre el baseline")
    print("fuerte y el modelo bien hecho es ~0.013: un bloque que mueva menos de 0.002")
    print("no justifica ampliar el dataset ni la superficie de anonimizacion.")


if __name__ == "__main__":
    main()
