"""Red convencional de referencia: arquitectura definida a mano y
entrenamiento tradicional (Adam, descenso del gradiente) con sklearn.
Se evalúa con las MISMAS particiones que el modelo bioinspirado para
que la comparación sea justa.
"""
import time

import numpy as np
from sklearn.neural_network import MLPRegressor


def entrenar_baseline(datos, semilla=42):
    """MLP (32, 16) con Adam sobre TODO el train. Devuelve el modelo
    entrenado y el tiempo que tardó."""
    t0 = time.time()
    modelo = MLPRegressor(hidden_layer_sizes=(32, 16), activation="relu",
                          solver="adam", alpha=1e-4, learning_rate_init=1e-3,
                          max_iter=500, random_state=semilla)
    modelo.fit(datos["X_train"], datos["y_train_log"])
    return modelo, time.time() - t0
