"""Experimento 6 - validacion extremo a extremo de los CSV generados.

Pregunta: los archivos que se van a subir a Kaggle producen los scores esperados?

Se calcula todo *solo* desde publico/, como lo haria un participante, y se puntua contra
privado/solution.csv separando Public y Private. Si el baseline fuerte no cae en 0.83-0.86,
algo esta mal en la generacion o en el archivo de solucion (docs/05 §6).

    python experiments/06_validar_entregables.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parents[1] / "kaggle"


def rmsle(y, p):
    return float(np.sqrt(np.mean((np.log1p(y) - np.log1p(np.clip(p, 0, None))) ** 2)))


def main():
    train = pd.read_csv(D / "datos-publicos/train.csv")
    test = pd.read_csv(D / "datos-publicos/test.csv")
    sol = pd.read_csv(D / "privado/solution.csv")
    sub = pd.read_csv(D / "datos-publicos/substations.csv")
    cons = pd.read_csv(D / "datos-publicos/consumption.csv")

    print("estructura")
    print(f"  train  {len(train):>7,} filas  {train.system_id.nunique():>3} sistemas  "
          f"t={train.t.min()}..{train.t.max()}")
    print(f"  test   {len(test):>7,} filas  {test.system_id.nunique():>3} sistemas  "
          f"t={test.t.min()}..{test.t.max()}")
    print(f"  subs   {len(sub):>7,} filas  {sub.system_id.nunique():>3} sistemas")
    print(f"  cons   {len(cons):>7,} filas  {cons.system_id.nunique():>3} sistemas")

    frios = sorted(set(test.system_id) - set(train.system_id))
    m_frio = test.system_id.isin(frios)
    print(f"\ncold-start: {len(frios)} sistemas sin historia, {m_frio.sum()} filas "
          f"({m_frio.mean():.1%} del test)")
    print(f"cobertura del join: substations {test.system_id.isin(sub.system_id).mean():.1%}  "
          f"consumption {test.system_id.isin(cons.system_id).mean():.1%}")

    # identidad de las componentes (solo existe en train)
    d = (train.target - train[["target_a", "target_b", "target_c"]].sum(axis=1)).abs()
    print(f"identidad target = a+b+c: max desviacion {d.max():.2e}")

    # --- baselines calculados solo desde publico/ ---
    ult = train[train.t > train.t.max() - 36]
    logmean = ult.groupby("system_id").target.apply(lambda x: np.log1p(x).mean())
    med = ult.groupby("system_id").target.median()
    glob_med = float(train.target.median())
    glob_log = float(np.log1p(train.target).mean())

    X = test.merge(sol, on="id")
    preds = {
        "mediana global": np.full(len(X), glob_med),
        "mediana del sistema (3 anios)": X.system_id.map(med).fillna(glob_med).values,
        "exp(media de log) 3 anios": np.expm1(
            X.system_id.map(logmean).fillna(glob_log).values),
    }

    print(f"\n{'baseline':<32s} {'TODO':>8s} {'Public':>8s} {'Private':>8s} {'frios':>8s}")
    pub, pri = X.Usage == "Public", X.Usage == "Private"
    cold = X.system_id.isin(frios)
    for nom, p in preds.items():
        print(f"{nom:<32s} {rmsle(X.target, p):8.4f} {rmsle(X.target[pub], p[pub]):8.4f} "
              f"{rmsle(X.target[pri], p[pri]):8.4f} {rmsle(X.target[cold], p[cold]):8.4f}")

    best = rmsle(X.target[pri], preds["exp(media de log) 3 anios"][pri])
    ok = 0.83 <= best <= 0.86
    print(f"\nCriterio docs/05 §6: baseline fuerte en privado dentro de 0.83-0.86  ->  "
          f"{'CUMPLE' if ok else 'REVISAR'} ({best:.4f})")

    print(f"\nreparto Usage: {(X.Usage=='Public').sum()} Public / "
          f"{(X.Usage=='Private').sum()} Private "
          f"({(X.Usage=='Public').mean():.0%}/{(X.Usage=='Private').mean():.0%})")


if __name__ == "__main__":
    main()
