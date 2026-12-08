# Guía de defensa — Doble optimización bioinspirada de RNA (RENAMECA / N_TOT)

**Defensa: jueves 10 de diciembre de 2026. Entrega del informe: viernes 11 de diciembre, 11:00.**

## 1. El proyecto en 30 segundos

Predecir la concentración de nitrógeno total (N_TOT) en agua con datos
de RENAMECA, usando una red neuronal cuya **arquitectura** y cuyos
**pesos** se buscan con algoritmos bioinspirados, **sin descenso del
gradiente**. Dos ciclos anidados: el ciclo 1 propone arquitecturas, el
ciclo 2 entrena los pesos de cada una, y la aptitud de la arquitectura
es su error en validación.

## 2. Qué hace cada ciclo

| | Ciclo 1 — arquitectura | Ciclo 2 — pesos |
|---|---|---|
| **Pregunta** | ¿Qué red conviene? | ¿Qué pesos minimizan el error de esa red? |
| **Algoritmo** | Algoritmo genético (GA) | Enjambre de partículas (PSO) |
| **Solución** | 11 genes en [0,1] → nº de capas, neuronas, activación, dropout, normalización, L1/L2, sesgos, salida | Vector de pesos en [−3, 3]^D (D = nº de parámetros) |
| **Objetivo** | Minimizar RMSE en **validación** (escala log) de la red ya entrenada | Minimizar RMSE en submuestra de train (escala log) + penalización L1/L2 |
| **Presupuesto** | 40 evaluaciones (33 arquitecturas únicas) | 2,000 evaluaciones por arquitectura |

**Frase clave del anidamiento:** "La aptitud del ciclo 1 no es una
propiedad de la arquitectura en abstracto, sino del par arquitectura +
pesos que el ciclo 2 logra entrenar con el presupuesto dado."

## 3. Por qué GA y PSO (y por qué no al revés)

- **GA en el ciclo 1:** el espacio es discreto y combinatorio (1.58
  millones de arquitecturas) y no diferenciable — no hay gradiente de
  "cambiar relu por sigmoid". El cruce recombina bloques de decisiones
  que funcionan juntos, la población mantiene diversidad y el elitismo
  nunca pierde la mejor arquitectura.
- **PSO en el ciclo 2:** el problema es continuo y de alta dimensión
  (833 pesos). PSO mueve las soluciones con velocidad e inercia,
  combinando exploración y explotación, y es robusto con presupuesto
  fijo. Un GA en continuo desperdicia evaluaciones recombinando
  coordenadas al azar.
- **Por qué el objetivo está en log1p:** N_TOT es extremadamente
  sesgado (mediana 1.37, p99 64.5, máx 1937.7). En mg/L, 72 filas con
  N_TOT > 100 aportan el 65% de la suma de cuadrados en test: el RMSE
  original lo dominan menos del 0.5% de los datos.
- **Por qué no hay fuga:** ninguna columna `N_*` es entrada (N_TOT se
  deriva de las especies de nitrógeno); imputación y escalado se
  ajustan solo en train; la selección de variables usa solo train; el
  test no interviene en ninguna decisión.

## 4. Resultados (los números que hay que saberse)

- **Arquitectura final:** [48, 8], sigmoid, dropout 0.0, normalización
  sí, L1 0, L2 0.01, sesgos sí, salida lineal — **833 parámetros**.
- **Test (bioinspirado):** MAE 4.04, RMSE 16.19, R² 0.229 en escala
  original; **R² log 0.451**.
- **Test (baseline Adam):** MAE 3.56, RMSE 18.68, R² −0.026 en escala
  original; **R² log 0.586**.
- **Comparativa ciclo 2** (misma arquitectura [16, 8], 2,000 evals):
  ACO 0.787 < WOA 0.807 < GWO 0.846 < cGA 0.890 < GA 0.934 < PSO 1.054
  < EHO 1.190 (RMSE val log).
