"""Utilidades compartidas por los experimentos del reto.

Todo el diseño del reto se apoya en los numeros que producen estos scripts, asi que la regla
es: cualquier cifra que se cite en docs/ tiene que salir de aqui y ser reproducible.

Dos errores ya cometidos y corregidos, por si ayudan a no repetirlos:
  1. Construir lags con shift() sobre el panel completo mete valores del anio de test dentro
     del anio de test. Fuga. Por eso build() solo usa historia <= cut.
  2. substation_records.max_demanda_total y .factor_carga son 100% NULL. Usarlas equivale a
     entrenar con columnas de NaN. Usar max_demanda_sp + max_demanda_ap.
"""
import numpy as np
import pandas as pd

# --- metricas ---------------------------------------------------------------

def rmsle(y_true, y_pred):
    """Metrica oficial del reto."""
    return float(np.sqrt(np.mean((np.log1p(y_true) - np.log1p(np.clip(y_pred, 0, None))) ** 2)))


def rmse(y_true, y_pred):
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


# --- carga ------------------------------------------------------------------

PANEL_COLS = ["anio", "ym", "emp", "sis", "saidi", "saifi", "sg", "st", "sd"]


def load_panel(path="csv/interruptions.csv"):
    df = pd.read_csv(path)
    df.columns = PANEL_COLS
    df["m"] = df.ym % 100          # ym viene como YYYYMM, no como 1-12
    return df


def load_aux(sub_path="csv/substations_agg.csv", cons_path="csv/consumption_agg.csv",
             cons_year=2023):
    sub = pd.read_csv(sub_path)
    cons = pd.read_csv(cons_path)
    cons = cons[cons.year == cons_year].drop(columns="year")
    return sub, cons


# nombres de las features auxiliares, para poder incluirlas o excluirlas en bloque
SUB_FEATS = ["n_sub", "pot_inst", "pot_avg", "pot_max", "md_tot", "md_avg", "ap_share",
             "lat", "lon", "lat_spread", "lon_spread", "n_tens", "tercero_share"]
CONS_FEATS = ["clientes", "kwh", "res_share", "ind_share",
              "pot_per_cli", "kwh_per_cli", "md_per_cli"]


def attach_aux(X, sub, cons):
    """Une las tablas auxiliares y deriva los ratios con sentido fisico."""
    X = X.merge(sub, on="sis", how="left").merge(cons, on="sis", how="left")
    X["pot_per_cli"] = X.pot_inst / (X.clientes + 1)    # holgura de capacidad por cliente
    X["kwh_per_cli"] = X.kwh / (X.clientes + 1)
    X["md_per_cli"] = X.md_tot / (X.clientes + 1)
    X["res_share"] = X.res / (X.clientes + 1)
    X["ind_share"] = X.ind / (X.clientes + 1)
    return X


# --- construccion de features ------------------------------------------------

def build(df, cut, target_year):
    """Features para predecir `target_year` conociendo solo hasta `cut` (inclusive).

    Es deliberadamente honesto: no existe ningun lag corto, porque en el reto real para
    predecir diciembre del anio siguiente el dato mas fresco tiene 12 meses de antiguedad.
    Todas las features son estadisticos de la historia previa al corte.
    """
    hist = df[df.anio <= cut]
    tgt = df[df.anio == target_year][["anio", "m", "emp", "sis", "saidi"]].copy()

    def agg(h, suf):
        g = h.groupby("sis")
        s = g.saidi
        return pd.DataFrame({
            f"mean{suf}": s.mean(),
            f"med{suf}": s.median(),
            f"std{suf}": s.std(),
            f"p90{suf}": s.quantile(.9),
            f"max{suf}": s.max(),
            f"zero{suf}": s.apply(lambda x: (x == 0).mean()),
            f"logmean{suf}": s.apply(lambda x: np.log1p(x).mean()),
            f"n{suf}": s.size(),
            f"saifi{suf}": g.saifi.mean(),
            # que fraccion del SAIDI historico viene de transmision vs distribucion:
            # son regimenes de falla distintos y persistentes
            f"tra{suf}": g.st.sum() / (s.sum() + .01),
            f"dis{suf}": g.sd.sum() / (s.sum() + .01),
        })

    F = (agg(hist, "_all")
         .join(agg(hist[hist.anio >= cut - 2], "_3y"), how="left")
         .join(agg(hist[hist.anio == cut], "_1y"), how="left"))

    recent = hist[hist.anio >= cut - 4]
    sysmonth = recent.groupby(["sis", "m"]).saidi.apply(lambda x: np.log1p(x).mean()).rename("sysmonth_log")
    monthly = recent.groupby("m").saidi.apply(lambda x: np.log1p(x).mean()).rename("month_log")
    by_emp = hist[hist.anio >= cut - 2].groupby("emp").saidi.apply(lambda x: np.log1p(x).mean()).rename("emp_log")

    X = (tgt.join(F, on="sis")
            .join(monthly, on="m")
            .join(by_emp, on="emp")
            .merge(sysmonth.reset_index(), on=["sis", "m"], how="left"))
    X["trend"] = X.logmean_1y - X.logmean_3y      # empeorando o mejorando
    X["emp_c"] = X.emp.astype("category").cat.codes
    return X


NON_FEATURES = ("anio", "emp", "sis", "saidi", "res", "ind")


def feature_names(X, include_sub=True, include_cons=True):
    drop = set(NON_FEATURES)
    if not include_sub:
        drop |= set(SUB_FEATS)
    if not include_cons:
        drop |= set(CONS_FEATS)
    return [c for c in X.columns if c not in drop]


# --- baselines ---------------------------------------------------------------

def baseline_logmean(X, fallback=1.5):
    """El baseline fuerte: exp(media de log) de los ultimos 3 anios del sistema.

    Es la prediccion correcta bajo RMSLE (que penaliza el error en escala log), y por eso
    le gana a la media y a la mediana simples. Tres lineas de pandas.
    """
    v = X.logmean_3y.fillna(X.logmean_all).fillna(np.log1p(fallback))
    return np.expm1(v.values)


def baseline_median(X, fallback=1.5):
    return X.med_3y.fillna(X.med_all).fillna(fallback).values
