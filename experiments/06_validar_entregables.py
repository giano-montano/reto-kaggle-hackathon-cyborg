"""Experimento 6 - validacion extremo a extremo de los CSV generados.

Pregunta: los archivos que se van a subir a Kaggle producen los scores esperados?

Se calcula todo *solo* desde publico/, como lo haria un participante, y se puntua contra
privado/solution.csv separando Public y Private. Si el baseline fuerte no cae en 0.83-0.86,
algo esta mal en la generacion o en el archivo de solucion (docs/05 §6).

    python experiments/06_validar_entregables.py
"""
import os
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
    print(f"  train  {len(train):>7,} filas  {train.zone_id.nunique():>3} sistemas  "
          f"t={train.t.min()}..{train.t.max()}")
    print(f"  test   {len(test):>7,} filas  {test.zone_id.nunique():>3} sistemas  "
          f"t={test.t.min()}..{test.t.max()}")
    print(f"  subs   {len(sub):>7,} filas  {sub.zone_id.nunique():>3} sistemas")
    print(f"  cons   {len(cons):>7,} filas  {cons.zone_id.nunique():>3} sistemas")

    frios = sorted(set(test.zone_id) - set(train.zone_id))
    m_frio = test.zone_id.isin(frios)
    print(f"\ncold-start: {len(frios)} sistemas sin historia, {m_frio.sum()} filas "
          f"({m_frio.mean():.1%} del test)")
    print(f"cobertura del join: substations {test.zone_id.isin(sub.zone_id).mean():.1%}  "
          f"consumption {test.zone_id.isin(cons.zone_id).mean():.1%}")

    # identidad de las componentes (solo existe en train)
    d = (train.target - train[["target_a", "target_b", "target_c"]].sum(axis=1)).abs()
    print(f"identidad target = a+b+c: max desviacion {d.max():.2e}")

    # --- baselines calculados solo desde publico/ ---
    ult = train[train.t > train.t.max() - 36]
    logmean = ult.groupby("zone_id").target.apply(lambda x: np.log1p(x).mean())
    med = ult.groupby("zone_id").target.median()
    glob_med = float(train.target.median())
    glob_log = float(np.log1p(train.target).mean())

    X = test.merge(sol, on="id")
    preds = {
        "mediana global": np.full(len(X), glob_med),
        "mediana del sistema (3 anios)": X.zone_id.map(med).fillna(glob_med).values,
        "exp(media de log) 3 anios": np.expm1(
            X.zone_id.map(logmean).fillna(glob_log).values),
    }

    print(f"\n{'baseline':<32s} {'TODO':>8s} {'Public':>8s} {'Private':>8s} {'frios':>8s}")
    pub, pri = X.Usage == "Public", X.Usage == "Private"
    cold = X.zone_id.isin(frios)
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

    alineacion(test, sol)


def alineacion(test, sol):
    """Cada target de solution.csv debe ser el SAIDI real de la fila de test que lleva ese id.

    Es el chequeo que mas importa y el unico que no se puede hacer entre los CSV: hay que
    volver a la base. Si test.csv y solution.csv se generan en corridas distintas, los ids
    siguen cuadrando, los valores siguen siendo los correctos como conjunto, y sin embargo
    cada target queda pegado a la fila equivocada. El reto se rompe entero y nada lo delata.
    Paso una vez: test.csv y solution.csv quedaron desfasados y las 230 zonas estaban mal.
    """
    import json
    import sqlite3

    key = D / "privado/mapping_key.json"
    db = next((p for p in [Path(os.environ["HORALUX_DB"]) if os.environ.get("HORALUX_DB")
                           else None, D.parent / "data" / "horalux.db"] if p and p.exists()), None)
    if not key.exists() or db is None:
        print("\n[alineacion] omitida: falta mapping_key.json o horalux.db")
        return

    k = json.loads(key.read_text(encoding="utf-8"))
    inv_z = {v: a for a, v in k["map_sistema"].items()}
    inv_t = {int(v): int(a) for a, v in k["map_t"].items()}

    con = sqlite3.connect(db)
    real = pd.read_sql("SELECT cod_sist_elec sis, mes ym, saidi FROM interruption_records "
                       "WHERE mes/100=2024", con)
    con.close()
    rm = {(r.sis, r.ym): r.saidi for r in real.itertuples()}

    m = test.merge(sol, on="id")
    m["sis"] = m.zone_id.map(inv_z)
    m["ym"] = m.t.map(inv_t)
    m["db"] = [rm.get((s, y)) for s, y in zip(m.sis, m.ym)]
    falt = int(m.db.isna().sum())
    dif = (m.target - m.db).abs().max() if falt == 0 else float("nan")
    ok = falt == 0 and dif < 1e-3

    print(f"\nalineacion test <-> solution <-> base")
    print(f"  filas verificadas {len(m):,}  sin correspondencia {falt}  "
          f"desviacion maxima {dif:.6f}")
    print(f"  -> {'OK: cada target es el SAIDI real de su zona y su mes' if ok else
                  '*** DESALINEADO: NO PUBLICAR. Regenerar con 05 en una sola corrida ***'}")


if __name__ == "__main__":
    main()
