"""Los 7 algoritmos bioinspirados con UNA sola interfaz común.

    optimize(nombre, f, dim, limites, max_evals, semilla)
        -> (mejor_x, mejor_f, historial)

f es una función a MINIMIZAR; limites es un array (dim, 2) con [mín, máx]
por dimensión; historial guarda la mejor aptitud encontrada tras cada
evaluación (sirve para las curvas de convergencia). Todos respetan el
presupuesto max_evaluaciones y usan la misma semilla para reproducir.

Los 7 funcionan igual en el ciclo 1 (genes continuos en [0,1] que se
decodifican a una arquitectura) y en el ciclo 2 (vector continuo de
pesos de la red). Implementaciones estándar de la literatura.
"""
import numpy as np


class _Contador:
    """Envuelve la función objetivo: cuenta evaluaciones, guarda el
    mejor valor y registra el historial de convergencia."""

    def __init__(self, f, max_evals):
        self.f = f
        self.max_evals = int(max_evals)
        self.n = 0
        self.mejor_x = None
        self.mejor_f = np.inf
        self.historial = []

    def __call__(self, x):
        if self.n >= self.max_evals:
            return None  # presupuesto agotado
        valor = float(self.f(np.asarray(x, dtype=float)))
        self.n += 1
        if valor < self.mejor_f:
            self.mejor_f = valor
            self.mejor_x = np.asarray(x, dtype=float).copy()
        self.historial.append(self.mejor_f)
        return valor

    @property
    def terminado(self):
        return self.n >= self.max_evals


def _recortar(x, lo, hi):
    return np.clip(np.asarray(x, dtype=float), lo, hi)


# ---------------------------------------------------------------- PSO
def _pso(f, dim, limites, max_evals, semilla):
    """Enjambre de partículas (Kennedy & Eberhart, 1995): cada partícula
    vuela con inercia y se atrae hacia su mejor posición y la del enjambre."""
    rng = np.random.default_rng(semilla)
    lo, hi = limites[:, 0], limites[:, 1]
    n, w, c1, c2 = 20, 0.7, 1.5, 1.5
    vmax = 0.2 * (hi - lo)
    cont = _Contador(f, max_evals)
    X = rng.uniform(lo, hi, size=(n, dim))
    V = rng.uniform(-vmax, vmax, size=(n, dim))
    pbest, pbest_f = X.copy(), np.full(n, np.inf)
    gbest, gbest_f = None, np.inf
    for i in range(n):
        val = cont(X[i])
        if val is None:
            break
        pbest_f[i] = val
        if val < gbest_f:
            gbest_f, gbest = val, X[i].copy()
    while not cont.terminado:
        r1 = rng.random((n, dim))
        r2 = rng.random((n, dim))
        V = (w * V + c1 * r1 * (pbest - X) + c2 * r2 * (gbest - X))
        V = np.clip(V, -vmax, vmax)
        X = _recortar(X + V, lo, hi)
        for i in range(n):
            val = cont(X[i])
            if val is None:
                break
            if val < pbest_f[i]:
                pbest_f[i], pbest[i] = val, X[i].copy()
            if val < gbest_f:
                gbest_f, gbest = val, X[i].copy()
    return cont.mejor_x, cont.mejor_f, np.array(cont.historial)


