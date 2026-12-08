"""Ciclos anidados de optimización bioinspirada.

Ciclo 1: busca la arquitectura y los hiperparámetros. Cada candidato se
codifica como un vector de 11 genes continuos en [0,1]; cada gen se
decodifica a una opción discreta (nº de capas, neuronas, activación,
dropout, normalización, L1/L2, sesgos, activación de salida).
Ciclo 2: entrena los pesos de esa arquitectura con otro algoritmo
bioinspirado (sin descenso del gradiente). La aptitud del ciclo 1 es el
RMSE en validación de la red ya entrenada por el ciclo 2.

El ciclo 2 entrena con un subconjunto fijo del train (documentado en
los resultados) para que el cómputo sea viable en esta VM.
"""
import time

import numpy as np

from mlp import RedNeuronal
from optimizers import optimize, ALGORITMOS

# Espacio de búsqueda del ciclo 1 (11 genes, uno por decisión).
OPCIONES = {
    "n_capas": [1, 2, 3],
    "neuronas": [4, 8, 16, 24, 32, 48, 64],
    "activacion": ["relu", "tanh", "sigmoid"],
    "dropout": [0.0, 0.1, 0.2, 0.3],
    "normalizacion": [False, True],
    "l1": [0.0, 1e-4, 1e-3, 1e-2],
    "l2": [0.0, 1e-4, 1e-3, 1e-2],
    "usar_sesgos": [True, False],
    "activacion_salida": ["lineal", "relu"],
}
N_GENES = 11  # n_capas + 3x neuronas + activación + dropout + norm + l1 + l2 + sesgos + salida

# Arquitectura de referencia fija para comparar los 7 algoritmos en el ciclo 2.
ARQUITECTURA_REFERENCIA = {
    "capas": [16, 8], "activacion": "relu", "dropout": 0.0,
    "normalizacion": False, "l1": 0.0, "l2": 0.0,
    "usar_sesgos": True, "activacion_salida": "lineal",
}

# Rango de los pesos en el ciclo 2 (los datos ya están estandarizados).
LIMITES_PESOS = (-3.0, 3.0)


def _indice(gen, n_opciones):
    """Decodifica un gen continuo en [0,1] a un índice de opción."""
    return min(int(gen * n_opciones), n_opciones - 1)


def decodificar(genes, n_entradas):
    """Genes [0,1]^11 -> config válida de red neuronal."""
    g = np.asarray(genes, dtype=float)
    n_capas = OPCIONES["n_capas"][_indice(g[0], 3)]
    neuronas = [OPCIONES["neuronas"][_indice(g[1 + i], 7)]
                for i in range(n_capas)]
    return {
        "n_entradas": n_entradas,
        "capas": neuronas,
        "activacion": OPCIONES["activacion"][_indice(g[4], 3)],
        "dropout": OPCIONES["dropout"][_indice(g[5], 4)],
        "normalizacion": OPCIONES["normalizacion"][_indice(g[6], 2)],
        "l1": OPCIONES["l1"][_indice(g[7], 4)],
        "l2": OPCIONES["l2"][_indice(g[8], 4)],
        "usar_sesgos": OPCIONES["usar_sesgos"][_indice(g[9], 2)],
        "activacion_salida": OPCIONES["activacion_salida"][_indice(g[10], 2)],
    }


def _clave_config(config):
    return (tuple(config["capas"]), config["activacion"], config["dropout"],
            config["normalizacion"], config["l1"], config["l2"],
            config["usar_sesgos"], config["activacion_salida"])


def entrenar_pesos(config, X, y_log, algoritmo, max_evals, semilla):
    """Ciclo 2: busca el vector de pesos minimizando RMSE (escala log) +
    penalización L1/L2. Devuelve (mejor_vector, mejor_fitness, historial)."""
    red = RedNeuronal(config)
    rng_dropout = np.random.default_rng(semilla + 999)

    def fitness(vector):
        # Dropout activo durante el entrenamiento (máscaras aleatorias).
        pred = red.forward(X, vector, entrenando=True, rng=rng_dropout)
        rmse = float(np.sqrt(np.mean((pred - y_log) ** 2)))
        return rmse + red.penalizacion(vector)

    limites = np.array([LIMITES_PESOS] * red.n_parametros)
    mejor_x, mejor_f, historial = optimize(
        algoritmo, fitness, red.n_parametros, limites, max_evals, semilla)
    return mejor_x, mejor_f, historial, red.n_parametros


