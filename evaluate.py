"""Evaluación y figuras: MAE, RMSE y R² en la escala ORIGINAL de N_TOT
(invirtiendo el log1p), curvas de convergencia de ambos ciclos,
dispersión real vs predicho y guardado de resultados en JSON.
"""
import json
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def metricas(y_orig, y_pred_log):
    """Métricas de regresión en escala original (mg/L de N_TOT)."""
    y_pred_orig = np.expm1(y_pred_log)
    return {
        "MAE": float(mean_absolute_error(y_orig, y_pred_orig)),
        "RMSE": float(np.sqrt(mean_squared_error(y_orig, y_pred_orig))),
        "R2": float(r2_score(y_orig, y_pred_orig)),
    }


def metricas_log(y_log, y_pred_log):
    """Métricas en escala log1p: son las estables para comparar, porque
    en escala original el RMSE lo dominan <0.5% de valores extremos
    (72 filas con N_TOT>100 aportan ~65% de la suma de y² en test)."""
    y_log = np.asarray(y_log, dtype=float)
    y_pred_log = np.asarray(y_pred_log, dtype=float)
    return {
        "MAE_log": float(mean_absolute_error(y_log, y_pred_log)),
        "RMSE_log": float(np.sqrt(mean_squared_error(y_log, y_pred_log))),
        "R2_log": float(r2_score(y_log, y_pred_log)),
    }


def rmse_log(y_log, y_pred_log):
    return float(np.sqrt(np.mean((np.asarray(y_pred_log) - y_log) ** 2)))


def guardar_json(datos, ruta):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(datos, f, indent=2, ensure_ascii=False, default=str)


def curva_convergencia(historial, titulo, eje_y, ruta):
    """Curva de mejor aptitud encontrada vs nº de evaluaciones."""
    plt.figure(figsize=(7, 4.5))
    plt.plot(np.arange(1, len(historial) + 1), historial, linewidth=1.5)
    plt.xlabel("Evaluaciones de la función objetivo")
    plt.ylabel(eje_y)
    plt.title(titulo)
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(ruta, dpi=150)
    plt.close()


def curvas_comparacion(resultados, titulo, ruta):
    """Una curva de convergencia por algoritmo (ciclo 2, misma arquitectura)."""
    plt.figure(figsize=(8, 5))
    for nombre, r in resultados.items():
        plt.plot(np.arange(1, len(r["hist_ciclo2"]) + 1), r["hist_ciclo2"],
                 linewidth=1.2, label=nombre.upper())
    plt.xlabel("Evaluaciones de la función objetivo")
    plt.ylabel("Mejor RMSE en entrenamiento (escala log)")
    plt.title(titulo)
    plt.legend(fontsize=8, ncol=2)
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(ruta, dpi=150)
    plt.close()


def real_vs_predicho(y_orig, y_pred_log, titulo, ruta):
    """Dispersión valores reales vs predichos (escala original)."""
    y_pred_orig = np.expm1(y_pred_log)
    plt.figure(figsize=(6, 6))
    plt.scatter(y_orig, y_pred_orig, s=4, alpha=0.35)
    lim = max(y_orig.max(), y_pred_orig.max())
    plt.plot([0, lim], [0, lim], "r--", linewidth=1, label="Predicción perfecta")
    plt.xlabel("N_TOT real (mg/L)")
    plt.ylabel("N_TOT predicho (mg/L)")
    plt.title(titulo)
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(ruta, dpi=150)
    plt.close()