# ---------------------------------------------------------------- ACO
def _aco(f, dim, limites, max_evals, semilla):
    """Hormigas en dominio continuo, ACOR (Socha & Dorigo, 2008): un
    archivo con las k mejores soluciones genera nuevas hormigas
    muestreando kernels gaussianos centrados en el archivo."""
    rng = np.random.default_rng(semilla)
    lo, hi = limites[:, 0], limites[:, 1]
    k, m, q, xi = 10, 10, 0.5, 0.85
    cont = _Contador(f, max_evals)
    # Archivo inicial: k soluciones aleatorias evaluadas.
    archivo = rng.uniform(lo, hi, size=(k, dim))
    aptitud = np.full(k, np.inf)
    for i in range(k):
        val = cont(archivo[i])
        if val is None:
            break
        aptitud[i] = val
    orden = np.argsort(aptitud)
    archivo, aptitud = archivo[orden], aptitud[orden]
    # Pesos de los kernels (mejores soluciones pesan más).
    rangos = np.arange(1, k + 1)
    pesos = np.exp(-(rangos - 1) ** 2 / (2 * q ** 2 * k ** 2)) / (q * k * np.sqrt(2 * np.pi))
    pesos = pesos / pesos.sum()
    while not cont.terminado:
        nuevas = np.empty((m, dim))
        for j in range(m):
            # Elegir un kernel según su peso y muestrear cada dimensión.
            l = rng.choice(k, p=pesos)
            sigma = np.zeros(dim)
            for d in range(dim):
                dist = np.mean(np.abs(archivo[:, d] - archivo[l, d]))
                sigma[d] = xi * dist + 1e-12
            nuevas[j] = rng.normal(archivo[l], sigma)
        nuevas = _recortar(nuevas, lo, hi)
        nuevas_f = np.full(m, np.inf)
        for j in range(m):
            val = cont(nuevas[j])
            if val is None:
                break
            nuevas_f[j] = val
        # Fusionar archivo + nuevas y quedarse con las k mejores.
        todo_X = np.vstack([archivo, nuevas])
        todo_f = np.concatenate([aptitud, nuevas_f])
        orden = np.argsort(todo_f)[:k]
        archivo, aptitud = todo_X[orden], todo_f[orden]
    return cont.mejor_x, cont.mejor_f, np.array(cont.historial)


# ---------------------------------------------------------------- GWO
def _gwo(f, dim, limites, max_evals, semilla):
    """Lobos grises (Mirjalili et al., 2014): alfa, beta y delta (las 3
    mejores) guían la manada; el parámetro 'a' baja de 2 a 0 para pasar
    de explorar a explotar."""
    rng = np.random.default_rng(semilla)
    lo, hi = limites[:, 0], limites[:, 1]
    n = 20
    cont = _Contador(f, max_evals)
    X = rng.uniform(lo, hi, size=(n, dim))
    aptitud = np.full(n, np.inf)
    for i in range(n):
        val = cont(X[i])
        if val is None:
            break
        aptitud[i] = val
    while not cont.terminado:
        orden = np.argsort(aptitud)
        alfa, beta, delta = X[orden[0]], X[orden[1]], X[orden[2]]
        a = 2.0 - 2.0 * (cont.n / max_evals)  # 2 -> 0
        for i in range(n):
            X1 = _caza(alfa, X[i], a, rng)
            X2 = _caza(beta, X[i], a, rng)
            X3 = _caza(delta, X[i], a, rng)
            X[i] = _recortar((X1 + X2 + X3) / 3.0, lo, hi)
        for i in range(n):
            val = cont(X[i])
            if val is None:
                break
            aptitud[i] = val
    return cont.mejor_x, cont.mejor_f, np.array(cont.historial)


def _caza(lider, x, a, rng):
    """Un lobo se mueve hacia un líder: D = |C*líder - x|; x' = líder - A*D."""
    A = 2 * a * rng.random(x.size) - a
    C = 2 * rng.random(x.size)
    D = np.abs(C * lider - x)
    return lider - A * D


