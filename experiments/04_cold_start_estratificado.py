"""Experimento 4 - seleccion estratificada de los sistemas ocultos (cierra el bloqueante de docs/03 §5).

Pregunta: cual es el conjunto concreto de sistemas a ocultar, y cumple el criterio de
aceptacion (ventaja en +0.018 .. +0.025)?

El experimento 3 dejo dos conclusiones:
  - esconder historia mejora la discriminacion en cualquier nivel entre 10% y 30%
  - importa mas *cuales* sistemas se esconden que *cuantos*, porque la dispersion entre
    semillas a un mismo nivel es mayor que las diferencias entre niveles

De ahi que sortear al azar sea la peor opcion: se estaria dejando al azar justamente la
variable que mas mueve el resultado. Aqui se elige de forma estratificada y se verifica
esa seleccion concreta, que es lo que pedia docs/03 §5.

Estratificacion en dos ejes cruzados, sobre los sistemas que SI tienen historia:
  - nivel de SAIDI historico (tercil): esconder solo sistemas tranquilos o solo
    problematicos daria un cold-start no representativo
  - tamanio, medido por clientes (tercil): un sistema de 200 clientes y uno de 300 mil
    no se predicen por analogia de la misma manera

Ademas se limita a un tercio como maximo de los sistemas de cada empresa, para no dejar a
ninguna empresa sin ninguna referencia propia en el train.

    python experiments/04_cold_start_estratificado.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from common import (load_panel, load_aux, attach_aux, build, feature_names,
                    baseline_logmean, rmsle)

CUT, TEST_YEAR = 2023, 2024
TRAIN_CUTS = range(2012, 2023)
N_BOOT = 200
PRIVATE_FRAC = .70
SEED = 11
N_HIDE = 34
ACCEPT = (0.018, 0.025)


def elegir(df, cons, n_hide, seed):
    """Selecciona n_hide sistemas de forma estratificada por nivel de SAIDI y tamanio."""
    rng = np.random.default_rng(seed)
    sis_2024 = set(df[df.anio == TEST_YEAR].sis)
    con_hist = sorted(sis_2024 & set(df[df.anio <= CUT].sis))

    h = df[(df.anio <= CUT) & (df.anio >= CUT - 2) & df.sis.isin(con_hist)]
    nivel = h.groupby("sis").saidi.apply(lambda x: np.log1p(x).mean())
    emp = df[df.anio == TEST_YEAR].groupby("sis").emp.first()
    tam = cons.set_index("sis").clientes.reindex(con_hist)

    P = pd.DataFrame({"nivel": nivel, "tam": tam, "emp": emp}).loc[con_hist]
    P["tam"] = P.tam.fillna(P.tam.median())
    P["q_nivel"] = pd.qcut(P.nivel, 3, labels=["bajo", "medio", "alto"])
    P["q_tam"] = pd.qcut(P.tam, 3, labels=["chico", "mediano", "grande"])

    # cuota por empresa: como maximo un tercio de sus sistemas
    tope = (P.groupby("emp").size() / 3).apply(np.floor).clip(lower=1).astype(int).to_dict()
    usados = {e: 0 for e in tope}

    # reparto proporcional entre las 9 celdas del cruce, por mayor resto.
    # Con .round() por celda la suma no era n_hide (para n_hide=34 daba 36): el numero de
    # sistemas ocultos no era el pedido, y dependia de como cayeran los redondeos.
    celdas = P.groupby(["q_nivel", "q_tam"], observed=True).size()
    exacto = celdas / celdas.sum() * n_hide
    cuota = np.floor(exacto).astype(int)
    resto = (exacto - cuota).sort_values(ascending=False)
    for k in resto.index[:n_hide - int(cuota.sum())]:
        cuota[k] += 1

    elegidos = []
    for (qn, qt), k in cuota.items():
        cand = P[(P.q_nivel == qn) & (P.q_tam == qt)]
        for s in rng.permutation(cand.index.values):
            if k <= 0:
                break
            e = P.emp[s]
            if usados[e] >= tope[e]:
                continue
            elegidos.append(s)
            usados[e] += 1
            k -= 1

    # completar si alguna celda se quedo corta por el tope de empresa
    for s in rng.permutation(P.index.values):
        if len(elegidos) >= n_hide:
            break
        e = P.emp[s]
        if s not in elegidos and usados[e] < tope[e]:
            elegidos.append(s)
            usados[e] += 1

    return sorted(elegidos), P


def evaluar(df, sub, cons, ocultos, etiqueta):
    d = df[~(df.sis.isin(ocultos) & (df.anio <= CUT))]
    tr = attach_aux(pd.concat([build(d, c, c + 1) for c in TRAIN_CUTS]), sub, cons)
    va = attach_aux(build(d, CUT, TEST_YEAR), sub, cons)
    feats = feature_names(tr)
    y = va.saidi.values
    frio = (~va.sis.isin(df[df.anio <= CUT].sis) | va.sis.isin(ocultos)).values

    p = np.mean([
        np.clip(np.expm1(HistGradientBoostingRegressor(
            max_iter=300, learning_rate=.05, min_samples_leaf=40,
            l2_regularization=1., random_state=s
        ).fit(tr[feats], np.log1p(tr.saidi.values)).predict(va[feats])), 0, None)
        for s in range(2)], axis=0)
    b = baseline_logmean(va)

    # Bootstrap CON reemplazo. Submuestrear el 70% *sin* reemplazo no es un bootstrap:
    # estima la varianza de un subconjunto de una poblacion finita y la subestima en ~1.8x
    # (var = s2/m * (1 - m/n) en vez de s2/m). Con eso la senal/ruido salia inflada.
    boot = np.random.default_rng(0)
    diffs = np.array([
        (lambda i: rmsle(y[i], b[i]) - rmsle(y[i], p[i]))(
            boot.choice(len(y), int(len(y) * PRIVATE_FRAC), replace=True))
        for _ in range(N_BOOT)])

    print(f"  {etiqueta:<26s} base={rmsle(y, b):.4f}  GBM={rmsle(y, p):.4f}  "
          f"ventaja={diffs.mean():+.4f}+/-{diffs.std():.4f}  "
          f"s/r={diffs.mean()/diffs.std():4.1f}  frios={frio.sum():>3d} filas", flush=True)
    return diffs.mean(), diffs.std(), int(frio.sum()), rmsle(y, b), rmsle(y, p)


def main():
    df, (sub, cons) = load_panel(), load_aux()
    ocultos, P = elegir(df, cons, N_HIDE, SEED)

    print(f"Seleccionados {len(ocultos)} sistemas de {len(P)} con historia\n")
    print("Representatividad (% de sistemas en cada estrato):")
    for eje, col in [("nivel de SAIDI", "q_nivel"), ("tamanio", "q_tam")]:
        tot = P[col].value_counts(normalize=True).sort_index() * 100
        sel = P.loc[ocultos, col].value_counts(normalize=True).sort_index() * 100
        print(f"  {eje:<16s} " + "  ".join(
            f"{k}: {tot[k]:4.1f}% -> {sel.get(k, 0):4.1f}%" for k in tot.index))
    ne = P.loc[ocultos].emp.nunique()
    print(f"  empresas          {ne} distintas de {P.emp.nunique()} "
          f"(max {P.loc[ocultos].emp.value_counts().max()} sistemas de una misma)")

    print("\nVerificacion contra el criterio de aceptacion:")
    evaluar(df, sub, cons, set(), "0% (referencia)")
    adv, sig, frio, rb, rg = evaluar(df, sub, cons, set(ocultos), f"ESTRATIFICADO (s{SEED})")
    for s2 in (11, 23):
        o2, _ = elegir(df, cons, N_HIDE, s2)
        evaluar(df, sub, cons, set(o2), f"estratificado (seed {s2})")
    for s in (7, 13, 29):
        rng = np.random.default_rng(s)
        al = set(rng.choice(sorted(set(df[df.anio == TEST_YEAR].sis)), N_HIDE, replace=False))
        evaluar(df, sub, cons, al, f"aleatorio (seed {s})")

    ok = ACCEPT[0] <= adv <= ACCEPT[1]
    print(f"\nCriterio docs/03 §5: ventaja en +{ACCEPT[0]:.3f} .. +{ACCEPT[1]:.3f}  ->  "
          f"{'CUMPLE' if ok else 'NO CUMPLE'} ({adv:+.4f})")

    out = {"seed": SEED, "n_hide": N_HIDE, "sistemas_ocultos": ocultos,
           "ventaja": round(adv, 4), "sigma": round(sig, 4),
           "senal_ruido": round(adv / sig, 1), "filas_frias_en_test": frio,
           "rmsle_baseline": round(rb, 4), "rmsle_gbm": round(rg, 4),
           "criterio_cumplido": bool(ok)}
    # La seleccion congelada es la que genero los CSV que se publican. NO se pisa:
    # este script no reproduce bit a bit entre entornos (qcut y el orden de groupby cambian
    # entre versiones de pandas), asi que una corrida nueva da OTRO conjunto de ocultos. Si
    # se sobreescribe y luego se corre 05, train.csv deja de corresponder con el solution.csv
    # ya publicado y el reto queda roto.
    destino = Path("cold_start_seleccion.json")
    if destino.exists():
        congelado = json.loads(destino.read_text(encoding="utf-8"))["sistemas_ocultos"]
        if sorted(congelado) != sorted(ocultos):
            destino = Path("cold_start_seleccion.NUEVA.json")
            print()
            print("!" * 78)
            print("AVISO: esta corrida NO reproduce la seleccion congelada.")
            print(f"  congelada {len(congelado)} sistemas | esta corrida {len(ocultos)} | "
                  f"en comun {len(set(congelado) & set(ocultos))}")
            print("  Manda la congelada: es la que genero los CSV publicados.")
            print(f"  Esta corrida se guarda aparte en {destino.name} y NO debe usarse para")
            print("  regenerar los CSV salvo que se rehaga el reto entero desde cero.")
            print("!" * 78)
    destino.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nGuardado en experiments/{destino.name} (NO publicar)")


if __name__ == "__main__":
    main()
