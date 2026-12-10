# Doble optimización bioinspirada de RNA para predicción de parámetros

Predicción de la concentración de nitrógeno total (**N_TOT**, mg/L) en agua
con datos de RENAMECA, usando una red neuronal cuya **arquitectura** y
**entrenamiento** se determinan con algoritmos bioinspirados anidados
(sin descenso del gradiente en ningún punto del modelo propuesto).

## Dataset (no incluido en el repositorio)

Los datos de RENAMECA **no están en el repo** (son datos del curso y pesan
~100 MB). Al clonar, hay que agregarlos a mano:

1. Consigue el archivo `exceles.zip` del curso (lo proporcionó el profesor).
2. Descomprímelo dentro de la carpeta `data/` del proyecto, de modo que
   queden estos dos archivos:
   - `data/resultados_limpio.csv` (129,235 mediciones de calidad del agua)
   - `data/sitios.csv` (catálogo de sitios de monitoreo)
3. Crea el entorno e instala dependencias:
   ```bash
   python3 -m venv venv
   ./venv/bin/pip install pandas numpy scikit-learn matplotlib
   ```
4. Corre el pipeline: `./venv/bin/python main.py`

La carpeta `data/` está en `.gitignore`: nunca se sube a GitHub, así que
cada persona que clone el repo debe poner sus propios archivos ahí.

## Cómo ejecutar

```bash
# Entorno (ya creado en venv/)
./venv/bin/python main.py                 # corrida v2 (GA + ACO, 18 entradas)
./venv/bin/python main.py --rapido        # prueba de humo (presupuestos mínimos)
./venv/bin/python main.py --ciclo1 gwo --ciclo2 woa   # cambiar algoritmos
./venv/bin/python main.py --sin-comparacion            # saltar la comparativa
./venv/bin/python main.py --resultados results_v2      # escribir en otro directorio
```

Algoritmos disponibles en **ambos** ciclos: `pso` (partículas), `aco`
(hormigas, ACOR), `gwo` (lobos grises), `woa` (ballenas), `eho`
(elefantes), `ga` (genético), `cga` (genético compacto).

Resultados en `results/`: `metrics.json`, `arquitectura_final.json`,
`seleccion_variables.json`, `convergencia_ciclo1.png`,
`convergencia_ciclo2.png`, `comparacion_ciclo2.png`,
`real_vs_predicho.png`. Con `--resultados DIR` se escriben en `DIR/`.

## Dos corridas: v1 (legacy) y v2

- **v1 (legacy)**: 8 entradas, GA + PSO, 40 arquitecturas. Resultados en
  `results/` (copia intacta en `results_legacy/`). Test: MAE 4.04,
  RMSE 16.19, R² 0.229, **R² log 0.451**; baseline Adam R² log 0.586.
- **v2 (actual)**: 18 entradas (cobertura >= 0.30, |corr| >= 0.15, solo
  train), GA + ACO, **50 arquitecturas** (se planeó 100, se bajó a 50 por
  el plazo de la defensa del 10 dic 11:00). Resultados en `results_v2/`.
  Test: MAE 3.57, RMSE 15.74, R² 0.271, **R² log 0.551**; baseline Adam
  R² log 0.691. La comparación completa está en `COMPARACION_V1_V2.md`.

Para reproducir la v1 con el código actual habría que volver a los umbrales
v1 (cobertura >= 0.50, |corr| >= 0.05, 8 variables) y correr con
`--ciclo2 pso`; sus resultados ya están guardados en `results_legacy/`.

## Archivos

| Archivo | Papel |
|---|---|
| `main.py` | Único punto de entrada: orquesta todo el flujo |
| `data_prep.py` | Carga, selección de entradas, imputación, escalado y split |
| `mlp.py` | Red neuronal en numpy (solo forward, sin gradientes) |
| `optimizers.py` | Los 7 algoritmos bioinspirados, una sola interfaz |
| `pipeline.py` | Ciclo 1 anidado con ciclo 2 + comparativa de algoritmos |
| `evaluate.py` | Métricas, figuras y guardado de resultados |