# ---------------------------------------------------------------- WOA
def _woa(f, dim, limites, max_evals, semilla):
    """Ballenas (Mirjalili & Lewis, 2016): con p<0.5 rodean a la presa
    (o buscan otra ballena si |A|>=1); con p>=0.5 atacan en espiral."""
    rng = np.random.default_rng(semilla)
    lo, hi = limites[:, 0], limites[:, 1]
    n, b = 20, 1.0
    cont = _Contador(f, max_evals)
    X = rng.uniform(lo, hi, size=(n, dim))
    aptitud = np.full(n, np.inf)
    for i in range(n):
        val = cont(X[i])
        if val is None:
            break
        aptitud[i] = val
    while not cont.terminado:
        mejor = X[np.argmin(aptitud)]
        a = 2.0 - 2.0 * (cont.n / max_evals)  # 2 -> 0
        for i in range(n):
            p = rng.random()
            A = 2 * a * rng.random(dim) - a
            C = 2 * rng.random(dim)
            if p < 0.5:
                if np.abs(A).mean() < 1.0:
                    D = np.abs(C * mejor - X[i])
                    X[i] = mejor - A * D
                else:  # explorar: hacia una ballena aleatoria
                    azar = X[rng.integers(n)]
                    D = np.abs(C * azar - X[i])
                    X[i] = azar - A * D
            else:  # espiral hacia la mejor
                D = np.abs(mejor - X[i])
                l = rng.uniform(-1, 1)
                X[i] = D * np.exp(b * l) * np.cos(2 * np.pi * l) + mejor
            X[i] = _recortar(X[i], lo, hi)
        for i in range(n):
            val = cont(X[i])
            if val is None:
                break
            aptitud[i] = val
    return cont.mejor_x, cont.mejor_f, np.array(cont.historial)


# ---------------------------------------------------------------- EHO
def _eho(f, dim, limites, max_evals, semilla):
    """Manada de elefantes (Wang et al., 2015): la población se divide en
    clanes; cada elefante se mueve hacia su matriarca (la mejor del clan),
    la matriarca se mueve hacia el centro del clan y el peor de cada clan
    es expulsado y reemplazado por uno aleatorio."""
    rng = np.random.default_rng(semilla)
    lo, hi = limites[:, 0], limites[:, 1]
    n_clanes, por_clan, alfa, beta = 5, 4, 0.5, 0.1
    n = n_clanes * por_clan
    cont = _Contador(f, max_evals)
    X = rng.uniform(lo, hi, size=(n, dim))
    aptitud = np.full(n, np.inf)
    for i in range(n):
        val = cont(X[i])
        if val is None:
            break
        aptitud[i] = val
    while not cont.terminado:
        X_nueva = X.copy()
        for c in range(n_clanes):
            idx = slice(c * por_clan, (c + 1) * por_clan)
            clan, clan_f = X[idx], aptitud[idx]
            matriarca = clan[np.argmin(clan_f)]
            centro = clan.mean(axis=0)
            for j in range(por_clan):
                if np.array_equal(clan[j], matriarca):
                    # La matriarca se mueve hacia el centro del clan.
                    X_nueva[c * por_clan + j] = beta * centro
                else:
                    r = rng.random(dim)
                    X_nueva[c * por_clan + j] = (clan[j] + alfa * (matriarca - clan[j]) * r)
            # Operador de separación: el peor del clan sale de la manada.
            peor = c * por_clan + int(np.argmax(clan_f))
            X_nueva[peor] = rng.uniform(lo, hi)
        X = _recortar(X_nueva, lo, hi)
        for i in range(n):
            val = cont(X[i])
            if val is None:
                break
            aptitud[i] = val
    return cont.mejor_x, cont.mejor_f, np.array(cont.historial)


