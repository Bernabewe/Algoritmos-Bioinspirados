"""Carga y preparación de los datos RENAMECA.

Flujo: leer solo las columnas necesarias -> quitar filas sin objetivo ->
partir train/val/test -> seleccionar entradas SOLO con el train
(cobertura y correlación con el objetivo) -> imputar medianas y escalar
ajustando SOLO en train (sin fuga de información).
"""
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

# Columnas candidatas a entrada (parámetros fisicoquímicos).
# PROHIBIDO: cualquier columna N_* como entrada (el N_TOT se deriva de
# las especies de nitrógeno -> fuga de información).
# v2 (18 candidatas): umbral cobertura >= 0.30 y |corr con log1p(N_TOT)|
# >= 0.15, calculados SOLO con train (semilla 42). La v1 usaba 8 variables
# con cobertura >= 0.50 y |corr| >= 0.05. Las 3 señales nuevas más fuertes
# son P_TOT (0.51), SAAM (0.49) y ORTO_PO4 (0.40). P_TOT y ORTO_PO4 son
# fósforo, NO nitrógeno: no son fuga. En v2 salen pH_CAMPO (0.070) y
# CONDUC_CAMPO (0.091) porque quedan bajo el umbral de correlación.
# "Año" (|corr| 0.088) también queda fuera: es un índice temporal, no un
# parámetro fisicoquímico.
CANDIDATAS = ["P_TOT", "SAAM", "ORTO_PO4", "OD_%", "OD_mg/L", "COT_SOL",
              "DBO_TOT", "COT", "DBO_SOL", "COLOR_VER", "TEMP_AGUA",
              "TOX_V_30_UT", "SDT", "TEMP_AMB", "DQO_SOL", "DQO_TOT",
              "TEMP_AGUA_SUP", "CN_TOT"]
OBJETIVO = "N_TOT"


def cargar(ruta_csv):
    """Lee solo las columnas candidatas + objetivo (el CSV tiene 469)."""
    cols = [c for c in CANDIDATAS if c] + [OBJETIVO]
    df = pd.read_csv(ruta_csv, encoding="utf-8-sig", usecols=cols,
                     low_memory=False)
    for c in df.columns:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def seleccionar_entradas(df_train, y_train_log, cobertura_min=0.50,
                         corr_min=0.05):
    """Elige las entradas con el train: cobertura y |correlación| con el
    objetivo (en escala log). Devuelve (lista_seleccionadas, tabla_info)."""
    info = []
    for c in CANDIDATAS:
        s = df_train[c]
        cobertura = s.notna().mean()
        mask = s.notna()
        corr = np.corrcoef(s[mask], y_train_log[mask])[0, 1] if mask.sum() > 100 else 0.0
        info.append({"variable": c, "cobertura": round(float(cobertura), 4),
                     "corr_logN": round(float(corr), 4),
                     "seleccionada": bool(cobertura >= cobertura_min
                                          and abs(corr) >= corr_min)})
    seleccionadas = [r["variable"] for r in info if r["seleccionada"]]
    return seleccionadas, info


def preparar(ruta_csv, semilla=42, test_size=0.15, val_size=0.15):
    """Devuelve un dict con los conjuntos listos y los objetos de
    preprocesamiento (para reproducibilidad). El objetivo se modela en
    escala log1p: N_TOT es muy sesgado y con atípicos extremos
    (mediana 1.37, p99 64.5, máx 1937). Las métricas finales se reportan
    en la escala original (invirtiendo con expm1)."""
    df = cargar(ruta_csv)
    df = df.dropna(subset=[OBJETIVO]).reset_index(drop=True)
    y_log = np.log1p(df[OBJETIVO].to_numpy(dtype=float))
    y_orig = df[OBJETIVO].to_numpy(dtype=float)
    X = df.drop(columns=[OBJETIVO])

    # Partición 70/15/15 con semilla fija (antes de cualquier ajuste).
    idx = np.arange(len(df))
    idx_train, idx_temp = train_test_split(idx, test_size=test_size + val_size,
                                           random_state=semilla)
    idx_val, idx_test = train_test_split(idx_temp,
                                         test_size=test_size / (test_size + val_size),
                                         random_state=semilla)

    # Selección de entradas usando SOLO el train.
    # v2: cobertura >= 0.30 y |corr| >= 0.15 (v1: 0.50 y 0.05).
    seleccionadas, info_sel = seleccionar_entradas(
        X.iloc[idx_train], y_log[idx_train],
        cobertura_min=0.30, corr_min=0.15)
    if not seleccionadas:
        raise ValueError("Ninguna variable pasó el filtro de selección.")

    # Imputación por mediana y escalado, ajustados SOLO en train.
    medianas = X.iloc[idx_train][seleccionadas].median()
    scaler = StandardScaler()
    X_train = scaler.fit_transform(
        X.iloc[idx_train][seleccionadas].fillna(medianas))
    X_val = scaler.transform(X.iloc[idx_val][seleccionadas].fillna(medianas))
    X_test = scaler.transform(X.iloc[idx_test][seleccionadas].fillna(medianas))

    return {
        "X_train": X_train, "X_val": X_val, "X_test": X_test,
        "y_train_log": y_log[idx_train], "y_val_log": y_log[idx_val],
        "y_test_log": y_log[idx_test],
        "y_train_orig": y_orig[idx_train], "y_val_orig": y_orig[idx_val],
        "y_test_orig": y_orig[idx_test],
        "entradas": seleccionadas, "info_seleccion": info_sel,
        "medianas": medianas.to_dict(),
        "n_total": len(df), "semilla": semilla,
    }
