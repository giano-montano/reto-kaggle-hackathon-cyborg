"""Experimento 3 — calibración del cold-start (la decisión de diseño más delicada).

Pregunta: si escondemos deliberadamente la historia de algunos sistemas, ¿el reto discrimina
mejor entre un equipo que trabaja y uno que no, o simplemente se vuelve una lotería?

Se mide con dos cifras:
  - ventaja = RMSLE(baseline) - RMSLE(GBM). Cuánto separa el reto al que modela bien.
  - sigma   = desviación de esa ventaja al re-muestrear el 70% privado (bootstrap).
    Es el ruido del leaderboard.
La razón ventaja/sigma dice si el podio lo decide el trabajo o el azar.

Se corren varias semillas porque *qué* sistemas se esconden importa tanto como *cuántos*.

    python experiments/03_cold_start.py
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from common import (load_panel, load_aux, attach_aux, build, feature_names,
                    baseline_logmean, rmsle)

CUT, TEST_YEAR = 2023, 2024
TRAIN_CUTS = range(2012, 2023)
LEVELS = [0.0, 0.10, 0.15, 0.20, 0.30]
SEEDS = [7, 13, 29]
N_BOOT = 200
PRIVATE_FRAC = .70


def run(df, sub, cons, frac_hidden, seed):
    rng = np.random.default_rng(seed)
    systems_2024 = sorted(df[df.anio == TEST_YEAR].sis.unique())
    n_hide = int(len(systems_2024) * frac_hidden)
    hidden = set(rng.choice(systems_2024, n_hide, replace=False)) if n_hide else set()

    # borrar TODA la historia de los sistemas ocultos: aparecen en test, no en train
    d = df[~(df.sis.isin(hidden) & (df.anio <= CUT))]

    tr = attach_aux(pd.concat([build(d, c, c + 1) for c in TRAIN_CUTS]), sub, cons)
    va = attach_aux(build(d, CUT, TEST_YEAR), sub, cons)
    feats = feature_names(tr)
    y = va.saidi.values
    cold = va.sis.isin(hidden).values

    p = np.mean([
        np.clip(np.expm1(HistGradientBoostingRegressor(
            max_iter=300, learning_rate=.05, min_samples_leaf=40,
            l2_regularization=1., random_state=s
        ).fit(tr[feats], np.log1p(tr.saidi.values)).predict(va[feats])), 0, None)
        for s in range(2)], axis=0)
    b = baseline_logmean(va)

    boot = np.random.default_rng(0)
    diffs = []
    for _ in range(N_BOOT):
        i = boot.choice(len(y), int(len(y) * PRIVATE_FRAC), replace=False)
        diffs.append(rmsle(y[i], b[i]) - rmsle(y[i], p[i]))
    diffs = np.array(diffs)

    print(f"  oculto={frac_hidden:.0%} seed={seed:<3d} ({len(hidden):>2d} sist, {cold.sum():>3d} filas)  "
          f"baseline={rmsle(y, b):.4f}  GBM={rmsle(y, p):.4f}  "
          f"ventaja={diffs.mean():+.4f}+/-{diffs.std():.4f}"
          + (f"  | OCULTOS base={rmsle(y[cold], b[cold]):.4f} GBM={rmsle(y[cold], p[cold]):.4f}"
             if cold.sum() else ""), flush=True)
    return rmsle(y, b), rmsle(y, p), diffs.mean(), diffs.std()


def main():
    df, (sub, cons) = load_panel(), load_aux()
    results = {}
    for frac in LEVELS:
        seeds = SEEDS if frac > 0 else SEEDS[:1]   # con 0% la semilla es irrelevante
        results[frac] = [run(df, sub, cons, frac, s) for s in seeds]

    print("\n===== RESUMEN (promedio entre semillas) =====")
    print(f"{'oculto':>7s} {'baseline':>9s} {'GBM':>8s} {'ventaja':>9s} "
          f"{'rango entre semillas':>22s} {'sigma':>7s} {'señal/ruido':>12s}")
    for frac, v in results.items():
        a = np.array(v)
        adv, sig = a[:, 2].mean(), a[:, 3].mean()
        rng_s = f"{a[:, 2].min():+.4f}..{a[:, 2].max():+.4f}" if len(v) > 1 else "-"
        print(f"{frac:>6.0%} {a[:, 0].mean():9.4f} {a[:, 1].mean():8.4f} {adv:+9.4f} "
              f"{rng_s:>22s} {sig:7.4f} {adv / sig:12.1f}")

    print("\nLectura: cualquier nivel > 0 discrimina mejor que 0%. Pero el rango entre")
    print("semillas es del mismo orden que las diferencias entre niveles, asi que NO se")
    print("puede afirmar que un nivel concreto sea el optimo. Ver docs/03 seccion 5.")


if __name__ == "__main__":
    main()