# ----------------------------------------------------------------- GA
def _ga(f, dim, limites, max_evals, semilla):
    """Algoritmo genético (Holland, 1975): selección por torneo, cruce
    uniforme, mutación gaussiana y elitismo (los 2 mejores sobreviven)."""
    rng = np.random.default_rng(semilla)
    lo, hi = limites[:, 0], limites[:, 1]
    n, pc, pm, n_elite = 20, 0.9, 0.1, 2
    cont = _Contador(f, max_evals)
    X = rng.uniform(lo, hi, size=(n, dim))
    aptitud = np.full(n, np.inf)
    for i in range(n):
        val = cont(X[i])
        if val is None:
            break
        aptitud[i] = val
    while not cont.terminado:
        orden = np.argsort(aptitud)
        hijos = [X[orden[i]].copy() for i in range(n_elite)]  # elitismo
        while len(hijos) < n and not cont.terminado:
            p1 = _torneo(X, aptitud, rng)
            p2 = _torneo(X, aptitud, rng)
            h1, h2 = p1.copy(), p2.copy()
            if rng.random() < pc:  # cruce uniforme
                mascara = rng.random(dim) < 0.5
                h1[mascara], h2[mascara] = p2[mascara], p1[mascara]
            for h in (h1, h2):
                mut = rng.random(dim) < pm  # mutación gaussiana
                h[mut] += rng.normal(0, 0.1 * (hi[mut] - lo[mut]))
                hijos.append(_recortar(h, lo, hi))
                if len(hijos) >= n:
                    break
        X = np.array(hijos[:n])
        aptitud = np.full(n, np.inf)
        for i in range(n):
            val = cont(X[i])
            if val is None:
                break
            aptitud[i] = val
    return cont.mejor_x, cont.mejor_f, np.array(cont.historial)


def _torneo(X, aptitud, rng, k=3):
    """Devuelve el mejor de k individuos elegidos al azar."""
    idx = rng.integers(0, len(X), size=k)
    return X[idx[np.argmin(aptitud[idx])]]


# ---------------------------------------------------------------- cGA
def _cga(f, dim, limites, max_evals, semilla):
    """Algoritmo genético compacto. El cGA clásico (Harik et al., 1999)
    es binario y guarda un vector de probabilidades; aquí se usa su
    extensión a dominios continuos (rCGA): la 'población' es una
    distribución gaussiana por dimensión (media y desviación). En cada
    iteración compiten 2 muestras y la media se mueve hacia el ganador.
    No guarda individuos: solo 2*dim parámetros."""
    rng = np.random.default_rng(semilla)
    lo, hi = limites[:, 0], limites[:, 1]
    n_virtual = 50  # tamaño de población virtual
    cont = _Contador(f, max_evals)
    mu = (lo + hi) / 2.0
    sigma = (hi - lo) / 4.0
    sigma_min = 0.001 * (hi - lo)
    while not cont.terminado:
        x1 = _recortar(rng.normal(mu, sigma), lo, hi)
        x2 = _recortar(rng.normal(mu, sigma), lo, hi)
        f1 = cont(x1)
        if f1 is None:
            break
        f2 = cont(x2)
        if f2 is None:
            break
        ganador, perdedor = (x1, x2) if f1 <= f2 else (x2, x1)
        mu = _recortar(mu + (ganador - perdedor) / n_virtual, lo, hi)
        sigma = np.maximum(sigma * 0.995, sigma_min)
    return cont.mejor_x, cont.mejor_f, np.array(cont.historial)


ALGORITMOS = {"pso": _pso, "aco": _aco, "gwo": _gwo, "woa": _woa,
              "eho": _eho, "ga": _ga, "cga": _cga}
NOMBRES = {"pso": "PSO (enjambre de partículas)",
           "aco": "ACO (hormigas, ACOR)",
           "gwo": "GWO (lobos grises)",
           "woa": "WOA (ballenas)",
           "eho": "EHO (elefantes)",
           "ga": "GA (algoritmo genético)",
           "cga": "cGA (genético compacto)"}


def optimize(nombre, funcion_objetivo, dimension, limites, max_evaluaciones,
             semilla=42):
    """Punto único de entrada a los 7 algoritmos."""
    nombre = nombre.lower()
    if nombre not in ALGORITMOS:
        raise ValueError(f"Algoritmo desconocido: {nombre}. "
                         f"Opciones: {sorted(ALGORITMOS)}")
    limites = np.asarray(limites, dtype=float)
    if limites.shape == (2,):
        limites = np.tile(limites, (dimension, 1))
    return ALGORITMOS[nombre](funcion_objetivo, dimension, limites,
                              max_evaluaciones, semilla)