## El método en 5 ideas (para la defensa)

1. **Problema**: predecir N_TOT a partir de parámetros fisicoquímicos
   del agua (SDT, COT, DBO, DQO, oxígeno disuelto, pH, conductividad).
   No se usa ninguna columna `N_*` como entrada: el N_TOT se deriva de
   las especies de nitrógeno, sería fuga de información.
2. **Objetivo en escala log**: N_TOT es muy sesgado (mediana 1.37,
   p99 64.5, máx 1937). Se modela `log1p(N_TOT)` y las métricas se
   reportan en la escala original (invirtiendo con `expm1`) y en log.
   En escala original el RMSE lo dominan <0.5% de valores extremos.
3. **Ciclo 1 — arquitectura**: un algoritmo bioinspirado busca nº de
   capas (1-3), neuronas por capa (4-64), activación, dropout,
   normalización, L1/L2, sesgos y activación de salida. Cada candidato
   se codifica como 11 genes en [0,1] que se decodifican a una red válida.
4. **Ciclo 2 — pesos**: para cada arquitectura propuesta, otro algoritmo
   bioinspirado busca directamente los pesos y sesgos (sin descenso
   del gradiente).
   La aptitud del ciclo 1 es el RMSE en **validación** de la red ya
   entrenada; el ciclo 2 entrena con un subconjunto fijo del train
   (5,000 filas) para que el cómputo sea viable.
5. **Comparación entre los 7 algoritmos**: los 7 algoritmos
   bioinspirados se comparan entrenando la misma arquitectura de
   referencia [16, 8] con las mismas particiones 70/15/15, el mismo
   presupuesto y la misma semilla. Además, los resultados se comparan
   con una red convencional de referencia (MLP (32, 16) entrenada con
   Adam), con las mismas particiones y condiciones de evaluación.

## Resultados (corrida con semilla 42)

- **Arquitectura final:** [48, 8], sigmoid, dropout 0.0, normalización
  sí, L1 0, L2 0.01, sesgos sí, salida lineal — **833 parámetros**.
- **Test:** MAE 4.04, RMSE 16.19, R² 0.229 en escala original;
  **R² log 0.451** (0.448 en validación).
- **Baseline convencional (Adam, MLP (32, 16)):** test MAE 3.56,
  RMSE 18.68, R² -0.026 en escala original; **R² log 0.586**.
- **Comparativa ciclo 2** (misma arquitectura [16, 8], 2,000 evals,
  RMSE val log): ACO 0.787 < WOA 0.807 < GWO 0.846 < cGA 0.890 <
  GA 0.934 < PSO 1.054 < EHO 1.190.
- **Cómputo:** 608.5 s en total; ciclo 1, 592.9 s; 66,000 evaluaciones
  de ciclo 2.

## Decisiones clave y limitaciones (análisis crítico)

- **Los metaheurísticos son mucho menos eficientes que el descenso
  del gradiente** para entrenar pesos: con 2,000 evaluaciones en
  ~200-400 dimensiones, el entrenamiento no converge del todo. Es un
  resultado real del experimento, no un error: el valor del esquema
  está en la búsqueda automática de la arquitectura (ciclo 1) y en
  demostrar que es posible entrenar una red sin gradiente.
- **El ciclo 1 favorece redes pequeñas**: con presupuesto fijo de
  ciclo 2, las arquitecturas grandes (muchos parámetros) no se llegan
  a entrenar bien y pierden; la parsimonia emerge de la propia aptitud.
- **Partición aleatoria 70/15/15** con semilla fija; imputación por
  mediana y escalado ajustados solo en train (sin fuga).
- **cGA**: el genético compacto clásico es binario; aquí se usa su
  extensión continua (rCGA): una gaussiana por dimensión (media y
  desviación) en lugar de una población.
