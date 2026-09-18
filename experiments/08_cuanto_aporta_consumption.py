"""Experimento 8 - consumption.csv pesa 19 MB de los 27 del dataset. ¿Los justifica?

Pregunta: el detalle por tarifa y por mes de consumption.csv aporta sobre un resumen
minimo por zona, o estamos entregando 755,460 filas para que el participante recupere
dos numeros?

Se comparan cuatro niveles de detalle, siempre con el mismo GBM y tres semillas:
  sin_consumo  solo interrupciones + subestaciones
  minimo       2 features: clientes y kWh totales de la zona (ultimo periodo)
  medio        + reparto por segmento y consumo por cliente
  completo     + reparto por tarifa (las 60) y variacion temporal

    python experiments/08_cuanto_aporta_consumption.py
"""
import sqlite3

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from common import (load_panel, load_aux, attach_aux, build, feature_names,
                    CONS_FEATS, baseline_logmean, rmsle)

DB = "../data/horalux.db"
CUT, TEST_YEAR = 2023, 2024
TRAIN_CUTS = range(2012, 2023)
SEEDS = range(3)


def niveles():
    con = sqlite3.connect(DB)
    c = pd.read_sql(f"""
        SELECT electrical_system_code AS sis, year_month AS ym,
               tariff_code AS tar, consumption_type AS tipo,
               customer_count AS cli, average_kwh_per_customer AS kwh
        FROM consumption_records
        WHERE year_month<={CUT}12 AND electrical_system_code<>''""", con)
    con.close()
    c["e"] = c.cli * c.kwh.fillna(0)

    ult = c[c.ym == c.ym.max()]
    minimo = ult.groupby("sis").agg(c_cli=("cli", "sum"), c_kwh=("e", "sum")).reset_index()

    seg = (ult.pivot_table(index="sis", columns="tipo", values="cli", aggfunc="sum", fill_value=0)
              .pipe(lambda d: d.div(d.sum(axis=1) + 1, axis=0)))
    seg.columns = [f"seg_{i}" for i in range(seg.shape[1])]
    medio = minimo.merge(seg.reset_index(), on="sis", how="left")
    medio["c_kwh_cli"] = medio.c_kwh / (medio.c_cli + 1)

    tar = (ult.pivot_table(index="sis", columns="tar", values="cli", aggfunc="sum", fill_value=0)
              .pipe(lambda d: d.div(d.sum(axis=1) + 1, axis=0)))
    tar.columns = [f"tar_{i}" for i in range(tar.shape[1])]
    porm = c.groupby(["sis", "ym"]).cli.sum().unstack()
    tend = pd.DataFrame({
        "c_trend": (porm.iloc[:, -1] / (porm.iloc[:, 0] + 1)),
        "c_vol": porm.std(axis=1) / (porm.mean(axis=1) + 1)})
    completo = medio.merge(tar.reset_index(), on="sis", how="left") \
                    .merge(tend.reset_index(), on="sis", how="left")
    return {"minimo": minimo, "medio": medio, "completo": completo}


def correr(tr, va, feats, y):
    p = np.mean([
        np.clip(np.expm1(HistGradientBoostingRegressor(
            max_iter=300, learning_rate=.05, min_samples_leaf=40,
            l2_regularization=1., random_state=s
        ).fit(tr[feats], np.log1p(tr.saidi.values)).predict(va[feats])), 0, None)
        for s in SEEDS], axis=0)
    return rmsle(y, p), p


def main():
    df, (sub, cons) = load_panel(), load_aux()
    N = niveles()

    tr0 = attach_aux(pd.concat([build(df, c, c + 1) for c in TRAIN_CUTS]), sub, cons)
    va0 = attach_aux(build(df, CUT, TEST_YEAR), sub, cons)
    y = va0.saidi.values
    frio = va0.n_all.isna().values           # zonas sin historia
    sin_cons = [f for f in feature_names(tr0) if f not in CONS_FEATS]

    print(f"test {len(va0)} filas, de las cuales {frio.sum()} sin historia\n")
    print(f"{'nivel de detalle':<16} {'feats':>6} {'RMSLE':>8} {'delta':>9} {'en zonas frias':>15}")
    print("-" * 60)
    r, p = correr(tr0, va0, sin_cons, y)
    base, base_frio = r, rmsle(y[frio], p[frio])
    print(f"{'sin consumo':<16} {len(sin_cons):>6} {r:>8.4f} {'-':>9} {base_frio:>15.4f}")

    for nom, tabla in N.items():
        tr = tr0.merge(tabla, on="sis", how="left")
        va = va0.merge(tabla, on="sis", how="left")
        f = sin_cons + [c for c in tabla.columns if c != "sis"]
        r, p = correr(tr, va, f, y)
        print(f"{nom:<16} {len(f)-len(sin_cons):>6} {r:>8.4f} {r-base:>+9.4f} "
              f"{rmsle(y[frio], p[frio]):>15.4f}")

    print("-" * 60)
    print(f"baseline sin modelo: {rmsle(y, baseline_logmean(va0)):.4f}")
    print("\nSi 'minimo' ya captura casi todo, las 755,460 filas del CSV existen para que")
    print("el participante practique el join y la agregacion, no porque la informacion")
    print("extra sea necesaria. Es una decision pedagogica, no estadistica.")


if __name__ == "__main__":
    main()
