"""Experimento 1 — la escalera de baselines.

Pregunta: entre "no hacer nada" y "un modelo bien hecho", ¿cuánto espacio hay?
Si la respuesta fuera "nada", el reto no sirve.

Escenario: entrenar con <= 2023, predecir los 12 meses de 2024 (2,715 filas).
Sin cold-start artificial: solo el 3% natural del panel.

    python experiments/01_baselines.py
"""
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor

from common import (load_panel, load_aux, attach_aux, build, feature_names,
                    baseline_logmean, baseline_median, rmsle, rmse)

CUT, TEST_YEAR = 2023, 2024
TRAIN_CUTS = range(2012, 2023)   # cada corte aporta un anio de entrenamiento


def main():
    df = load_panel()
    sub, cons = load_aux()

    tr = attach_aux(__import__("pandas").concat([build(df, c, c + 1) for c in TRAIN_CUTS]), sub, cons)
    va = attach_aux(build(df, CUT, TEST_YEAR), sub, cons)
    feats = feature_names(tr)
    y = va.saidi.values

    print(f"train={len(tr)}  test={len(va)}  features={len(feats)}")
    print(f"sistemas sin historia en test: {va.mean_all.isna().sum()} filas\n")

    rows = []

    # --- baselines sin modelo ---
    rows.append(("mediana global", np.full(len(va), np.median(tr.saidi))))
    rows.append(("mediana del sistema (3 anios)", baseline_median(va)))
    rows.append(("exp(media de log) 3 anios", baseline_logmean(va)))

    # --- modelos ---
    def gbm(target="log", seeds=3):
        preds = []
        for s in range(seeds):
            m = HistGradientBoostingRegressor(max_iter=300, learning_rate=.05,
                                              min_samples_leaf=40, l2_regularization=1.,
                                              random_state=s)
            ytr = tr.saidi.values if target == "raw" else np.log1p(tr.saidi.values)
            p = m.fit(tr[feats], ytr).predict(va[feats])
            preds.append(np.clip(p if target == "raw" else np.expm1(p), 0, None))
        return np.mean(preds, axis=0)

    rows.append(("GBM sobre SAIDI crudo  <-- LA TRAMPA", gbm("raw")))
    rows.append(("GBM sobre log1p(SAIDI)", gbm("log")))

    print(f"{'enfoque':40s} {'RMSLE':>8s} {'RMSE':>8s}")
    print("-" * 58)
    for name, p in rows:
        print(f"{name:40s} {rmsle(y, p):8.4f} {rmse(y, p):8.2f}")

    print("\nLectura: el GBM crudo empata con predecir una constante (~0.92 los dos), pese a")
    print("59 features y 300 iteraciones. El MISMO modelo sobre log1p saca ~0.82.")
    print("Optimizar L2 sobre un target de cola pesada no optimiza RMSLE. Esa es la leccion.")
    print("\nOjo con la columna RMSE: el GBM crudo es el MEJOR en RMSE y de los peores en")
    print("RMSLE. Las dos metricas ordenan al reves; por eso la eleccion de metrica manda.")


if __name__ == "__main__":
    main()
