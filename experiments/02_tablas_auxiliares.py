"""Experimento 2 — ¿aportan algo las tablas auxiliares?

Pregunta: si entregamos subestaciones y consumo además del panel, ¿mejora el modelo?
Y sobre todo: ¿mejora igual en todos lados, o solo donde no hay historia?

La respuesta define si esas tablas son parte del reto o adorno.

    python experiments/02_tablas_auxiliares.py
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from common import (load_panel, load_aux, attach_aux, build, feature_names,
                    baseline_logmean, rmsle)

CUT, TEST_YEAR = 2023, 2024
TRAIN_CUTS = range(2012, 2023)


def main():
    df = load_panel()
    sub, cons = load_aux()
    tr = attach_aux(pd.concat([build(df, c, c + 1) for c in TRAIN_CUTS]), sub, cons)
    va = attach_aux(build(df, CUT, TEST_YEAR), sub, cons)

    y = va.saidi.values
    cold = va.mean_all.isna().values      # sistemas sin historia previa
    print(f"test={len(y)} filas, de las cuales {cold.sum()} son de sistemas sin historia\n")

    def gbm(feats, seeds=3):
        return np.mean([
            np.clip(np.expm1(HistGradientBoostingRegressor(
                max_iter=300, learning_rate=.05, min_samples_leaf=40,
                l2_regularization=1., random_state=s
            ).fit(tr[feats], np.log1p(tr.saidi.values)).predict(va[feats])), 0, None)
            for s in range(seeds)], axis=0)

    configs = [
        ("solo interrupciones", feature_names(tr, include_sub=False, include_cons=False)),
        ("+ subestaciones",     feature_names(tr, include_sub=True,  include_cons=False)),
        ("+ consumo",           feature_names(tr, include_sub=False, include_cons=True)),
        ("+ ambas",             feature_names(tr, include_sub=True,  include_cons=True)),
    ]

    print(f"{'configuracion':24s} {'global':>8s} {'con hist.':>10s} {'SIN hist.':>10s}")
    print("-" * 56)
    b = baseline_logmean(va)
    print(f"{'baseline (sin modelo)':24s} {rmsle(y, b):8.4f} "
          f"{rmsle(y[~cold], b[~cold]):10.4f} {rmsle(y[cold], b[cold]):10.4f}")
    for name, feats in configs:
        p = gbm(feats)
        print(f"{name:24s} {rmsle(y, p):8.4f} "
              f"{rmsle(y[~cold], p[~cold]):10.4f} {rmsle(y[cold], p[cold]):10.4f}")

    print(f"\nCUIDADO: la columna 'SIN hist.' se calcula sobre solo {cold.sum()} filas.")
    print("A ese tamano las diferencias entre configuraciones NO son fiables; lo unico")
    print("solido es la brecha grande contra el baseline. Ver 03_cold_start.py, que")
    print("agranda ese subconjunto a proposito para poder medirlo bien.")


if __name__ == "__main__":
    main()
