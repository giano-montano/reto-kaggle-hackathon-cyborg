"""Experimento 11 - ¿los CSV que ven los participantes son los del repo?

La competencia ya está abierta. Antes de tocar nada en Kaggle hay que saber qué hay publicado
de verdad, no lo que se cree que se subió. Los archivos se comparan por contenido (huella de
las filas), no por fecha ni por tamaño.

Uso:
  1. En la página de la competencia, pestaña Data -> Download All. Descomprimir en una carpeta.
  2. python experiments/11_verificar_datos_live.py <carpeta>

Salida: una línea por archivo. OK = idéntico al repo. Cualquier otra cosa hay que leerla
entera antes de decidir, porque re-subir datos con la competencia abierta rompe el trabajo de
quien ya empezó.
"""
import hashlib
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1] / "kaggle/datos-publicos"
ARCHIVOS = ["train.csv", "test.csv", "substations.csv", "consumption.csv",
            "sample_submission.csv"]


def huella(df):
    """Huella del contenido, insensible al orden de las columnas y al formato del CSV."""
    d = df[sorted(df.columns)]
    return hashlib.md5(pd.util.hash_pandas_object(d, index=False).values.tobytes()).hexdigest()[:12]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    live = Path(sys.argv[1])

    problemas = 0
    for nombre in ARCHIVOS:
        f = live / nombre
        if not f.exists():
            print(f"{nombre:24s} FALTA en la descarga")
            problemas += 1
            continue

        a, b = pd.read_csv(REPO / nombre), pd.read_csv(f)
        if list(a.columns) != list(b.columns):
            print(f"{nombre:24s} COLUMNAS DISTINTAS")
            print(f"{'':24s}   repo: {list(a.columns)}")
            print(f"{'':24s}   live: {list(b.columns)}")
            problemas += 1
        elif len(a) != len(b):
            print(f"{nombre:24s} FILAS DISTINTAS  repo {len(a):,} vs live {len(b):,}")
            problemas += 1
        elif huella(a) != huella(b):
            print(f"{nombre:24s} MISMO ESQUELETO, DISTINTO CONTENIDO  {huella(a)} vs {huella(b)}")
            problemas += 1
        else:
            print(f"{nombre:24s} OK  {len(b):>7,} filas  huella={huella(b)}")

    # lo que de verdad decide si el leaderboard puntúa bien
    te = pd.read_csv(live / "test.csv")
    so = pd.read_csv(REPO.parent / "privado/solution.csv")
    if set(te.id) == set(so.id):
        print("\nids de test live == ids de solution: OK")
    else:
        print("\nids de test live != ids de solution: EL LEADERBOARD ESTÁ MAL")
        problemas += 1

    print("\nTodo coincide." if not problemas else f"\n{problemas} problema(s): no toques nada "
          "en Kaggle hasta decidir el arreglo.")


if __name__ == "__main__":
    main()
