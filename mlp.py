"""Red neuronal artificial implementada en numpy (sin descenso del
gradiente): solo pasada hacia adelante (forward). El entrenamiento lo
hacen los algoritmos bioinspirados del ciclo 2, que buscan directamente
los valores de los pesos; aquí no hay ningún cálculo de gradientes.
"""
import numpy as np


def _activar(z, nombre):
    if nombre == "relu":
        return np.maximum(0.0, z)
    if nombre == "tanh":
        return np.tanh(z)
    if nombre == "sigmoid":
        return 1.0 / (1.0 + np.exp(-np.clip(z, -500, 500)))
    if nombre == "lineal":
        return z
    raise ValueError(f"Activación desconocida: {nombre}")


class RedNeuronal:
    """MLP de regresión con arquitectura configurable.

    config: dict con n_entradas, capas (lista de neuronas por capa oculta),
    activacion, dropout (0-0.3), normalizacion (bool: normalización de
    capa tras cada capa oculta), l1, l2, usar_sesgos y activacion_salida.
    """

    def __init__(self, config):
        self.config = dict(config)
        self.n_entradas = config["n_entradas"]
        self.capas = list(config["capas"])
        self.activacion = config["activacion"]
        self.dropout = float(config.get("dropout", 0.0))
        self.normalizacion = bool(config.get("normalizacion", False))
        self.l1 = float(config.get("l1", 0.0))
        self.l2 = float(config.get("l2", 0.0))
        self.usar_sesgos = bool(config.get("usar_sesgos", True))
        self.activacion_salida = config.get("activacion_salida", "lineal")
        # Dimensiones de cada matriz de pesos (entrada -> ... -> salida).
        dims = [self.n_entradas] + self.capas + [1]
        self.formas_pesos = [(dims[i], dims[i + 1])
                             for i in range(len(dims) - 1)]
        n_pesos = sum(a * b for a, b in self.formas_pesos)
        n_sesgos = sum(dims[1:]) if self.usar_sesgos else 0
        self.n_parametros = n_pesos + n_sesgos

    def desempaquetar(self, vector):
        """Corta el vector plano de parámetros en matrices y sesgos."""
        vector = np.asarray(vector, dtype=float)
        pesos, sesgos, i = [], [], 0
        for (a, b) in self.formas_pesos:
            n = a * b
            pesos.append(vector[i:i + n].reshape(a, b))
            i += n
        for (a, b) in self.formas_pesos:
            if self.usar_sesgos:
                sesgos.append(vector[i:i + b])
                i += b
            else:
                sesgos.append(np.zeros(b))
        return pesos, sesgos

    def forward(self, X, vector, entrenando=False, rng=None):
        """Pasada hacia adelante. Con entrenando=True aplica dropout
        (las neuronas apagadas se reescalan por 1/(1-p)); en evaluación
        el dropout está apagado. La normalización de capa centra y escala
        las activaciones de cada muestra."""
        pesos, sesgos = self.desempaquetar(vector)
        h = np.asarray(X, dtype=float)
        for k, (W, b) in enumerate(zip(pesos, sesgos)):
            h = h @ W + b
            if k < len(pesos) - 1:  # capas ocultas
                if self.normalizacion:
                    media = h.mean(axis=1, keepdims=True)
                    desv = h.std(axis=1, keepdims=True) + 1e-8
                    h = (h - media) / desv
                h = _activar(h, self.activacion)
                if entrenando and self.dropout > 0.0:
                    mascara = (rng.random(h.shape) >= self.dropout)
                    h = h * mascara / (1.0 - self.dropout)
            else:  # capa de salida
                h = _activar(h, self.activacion_salida)
        return h.ravel()

    def penalizacion(self, vector):
        """Regularización L1/L2 sobre los pesos (sin sesgos)."""
        pesos, _ = self.desempaquetar(vector)
        w = np.concatenate([p.ravel() for p in pesos])
        return self.l1 * np.mean(np.abs(w)) + self.l2 * np.mean(w ** 2)
