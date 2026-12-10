"""Punto único de entrada del proyecto.

Flujo completo: carga y preparación de datos -> ciclo 1 (arquitectura)
anidado con ciclo 2 (pesos) -> evaluación del mejor modelo -> red
convencional de referencia (Adam) -> comparativa de los 7 algoritmos
bioinspirados en el ciclo 2 -> gráficas y resultados en results/.

Uso:
    python main.py [--ciclo1 ga] [--ciclo2 pso] [--semilla 42] [--rapido]
    python main.py --ciclo1 gwo --ciclo2 woa        # cambiar algoritmos
    python main.py --rapido                         # prueba de humo
    python main.py --ciclo1 ga --ciclo2 aco --resultados results_v2
Algoritmos disponibles en ambos ciclos: pso, aco, gwo, woa, eho, ga, cga.
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np

from baseline import entrenar_baseline
from data_prep import preparar
from evaluate import (curva_convergencia, curvas_comparacion, guardar_json,
                      metricas, metricas_log, real_vs_predicho, rmse_log)
from mlp import RedNeuronal
from optimizers import NOMBRES
from pipeline import ARQUITECTURA_REFERENCIA, comparar_ciclo2, ejecutar_ciclo1

RUTA_DATOS = Path(__file__).parent / "data" / "resultados_limpio.csv"
RESULTADOS_DEFECTO = Path(__file__).parent / "results"

# Presupuestos de cómputo (evals = evaluaciones de función objetivo).
# v2: ciclo 1 con 50 arquitecturas (población 20: inicial + 1.5 generaciones
# aprox.; se bajó de 100 a 50 por el plazo de la defensa del 10 dic 11:00).
# v1 usaba 40 (inicial + 1 generación).
PRESUPUESTOS = {
    "real": {"c1_evals": 50, "c2_evals": 2000, "submuestra": 5000,
             "comparacion_evals": 2000},
    "rapido": {"c1_evals": 8, "c2_evals": 120, "submuestra": 1000,
               "comparacion_evals": 150},
}


def _log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Doble optimización "
                                     "bioinspirada de RNA (RENAMECA / N_TOT)")
    parser.add_argument("--ciclo1", default="ga",
                        choices=sorted(NOMBRES), help="algoritmo del ciclo 1")
    parser.add_argument("--ciclo2", default="pso",
                        choices=sorted(NOMBRES), help="algoritmo del ciclo 2")
    parser.add_argument("--semilla", type=int, default=42)
    parser.add_argument("--rapido", action="store_true",
                        help="presupuestos mínimos (prueba de humo)")
    parser.add_argument("--sin-comparacion", action="store_true",
                        help="saltar la comparativa de los 7 algoritmos")
    parser.add_argument("--resultados", default=str(RESULTADOS_DEFECTO),
                        help="directorio donde escribir métricas y figuras "
                             "(por defecto: results/)")
    args = parser.parse_args()
    pres = PRESUPUESTOS["rapido" if args.rapido else "real"]
    RESULTADOS = Path(args.resultados)
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    t_total = time.time()

    # 1. Datos ------------------------------------------------------
    _log("Cargando y preparando datos RENAMECA...")
    datos = preparar(RUTA_DATOS, semilla=args.semilla)
    _log(f"Entradas seleccionadas (solo con train): {datos['entradas']}")
    _log(f"Filas: train={len(datos['y_train_log'])} "
         f"val={len(datos['y_val_log'])} test={len(datos['y_test_log'])}")

    # 2. Doble optimización ----------------------------------------
    _log(f"Ciclo 1 ({NOMBRES[args.ciclo1]}) anidado con ciclo 2 "
         f"({NOMBRES[args.ciclo2]}): {pres['c1_evals']} arquitecturas x "
         f"{pres['c2_evals']} evals, submuestra train={pres['submuestra']}")
    res_c1 = ejecutar_ciclo1(datos, args.ciclo1, args.ciclo2,
                             pres["c1_evals"], pres["c2_evals"],
                             pres["submuestra"], args.semilla)
    config = res_c1["mejor_config"]
    _log(f"Mejor arquitectura: capas={config['capas']} "
         f"act={config['activacion']} dropout={config['dropout']} "
         f"norm={config['normalizacion']} l1={config['l1']} l2={config['l2']} "
         f"sesgos={config['usar_sesgos']} salida={config['activacion_salida']} "
         f"({res_c1['n_parametros']} parámetros)")
    _log(f"RMSE val (log) del mejor modelo: {res_c1['rmse_val_log']:.4f}")

    # 3. Evaluación del mejor modelo --------------------------------
    red = RedNeuronal(config)
    vector = res_c1["mejor_vector"]
    pred_train = red.forward(datos["X_train"], vector)
    pred_val = red.forward(datos["X_val"], vector)
    pred_test = red.forward(datos["X_test"], vector)
    m_train = {**metricas(datos["y_train_orig"], pred_train),
               **metricas_log(datos["y_train_log"], pred_train)}
    m_val = {**metricas(datos["y_val_orig"], pred_val),
             **metricas_log(datos["y_val_log"], pred_val)}
    m_test = {**metricas(datos["y_test_orig"], pred_test),
              **metricas_log(datos["y_test_log"], pred_test)}
    _log(f"Métricas test (escala original): MAE={m_test['MAE']:.3f} "
         f"RMSE={m_test['RMSE']:.3f} R²={m_test['R2']:.3f}")

    # 4. Baseline convencional (Adam) --------------------------------
    _log("Entrenando baseline convencional (sklearn MLP, Adam)...")
    modelo_base, t_base = entrenar_baseline(datos, args.semilla)
    pred_base_test = modelo_base.predict(datos["X_test"])
    pred_base_val = modelo_base.predict(datos["X_val"])
    m_base_test = {**metricas(datos["y_test_orig"], pred_base_test),
                   **metricas_log(datos["y_test_log"], pred_base_test)}
    m_base_val = {**metricas(datos["y_val_orig"], pred_base_val),
                  **metricas_log(datos["y_val_log"], pred_base_val)}
    _log(f"Baseline test: MAE={m_base_test['MAE']:.3f} "
         f"RMSE={m_base_test['RMSE']:.3f} R²={m_base_test['R2']:.3f}")

    # 5. Comparativa de los 7 algoritmos en el ciclo 2 --------------
    comparacion = {}
    if not args.sin_comparacion:
        _log("Comparativa: los 7 algoritmos entrenan la misma arquitectura "
             f"de referencia {ARQUITECTURA_REFERENCIA['capas']} "
             f"({pres['comparacion_evals']} evals c/u)...")
        comp, config_ref = comparar_ciclo2(
            datos, pres["comparacion_evals"], pres["submuestra"], args.semilla)
        for nombre, r in comp.items():
            comparacion[nombre] = {
                "rmse_val_log": r["rmse_val_log"],
                "fitness_train_log": r["fitness_train_log"],
                "tiempo_s": round(r["tiempo_s"], 1),
                "evals": r["evals"],
            }
            _log(f"  {nombre.upper():4s} RMSE val (log)={r['rmse_val_log']:.4f} "
                 f"en {r['tiempo_s']:.0f}s")
        curvas_comparacion(comp, "Ciclo 2: convergencia de los 7 algoritmos "
                           "(misma arquitectura de referencia)",
                           RESULTADOS / "comparacion_ciclo2.png")

    # 6. Figuras y archivos de resultados ----------------------------
    curva_convergencia(res_c1["hist_ciclo1"],
                       f"Ciclo 1 ({NOMBRES[args.ciclo1]}): mejor RMSE en "
                       "validación por arquitectura evaluada",
                       "Mejor RMSE en validación (escala log)",
                       RESULTADOS / "convergencia_ciclo1.png")
    curva_convergencia(res_c1["hist_ciclo2_mejor"],
                       f"Ciclo 2 ({NOMBRES[args.ciclo2]}): entrenamiento de "
                       "la mejor arquitectura",
                       "Mejor RMSE en entrenamiento (escala log)",
                       RESULTADOS / "convergencia_ciclo2.png")
    real_vs_predicho(datos["y_test_orig"],
                     red.forward(datos["X_test"], vector),
                     "Mejor modelo bioinspirado: N_TOT real vs predicho (test)",
                     RESULTADOS / "real_vs_predicho.png")
    real_vs_predicho(datos["y_test_orig"], modelo_base.predict(datos["X_test"]),
                     "Baseline (Adam): N_TOT real vs predicho (test)",
                     RESULTADOS / "real_vs_predicho_baseline.png")

    guardar_json({"entradas": datos["entradas"],
                  "info_seleccion": datos["info_seleccion"],
                  "n_total_filas_con_objetivo": datos["n_total"]},
                 RESULTADOS / "seleccion_variables.json")
    guardar_json(config, RESULTADOS / "arquitectura_final.json")
    metricas_final = {
        "mejor_modelo_bioinspirado": {
            "train": m_train, "val": m_val, "test": m_test,
            "rmse_val_log": res_c1["rmse_val_log"],
            "rmse_train_log": rmse_log(datos["y_train_log"],
                                       red.forward(datos["X_train"], vector)),
        },
        "baseline_adam": {"val": m_base_val, "test": m_base_test,
                          "tiempo_s": round(t_base, 1)},
        "comparacion_ciclo2_arquitectura_referencia": comparacion,
        "computo": {
            "ciclo1_algoritmo": args.ciclo1, "ciclo2_algoritmo": args.ciclo2,
            "evals_ciclo1": res_c1["evals_ciclo1"],
            "arquitecturas_unicas_evaluadas": res_c1["n_arquitecturas_unicas"],
            "evals_ciclo2_total": res_c1["evals_ciclo2_total"],
            "submuestra_train_ciclo2": res_c1["n_submuestra"],
            "tiempo_ciclo1_s": round(res_c1["tiempo_s"], 1),
            "tiempo_total_s": round(time.time() - t_total, 1),
            "semilla": args.semilla, "rapido": args.rapido,
        },
    }
    guardar_json(metricas_final, RESULTADOS / "metrics.json")
    _log(f"Listo en {time.time() - t_total:.0f}s. Resultados en {RESULTADOS}/")
    print(json.dumps(metricas_final, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