def ejecutar_ciclo1(datos, algoritmo_c1, algoritmo_c2, max_evals_c1,
                    max_evals_c2, n_submuestra, semilla):
    """Ciclo 1 anidado con ciclo 2. La aptitud de cada arquitectura es su
    RMSE en validación (escala log) tras entrenarla con el ciclo 2.
    Devuelve el mejor resultado con su caché de arquitecturas evaluadas."""
    X_train, y_train = datos["X_train"], datos["y_train_log"]
    X_val, y_val = datos["X_val"], datos["y_val_log"]
    n_entradas = X_train.shape[1]
    rng = np.random.default_rng(semilla)
    idx_sub = rng.choice(len(X_train),
                         size=min(n_submuestra, len(X_train)),
                         replace=False)
    X_sub, y_sub = X_train[idx_sub], y_train[idx_sub]
    cache = {}
    evals_c2_total = [0]

    def objetivo_c1(genes):
        config = decodificar(genes, n_entradas)
        clave = _clave_config(config)
        if clave in cache:
            return cache[clave]["rmse_val"]
        t0 = time.time()
        vector, fit_train, hist_c2, n_params = entrenar_pesos(
            config, X_sub, y_sub, algoritmo_c2, max_evals_c2, semilla)
        evals_c2_total[0] += max_evals_c2
        red = RedNeuronal(config)
        pred_val = red.forward(X_val, vector, entrenando=False)
        rmse_val = float(np.sqrt(np.mean((pred_val - y_val) ** 2)))
        cache[clave] = {"config": config, "vector": vector,
                        "fitness_train": fit_train, "rmse_val": rmse_val,
                        "hist_ciclo2": hist_c2, "n_parametros": n_params,
                        "tiempo_s": time.time() - t0}
        return rmse_val

    t0 = time.time()
    mejor_genes, mejor_rmse_val, hist_c1 = optimize(
        algoritmo_c1, objetivo_c1, N_GENES,
        np.array([[0.0, 1.0]] * N_GENES), max_evals_c1, semilla)
    mejor_config = decodificar(mejor_genes, n_entradas)
    mejor = cache[_clave_config(mejor_config)]
    return {
        "mejor_config": mejor_config, "mejor_vector": mejor["vector"],
        "rmse_val_log": mejor["rmse_val"],
        "fitness_train_log": mejor["fitness_train"],
        "hist_ciclo1": hist_c1, "hist_ciclo2_mejor": mejor["hist_ciclo2"],
        "n_parametros": mejor["n_parametros"],
        "n_arquitecturas_unicas": len(cache),
        "evals_ciclo1": len(hist_c1),
        "evals_ciclo2_total": evals_c2_total[0],
        "n_submuestra": len(X_sub),
        "tiempo_s": time.time() - t0,
    }


def comparar_ciclo2(datos, max_evals, n_submuestra, semilla):
    """Cada uno de los 7 algoritmos entrena (ciclo 2) la MISMA arquitectura
    de referencia. Devuelve por algoritmo: RMSE en validación (escala log),
    historial de convergencia y tiempo."""
    X_train, y_train = datos["X_train"], datos["y_train_log"]
    X_val, y_val = datos["X_val"], datos["y_val_log"]
    n_entradas = X_train.shape[1]
    rng = np.random.default_rng(semilla)
    idx_sub = rng.choice(len(X_train),
                         size=min(n_submuestra, len(X_train)),
                         replace=False)
    X_sub, y_sub = X_train[idx_sub], y_train[idx_sub]
    config = dict(ARQUITECTURA_REFERENCIA, n_entradas=n_entradas)
    resultados = {}
    for nombre in ALGORITMOS:
        t0 = time.time()
        vector, fit_train, hist, n_params = entrenar_pesos(
            config, X_sub, y_sub, nombre, max_evals, semilla)
        red = RedNeuronal(config)
        pred_val = red.forward(X_val, vector, entrenando=False)
        rmse_val = float(np.sqrt(np.mean((pred_val - y_val) ** 2)))
        resultados[nombre] = {"rmse_val_log": rmse_val,
                              "fitness_train_log": fit_train,
                              "hist_ciclo2": hist,
                              "n_parametros": n_params,
                              "tiempo_s": time.time() - t0,
                              "evals": len(hist)}
    return resultados, config
