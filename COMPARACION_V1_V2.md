# Comparación v1 (legacy) vs v2 — Tópicos de IA

Dos corridas del mismo pipeline, con la misma semilla (42) y las mismas
particiones 70/15/15. La v1 es la corrida original (resultados en `results/`,
copia intacta en `results_legacy/`). La v2 es la mejora pedida el 10 de
diciembre de 2026 (resultados en `results_v2/`).

> Nota: la v2 se planeó con 100 arquitecturas en el ciclo 1, pero se bajó
> a **50** por el plazo de la defensa (10 dic, 11:00): la corrida de 100 se
> mató a las ~09:40 y se relanzó con 50. Por eso la v2 tiene 50 evaluaciones
> (42 arquitecturas únicas) y no 100.

## Configuración

| | v1 (legacy) | v2 |
|---|---|---|
| Entradas | 8 | 18 |
| Criterio de selección | cobertura >= 0.50, \|corr\| >= 0.05 | cobertura >= 0.30, \|corr\| >= 0.15 |
| Ciclo 1 (arquitectura) | GA | GA |
| Ciclo 2 (pesos) | PSO | ACO |
| Evaluaciones ciclo 1 | 40 (33 únicas) | 50 (42 únicas) |
| Evaluaciones ciclo 2 (total) | 66,000 | 84,000 |
| Submuestra train ciclo 2 | 5,000 filas | 5,000 filas |
| Pesos | [-3, 3] | [-3, 3] |
| Semilla | 42 | 42 |
| Arquitectura final | [48, 8], sigmoid, dropout 0, norm sí, L1 0, L2 0.01, sesgos sí, salida lineal | misma: [48, 8], sigmoid, dropout 0, norm sí, L1 0, L2 0.01, sesgos sí, salida lineal |
| Parámetros del modelo final | 833 | 1,313 |
| Tiempo total | 605.3 s | 2,489.7 s (41.5 min) |
| Tiempo ciclo 1 | 566.7 s | 2,411.6 s |

## Variables de entrada

v1 (8): SDT, COT, pH_CAMPO, CONDUC_CAMPO, DBO_TOT, DQO_TOT, OD_mg/L, OD_%.

v2 (18): conserva 6 de la v1 (SDT, COT, DBO_TOT, DQO_TOT, OD_mg/L, OD_%)
y agrega 12: P_TOT (cob. 0.99, corr 0.51), SAAM (0.56, 0.49),
ORTO_PO4 (0.90, 0.40), COT_SOL (0.88, 0.31), DBO_SOL (0.65, 0.28),
COLOR_VER (0.89, 0.28), TEMP_AGUA (0.66, -0.24), TOX_V_30_UT (0.35, 0.22),
TEMP_AMB (0.99, -0.21), DQO_SOL (0.65, 0.20), TEMP_AGUA_SUP (0.32, -0.16),
CN_TOT (0.48, 0.16). Salen pH_CAMPO (0.070) y CONDUC_CAMPO (0.091) por
quedar bajo el umbral de correlación. P_TOT y ORTO_PO4 son fósforo, no
nitrógeno: no son fuga de información (el N_TOT deriva de especies N_*,
todas excluidas). "Año" (0.088) queda fuera por el umbral y por ser un
índice temporal, no un parámetro fisicoquímico.

## Métricas en test

### Mejor modelo bioinspirado

| Métrica (test) | v1 | v2 | Diferencia |
|---|---|---|---|
| MAE (mg/L) | 4.04 | 3.57 | -0.47 (mejora) |
| RMSE (mg/L) | 16.19 | 15.74 | -0.45 (mejora) |
| R² (escala original) | 0.229 | 0.271 | +0.042 |
| R² log | 0.451 | 0.551 | **+0.100** |
| RMSE val log | 0.709 | 0.638 | -0.071 |

### Baseline convencional (Adam, MLP (32, 16))

| Métrica (test) | v1 | v2 |
|---|---|---|
| MAE (mg/L) | 3.56 | 3.98 |
| RMSE (mg/L) | 18.68 | 81.66 |
| R² (escala original) | -0.026 | -18.61 |
| R² log | 0.586 | 0.691 |

### Comparativa ciclo 2 (arquitectura de referencia [16, 8], 2,000 evals, RMSE val log)

| Algoritmo | v1 | v2 |
|---|---|---|
| PSO | 1.054 | 2.254 |
| ACO | **0.787** | 4.095 |
| GWO | 0.846 | 2.329 |
| WOA | 0.807 | 0.904 |
| EHO | 1.190 | 1.392 |
| GA | 0.934 | 4.529 |
| cGA | 0.890 | **0.867** |

## Interpretación

**1. La v2 sí mejoró el modelo bioinspirado.** El R² log en test subió de
0.451 a 0.551 (+0.10), el MAE bajó de 4.04 a 3.57 y el R² original de 0.229
a 0.271. La mejora viene sobre todo de las variables nuevas: P_TOT, SAAM y
ORTO_PO4 son las correlaciones más fuertes con el objetivo (0.51, 0.49 y
0.40), muy por encima de las 8 originales (máximo 0.40). La arquitectura
ganadora es la misma ([48, 8], sigmoid), pero con 18 entradas tiene 1,313
parámetros en lugar de 833.

**2. El baseline también mejoró en log, pero sus métricas en escala original
se rompieron.** Su R² log subió de 0.586 a 0.691 (sigue mejor que el modelo
bioinspirado, como en la v1), pero su RMSE original pasó de 18.68 a 81.66 y
su R² original a -18.61. Eso pasa porque el baseline se entrena en escala
log y al invertir con `expm1` unas pocas predicciones extremas se amplifican
y dominan el RMSE original. Por eso la comparación honesta es en escala log:
ahí la brecha bioinspirado vs baseline es casi igual en ambas corridas
(v1: 0.451 vs 0.586; v2: 0.551 vs 0.691).

**3. El ranking de entrenadores se invirtió, y eso es un hallazgo, no un
error.** En la v1, ACO era el mejor entrenador (0.787); en la v2 es el
segundo peor (4.095) y el mejor es cGA (0.867). La causa es el sobreajuste
a la submuestra de 5,000 filas: con 18 entradas la arquitectura de
referencia tiene 449 parámetros (antes 289) y los algoritmos que más
ajustan el train son los que peor generalizan — ACO pasa de 0.764 en train
a 4.095 en validación, GA de 0.801 a 4.529, PSO de 0.719 a 2.254 — mientras
cGA (0.774 → 0.867) y WOA (0.874 → 0.904) generalizan bien. El modelo
ganador del anidado no sufre esto porque su aptitud en el ciclo 1 ES el
RMSE en validación (train 0.641 vs val 0.638, sin brecha).

**4. El costo se multiplicó por 4.** La v2 tardó 2,489.7 s contra 605.3 s
de la v1: ACO es más lento que PSO por arquitectura, hay más parámetros
por evaluar y se probaron 50 arquitecturas en lugar de 40. Es el precio de
la mejora y un dato más para el análisis crítico.

**En resumen:** más variables con señal real + ACO en el ciclo 2 + más
arquitecturas = mejor modelo (R² log 0.451 → 0.551), al costo de 4x más
cómputo y de un ranking de entrenadores que cambia cuando crece la
dimensión, porque el sobreajuste a la submuestra de entrenamiento se vuelve
el factor dominante en la comparativa.
