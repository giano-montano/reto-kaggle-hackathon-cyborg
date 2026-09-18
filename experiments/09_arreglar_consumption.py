"""Experimento 9 - la dimension CTARIFA que el cargador perdio: ¿importa y como se arregla?

Contexto: el diccionario oficial del dataset de facturacion lista 13 campos. La base
`horalux.db` conservo 12 y dejo fuera CTARIFA (codigo del grupo de tarifas). Por eso solo
el 5.7% de las filas de consumption tiene clave unica: el resto comparte
(sistema, periodo, tarifa, uso) y solo se distinguia por CTARIFA.

Tres preguntas, en orden:
  1. ¿Se pierde informacion al colapsar esas filas? (comparar totales)
  2. ¿Cambia el resultado del modelo? (mismo GBM, tres semillas)
  3. ¿Que trampa crea el archivo actual? (simular un drop_duplicates ingenuo)

    python experiments/09_arreglar_consumption.py
"""
import sqlite3

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from common import (load_panel, load_aux, attach_aux, build, feature_names,
                    CONS_FEATS, rmsle)

DB = "../data/horalux.db"
CUT, TEST_YEAR = 2023, 2024
TRAIN_CUTS = range(2012, 2023)
SEEDS = range(3)


def cargar():
    con = sqlite3.connect(DB)
    c = pd.read_sql(f"""
        SELECT electrical_system_code AS sis, year_month AS ym,
               tariff_code AS tar, consumption_type AS uso,
               customer_count AS cli, average_kwh_per_customer AS kwh
        FROM consumption_records
        WHERE year_month<={CUT}12 AND electrical_system_code<>''""", con)
    con.close()
    c["cli"] = c.cli.fillna(0)
    c["e"] = c.cli * c.kwh.fillna(0)
    return c


def colapsar(c, claves):
    """Suma suministros y recalcula el consumo medio ponderado."""
    g = c.groupby(claves, as_index=False).agg(cli=("cli", "sum"), e=("e", "sum"))
    g["kwh"] = g.e / g.cli.replace(0, np.nan)
    return g


def features(g, claves):
    ult = g[g.ym == g.ym.max()]
    base = ult.groupby("sis").agg(c_cli=("cli", "sum"), c_e=("e", "sum")).reset_index()
    base["c_kwh_cli"] = base.c_e / (base.c_cli + 1)
    if "uso" in claves:
        seg = (ult.pivot_table(index="sis", columns="uso", values="cli",
                               aggfunc="sum", fill_value=0)
                  .pipe(lambda d: d.div(d.sum(axis=1) + 1, axis=0)))
        seg.columns = [f"seg_{i}" for i in range(seg.shape[1])]
        base = base.merge(seg.reset_index(), on="sis", how="left")
    return base


def correr(tr, va, feats, y):
    p = np.mean([
        np.clip(np.expm1(HistGradientBoostingRegressor(
            max_iter=300, learning_rate=.05, min_samples_leaf=40,
            l2_regularization=1., random_state=s
        ).fit(tr[feats], np.log1p(tr.saidi.values)).predict(va[feats])), 0, None)
        for s in SEEDS], axis=0)
    return rmsle(y, p)


def main():
    c = cargar()
    K4 = ["sis", "ym", "tar", "uso"]
    K3 = ["sis", "ym", "uso"]
    K2 = ["sis", "ym"]

    print("=" * 70)
    print("1. ¿SE PIERDE INFORMACION AL COLAPSAR?")
    print("=" * 70)
    print(f"{'grano':<34} {'filas':>10} {'suministros':>14} {'energia':>16}")
    print("-" * 70)
    print(f"{'actual (con filas ambiguas)':<34} {len(c):>10,} {c.cli.sum():>14,.0f} {c.e.sum():>16,.0f}")
    for nom, k in [("colapsado a sis+periodo+tarifa+uso", K4),
                   ("colapsado a sis+periodo+uso", K3),
                   ("colapsado a sis+periodo", K2)]:
        g = colapsar(c, k)
        print(f"{nom:<34} {len(g):>10,} {g.cli.sum():>14,.0f} {g.e.sum():>16,.0f}")
    print("\nLos totales son identicos: colapsar SUMA, no descarta. La unica perdida es")
    print("poder separar filas que ya eran indistinguibles sin CTARIFA.")

    print("\n" + "=" * 70)
    print("2. ¿CAMBIA EL MODELO?")
    print("=" * 70)
    df, (sub, cons) = load_panel(), load_aux()
    tr0 = attach_aux(pd.concat([build(df, cc, cc + 1) for cc in TRAIN_CUTS]), sub, cons)
    va0 = attach_aux(build(df, CUT, TEST_YEAR), sub, cons)
    y = va0.saidi.values
    sin_cons = [f for f in feature_names(tr0) if f not in CONS_FEATS]

    base = correr(tr0, va0, sin_cons, y)
    print(f"{'variante de consumption':<34} {'RMSLE':>8} {'delta':>9}")
    print("-" * 70)
    print(f"{'sin consumption':<34} {base:>8.4f} {'-':>9}")
    for nom, k in [("actual (ambigua)", K4), ("colapsado sis+periodo+tarifa+uso", K4),
                   ("colapsado sis+periodo+uso", K3), ("colapsado sis+periodo", K2)]:
        g = c if nom.startswith("actual") else colapsar(c, k)
        f = features(g, k)
        tr = tr0.merge(f, on="sis", how="left"); va = va0.merge(f, on="sis", how="left")
        cols = sin_cons + [x for x in f.columns if x != "sis"]
        r = correr(tr, va, cols, y)
        print(f"{nom:<34} {r:>8.4f} {r-base:>+9.4f}")

    print("\n" + "=" * 70)
    print("3. LA TRAMPA QUE CREA EL ARCHIVO ACTUAL")
    print("=" * 70)
    ing = c.drop_duplicates(subset=K4)
    print(f"  un participante hace drop_duplicates(['sis','t','tarifa','uso']) porque")
    print(f"  las filas 'parecen' repetidas:")
    print(f"    suministros reales      {c.cli.sum():>14,.0f}")
    print(f"    suministros tras dedup  {ing.cli.sum():>14,.0f}   "
          f"(pierde el {100*(1-ing.cli.sum()/c.cli.sum()):.0f}%)")
    print("\n  No es una trampa pedagogica: castiga un reflejo razonable y no ensena nada.")


if __name__ == "__main__":
    main()