- **Cómputo:** 631 s total; ciclo 1, 592.7 s; 66,000 evaluaciones de
  ciclo 2. Baseline: 22.1 s.

## 5. Cómo explicar el resultado honesto frente al baseline

**No digas:** "ganamos en RMSE (16.19 vs 18.68)".
**Di esto:** "En la escala log, que es la estable y en la que se
entrenó, el baseline es mejor: R² 0.586 contra 0.451. El RMSE original
nos favorece solo por los valores extremos: 72 filas aportan el 65% de
la suma de cuadrados, y el propio baseline pasa de R² 0.483 en
validación a −0.026 en test sin haber cambiado nada — eso prueba que el
RMSE original es inestable. El gradiente usa la derivada, información
direccional por peso; un metaheurístico solo observa el valor de la
función y debe descubrir la dirección por muestreo en 833 dimensiones
con 2,000 evaluaciones. El costo de prescindir del gradiente es real y
lo cuantificamos: ~0.09 de RMSE log y ~0.13 de R² log. El valor del
proyecto está en la búsqueda automática de la arquitectura y en
demostrar que entrenar sin gradiente es posible, no en superar a
Adam."

## 6. Preguntas probables del profesor

**¿Por qué GA en el ciclo 1 y PSO en el ciclo 2?**
El ciclo 1 es discreto y combinatorio (1.58 M de opciones); el GA
recombina bloques de decisiones y mantiene diversidad. El ciclo 2 es
continuo y de alta dimensión; PSO aprovecha la dirección del
movimiento. Ver sección 3.

**¿Por qué PSO si ACO salió mejor en la comparativa?**
PSO fue la elección a priori, justificada por el problema. La
comparativa se hizo justamente para verificarla, y el resultado es un
hallazgo, no un error: ACO generaliza mejor (brecha val−train 0.064
contra 0.234 de PSO). Si se repitiera, el ciclo 2 usaría ACO.

**¿Por qué la red final es tan pequeña ([48, 8])?**
Con presupuesto fijo de ciclo 2, las redes grandes no se entrenan bien
y pierden. El ciclo 1 aprende a proponer arquitecturas entrenables con
2,000 evaluaciones. La parsimonia emerge del presupuesto.

**¿Por qué sigmoid y no relu?**
Bajo este presupuesto, la sigmoide (acotada) es más estable con pesos
buscados al azar que relu, que puede saturar o explotar. El ciclo 1
eligió lo que funcionó, no lo que dice la teoría.

**¿Por qué el R² del baseline es negativo en test?**
Porque en escala original el R² lo dominan los extremos: el baseline
es bueno en el grueso de los datos (R² log 0.586, igual en val y test)
pero falla en las 72 filas extremas del test. No es sobreajuste.

**¿Dónde está la fuga de información? ¿Cómo la evitaron?**
Tres puntos: sin columnas N_* como entrada; imputación/escalado y
selección de variables ajustados solo en train; el test no se usa para
ninguna decisión, solo para la evaluación final.

**¿Qué cambiarías con más cómputo?**
Más generaciones de ciclo 1, ACO en el ciclo 2, submuestra mayor (o
train completo), varias semillas para estimar variabilidad, y
estratificar la partición por rangos de N_TOT.

**¿Cómo se ejecuta?**
`./venv/bin/python main.py` (GA + PSO, semilla 42). Se puede cambiar
algoritmo con `--ciclo1 gwo --ciclo2 woa` y hacer prueba rápida con
`--rapido`. Los resultados se regeneran en `results/`.

## 7. Demo en vivo (si la piden)

1. `cd ~/workspace/topicos-ia-rna && ./venv/bin/python main.py --rapido`
   (termina en ~1 min, presupuestos mínimos).
2. Mostrar `results/metrics.json` y las figuras de convergencia.
3. Mostrar `pipeline.py`: `decodificar()` (ciclo 1) y `entrenar_pesos()`
   (ciclo 2) — ahí se ve el anidamiento en pocas líneas.
