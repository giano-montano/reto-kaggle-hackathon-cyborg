"""Experimento 10 - submissions de calibracion para probar la competencia antes de abrirla.

Genera tres archivos que el organizador sube a Kaggle como si fuera un participante mas.
Comparando el score que devuelve Kaggle contra el que se calcula aqui offline se verifica que
el archivo de solucion, los ids y la metrica estan bien configurados.

  submission_perfecta.csv   debe dar EXACTAMENTE 0.00000
  submission_baseline.csv   debe dar ~0.845
  submission_ceros.csv      debe dar ~1.469

Si alguno no coincide, hay algo mal en el montaje y no se debe abrir la competencia.

⚠️ submission_perfecta.csv ES la respuesta. Vive en privado/ y se borra de Kaggle despues de
la prueba: una submission del organizador queda registrada en el leaderboard.

    python experiments/10_submissions_de_prueba.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parents[1] / "kaggle"
OUT = D / "privado/pruebas"


def rmsle(y, p):
    return float(np.sqrt(np.mean((np.log1p(y) - np.log1p(np.clip(p, 0, None))) ** 2)))


def main():
    train = pd.read_csv(D / "datos-publicos/train.csv")
    test = pd.read_csv(D / "datos-publicos/test.csv")
    sol = pd.read_csv(D / "privado/solution.csv")
    OUT.mkdir(parents=True, exist_ok=True)

    # 1) perfecta: los valores reales, en el orden de los ids
    perfecta = sol[["id", "target"]].sort_values("id").reset_index(drop=True)

    # 2) baseline fuerte: exp(media de log) de los ultimos 36 periodos de cada zona.
    #    Se calcula SOLO desde datos-publicos/, como lo haria un participante.
    ult = train[train.t > train.t.max() - 36]
    lm = ult.groupby("zone_id").target.apply(lambda x: np.log1p(x).mean())
    glob = float(np.log1p(train.target).mean())
    baseline = pd.DataFrame({
        "id": test.id,
        "target": np.expm1(test.zone_id.map(lm).fillna(glob).values).round(4),
    }).sort_values("id").reset_index(drop=True)

    # 3) ceros: la plantilla sin tocar
    ceros = pd.DataFrame({"id": sorted(test.id), "target": 0.0})

    esperado = {}
    for nom, df in [("perfecta", perfecta), ("baseline", baseline), ("ceros", ceros)]:
        f = OUT / f"submission_{nom}.csv"
        df.to_csv(f, index=False, float_format="%.4f")
        X = sol.merge(df, on="id", suffixes=("_real", "_pred"))
        esperado[nom] = {
            "todo": rmsle(X.target_real, X.target_pred),
            "pub": rmsle(X[X.Usage == "Public"].target_real, X[X.Usage == "Public"].target_pred),
            "pri": rmsle(X[X.Usage == "Private"].target_real, X[X.Usage == "Private"].target_pred),
        }
        assert len(df) == len(sol) and set(df.id) == set(sol.id), f"{nom}: ids no cuadran"

    print(f"{'archivo':<28} {'todo':>9} {'Public':>9} {'Private':>9}")
    print("-" * 58)
    for nom, v in esperado.items():
        print(f"submission_{nom+'.csv':<17} {v['todo']:>9.5f} {v['pub']:>9.5f} {v['pri']:>9.5f}")

    print(f"\nEl leaderboard PUBLICO de Kaggle debe mostrar la columna 'Public'.")
    print(f"Si subes submission_perfecta.csv y no da 0.00000, el montaje esta mal:")
    print(f"revisa que el archivo de solucion sea el de kaggle/privado/solution.csv y que")
    print(f"la metrica configurada sea RMSLE.")
    print(f"\nGuardados en {OUT}")


if __name__ == "__main__":
    main()
