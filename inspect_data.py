"""Inspección rápida del dataset RENAMECA (solo lectura, salida compacta)."""
import pandas as pd
import numpy as np

sitios = pd.read_csv("data/sitios.csv", encoding="latin-1", low_memory=False)
print("SITIOS:", sitios.shape)
print("cols:", list(sitios.columns))

res = pd.read_csv("data/resultados_limpio.csv", encoding="latin-1", low_memory=False)
print("\nRESULTADOS:", res.shape, "| n_cols:", len(res.columns))

# Columnas de nitrógeno y fósforo
n_cols = [c for c in res.columns if c.startswith("N_") or c in ("N_TOT", "N_TOTK")]
p_cols = [c for c in res.columns if c.startswith("P_") or c in ("PO4_TOT", "ORTO_PO4")]
print("\nNitrógeno:", n_cols)
print("Fósforo:", p_cols)

for c in n_cols + p_cols:
    s = pd.to_numeric(res[c], errors="coerce")
    print(f"{c}: no-nulos={s.notna().sum()} ({100*s.notna().mean():.1f}%) "
          f"media={s.mean():.3f} min={s.min():.3f} max={s.max():.3f} mediana={s.median():.3f}")

# Variables de entrada candidatas: parámetros fisicoquímicos comunes
candidatas = ["pH_CAMPO", "CONDUC_CAMPO", "OD_mg/L", "OD_%", "DBO_TOT", "DQO_TOT",
              "SDT", "CLORUROS_TOT", "ALC_TOT", "COT", "SALINIDAD_SUP", "Año",
              "TIPO CUERPO DE AGUA"]
print("\nCobertura de candidatas a entrada:")
for c in candidatas:
    if c in res.columns:
        s = pd.to_numeric(res[c], errors="coerce") if res[c].dtype == object else res[c]
        print(f"{c}: no-nulos={s.notna().sum()} ({100*s.notna().mean():.1f}%)")
    else:
        print(f"{c}: NO EXISTE")

print("\nTipos de cuerpo de agua:")
print(res["TIPO CUERPO DE AGUA"].value_counts(dropna=False).head(10))
print("\nAños:")
print(pd.to_numeric(res["Año"], errors="coerce").describe())
print("\nFechas min/max:", res["FECHA REALIZACIÓN"].min(), res["FECHA REALIZACIÓN"].max())
