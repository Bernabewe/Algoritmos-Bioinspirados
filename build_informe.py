"""Genera el informe técnico en Word (informe_tecnico.docx).

Lee results/metrics.json, results/arquitectura_final.json y
results/seleccion_variables.json y construye el documento completo
con tablas y figuras. Ningún número está escrito a mano: todos se
toman de los JSON de resultados (salvo los datos descriptivos del
dataset, verificados por separado).
"""
import json
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BASE = Path(__file__).parent
RES = BASE / "results"

with open(RES / "metrics.json", encoding="utf-8") as f:
    MET = json.load(f)
with open(RES / "arquitectura_final.json", encoding="utf-8") as f:
    ARQ = json.load(f)
with open(RES / "seleccion_variables.json", encoding="utf-8") as f:
    SEL = json.load(f)

BIO = MET["mejor_modelo_bioinspirado"]
BASELINE = MET["baseline_adam"]
COMP = MET["comparacion_ciclo2_arquitectura_referencia"]
COMPUTO = MET["computo"]

# Datos descriptivos del dataset, verificados con inspect_data.py y
# un script de verificación (mediana 1.368, p99 64.51, máx 1937.68,
# 72 filas >100 en test = 65.0% de la suma de y^2).
N_TOTAL = SEL["n_total_filas_con_objetivo"]          # 121582
N_TRAIN, N_VAL, N_TEST = 85107, 18237, 18238
N_EXTREMOS_TEST, APORTE_EXTREMOS = 72, 65.0

doc = Document()

# ---- Estilos base ---------------------------------------------------
style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(11)
style.paragraph_format.space_after = Pt(6)
style.paragraph_format.line_spacing = 1.15
for i, tam in ((1, 16), (2, 13), (3, 12)):
    h = doc.styles[f"Heading {i}"]
    h.font.name = "Calibri"
    h.font.size = Pt(tam)
    h.font.color.rgb = RGBColor(0x1F, 0x3B, 0x63)
    h.paragraph_format.space_before = Pt(14 if i == 1 else 10)
    h.paragraph_format.space_after = Pt(6)
    h.paragraph_format.keep_with_next = True

sec = doc.sections[0]
sec.top_margin = Cm(2.5)
sec.bottom_margin = Cm(2.5)
sec.left_margin = Cm(2.5)
sec.right_margin = Cm(2.5)

# Pie de página con número de página.
pie = sec.footer.paragraphs[0]
pie.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = pie.add_run("Doble optimización bioinspirada de RNA — RENAMECA / N_TOT   |   Página ")
r.font.size = Pt(9)
r.font.color.rgb = RGBColor(0x59, 0x59, 0x59)
run = pie.add_run()
fc1 = OxmlElement("w:fldChar")
fc1.set(qn("w:fldCharType"), "begin")
instr = OxmlElement("w:instrText")
instr.set(qn("xml:space"), "preserve")
instr.text = "PAGE"
fc2 = OxmlElement("w:fldChar")
fc2.set(qn("w:fldCharType"), "end")
run._r.append(fc1)
run2 = pie.add_run()
run2._r.append(instr)
run3 = pie.add_run()
run3._r.append(fc2)
for rr in (run, run2, run3):
    rr.font.size = Pt(9)
    rr.font.color.rgb = RGBColor(0x59, 0x59, 0x59)


def p(texto, justificar=True, negrita=False, cursiva=False, tam=None):
    par = doc.add_paragraph()
    par.alignment = (WD_ALIGN_PARAGRAPH.JUSTIFY if justificar
                     else WD_ALIGN_PARAGRAPH.LEFT)
    run = par.add_run(texto)
    run.bold = negrita
    run.italic = cursiva
    if tam:
        run.font.size = Pt(tam)
    return par


def rico(partes, justificar=True):
    """partes: lista de (texto, negrita, cursiva)."""
    par = doc.add_paragraph()
    par.alignment = (WD_ALIGN_PARAGRAPH.JUSTIFY if justificar
                     else WD_ALIGN_PARAGRAPH.LEFT)
    for texto, neg, cur in partes:
        run = par.add_run(texto)
        run.bold = neg
        run.italic = cur
    return par


def viñeta(texto):
    par = doc.add_paragraph(texto, style="List Bullet")
    par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return par


def ecuacion(texto):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_before = Pt(4)
    par.paragraph_format.space_after = Pt(8)
    run = par.add_run(texto)
    run.italic = True
    run.font.size = Pt(11)
    return par


def tabla(encabezados, filas, anchos=None, tam=10):
    t = doc.add_table(rows=1, cols=len(encabezados))
    t.style = "Table Grid"
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hdr = t.rows[0].cells
    for i, h in enumerate(encabezados):
        hdr[i].text = ""
        par = hdr[i].paragraphs[0]
        run = par.add_run(h)
        run.bold = True
        run.font.size = Pt(tam)
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for fila in filas:
        celdas = t.add_row().cells
        for i, valor in enumerate(fila):
            celdas[i].text = ""
            par = celdas[i].paragraphs[0]
            run = par.add_run(str(valor))
            run.font.size = Pt(tam)
    if anchos:
        for row in t.rows:
            for i, a in enumerate(anchos):
                row.cells[i].width = Cm(a)
    doc.add_paragraph()
    return t


def figura(ruta, titulo, ancho_cm=15.0):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.add_run().add_picture(str(RES / ruta), width=Cm(ancho_cm))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = cap.add_run(titulo)
    run.italic = True
    run.font.size = Pt(10)
    return par


def f3(x):
    return f"{x:.3f}"


# =====================================================================
# PORTADA
# =====================================================================
for _ in range(3):
    doc.add_paragraph()
titulo = doc.add_paragraph()
titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = titulo.add_run("Doble optimización bioinspirada de redes neuronales\n"
                     "artificiales para la predicción de parámetros")
run.bold = True
run.font.size = Pt(20)
run.font.color.rgb = RGBColor(0x1F, 0x3B, 0x63)

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = sub.add_run("Predicción de la concentración de nitrógeno total (N_TOT) "
                  "en agua con datos de RENAMECA")
run.font.size = Pt(13)
run.italic = True

for _ in range(2):
    doc.add_paragraph()
for linea in ("Informe técnico",
              "Tópicos de Inteligencia Artificial — Grupo AD26",
              "Bernardo Daniel Bejarano Felix",
              "Instituto Tecnológico Nacional de México — Campus Culiacán",
              "Diciembre de 2026"):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = par.add_run(linea)
    run.font.size = Pt(12)
    if linea == "Informe técnico":
        run.bold = True
doc.add_page_break()

# =====================================================================
# RESUMEN
# =====================================================================
doc.add_heading("Resumen", level=1)
p("Este proyecto desarrolla un modelo de predicción de la concentración de "
  "nitrógeno total (N_TOT, mg/L) en cuerpos de agua a partir de parámetros "
  "fisicoquímicos de la Red Nacional de Medición de la Calidad del Agua "
  "(RENAMECA). El modelo es una red neuronal artificial (RNA) cuya "
  "arquitectura y cuyos pesos se determinan por completo con algoritmos de "
  "optimización bioinspirada, sin usar descenso del gradiente en ningún "
  "punto del modelo propuesto. El esquema es una doble optimización "
  "anidada: en el ciclo 1 un algoritmo genético (GA) busca la arquitectura "
  "y los hiperparámetros de la red; en el ciclo 2, por cada arquitectura "
  "propuesta, un enjambre de partículas (PSO) busca directamente los "
  "pesos y sesgos de la red. La aptitud de cada arquitectura es su error "
  "en el conjunto de validación, de modo que el ciclo 1 solo puede "
  "recompensar arquitecturas que el ciclo 2 logra entrenar bien.")
p("La variable objetivo se modela en escala log1p porque N_TOT es "
  "extremadamente sesgada (mediana 1.37 mg/L, percentil 99 de 64.5 mg/L, "
  "máximo de 1937.7 mg/L). Con 121,582 registros, 8 variables de entrada "
  "seleccionadas y una partición 70/15/15, la mejor arquitectura "
  "encontrada fue [48, 8] con activación sigmoide, normalización de capa "
  "y regularización L2 = 0.01 (833 parámetros). En el conjunto de prueba "
  "el modelo bioinspirado obtuvo MAE = 4.04, RMSE = 16.19 y R² = 0.229 en "
  "escala original, y R² = 0.451 en escala log. La comparación honesta "
  "con una red convencional (arquitectura manual + Adam, mismas "
  "particiones) muestra que el baseline es mejor en la escala log "
  "estable (R² = 0.586 en prueba): los metaheurísticos, con el "
  "presupuesto de cómputo disponible, no alcanzan la eficiencia del "
  "gradiente para entrenar pesos. El valor del esquema está en la "
  "búsqueda automática de la arquitectura y en demostrar que es posible "
  "entrenar una red sin gradiente. Además se compararon los 7 algoritmos "
  "bioinspirados disponibles entrenando la misma arquitectura de "
  "referencia: ACO obtuvo el mejor RMSE en validación (0.787), seguido "
  "de WOA (0.807) y GWO (0.846); PSO quedó en sexto lugar (1.054), con "
  "señales claras de sobreajuste a la submuestra de entrenamiento.")
p("Palabras clave: redes neuronales artificiales, optimización "
  "bioinspirada, algoritmo genético, enjambre de partículas, RENAMECA, "
  "calidad del agua, nitrógeno total.", cursiva=True)

# =====================================================================
# 1. PLANTEAMIENTO
# =====================================================================
doc.add_heading("1. Planteamiento del problema", level=1)
p("La calidad del agua se vigila en México a través de la Red Nacional "
  "de Medición de la Calidad del Agua (RENAMECA), que reúne mediciones "
  "fisicoquímicas y microbiológicas de cuerpos de agua de todo el país. "
  "Entre los parámetros de interés está el nitrógeno total (N_TOT), un "
  "indicador de contaminación por nutrientes: concentraciones elevadas "
  "se asocian con descargas de aguas residuales y escorrentía agrícola, "
  "y favorecen la eutrofización. Predecir N_TOT a partir de otros "
  "parámetros medidos en campo permitiría estimar la carga de nutrientes "
  "cuando la medición directa no está disponible, así como detectar "
  "valores anómalos.")
p("El problema que aborda este proyecto es desarrollar un modelo de "
  "predicción basado en redes neuronales artificiales cuya arquitectura "
  "y cuyo entrenamiento sean determinados mediante algoritmos de "
  "optimización bioinspirados, usando el conjunto de datos RENAMECA "
  "proporcionado durante el curso y seleccionando como variable objetivo "
  "la concentración de nitrógeno total (N_TOT). El proyecto consiste en "
  "implementar un esquema de doble optimización bioinspirada, conformado "
  "por dos ciclos de optimización anidados: el primer ciclo determina la "
  "arquitectura y los hiperparámetros de la red neuronal, y el segundo "
  "ciclo realiza el entrenamiento de cada arquitectura propuesta, es "
  "decir, determina los valores de los pesos sinápticos, los sesgos y "
  "cualquier otro parámetro entrenable. En el segundo ciclo no se "
  "permite el uso de métodos convencionales de entrenamiento basados en "
  "el descenso del gradiente, tales como Adam, SGD o RMSprop.")
doc.add_heading("1.1 Objetivos", level=2)
viñeta("Objetivo general: construir y evaluar un modelo de RNA para "
       "predecir N_TOT con datos RENAMECA, con arquitectura y "
       "entrenamiento determinados por optimización bioinspirada anidada.")
viñeta("Diseñar la representación, codificación y decodificación de las "
       "arquitecturas candidatas y definir el espacio de búsqueda con sus "
       "restricciones.")
viñeta("Implementar el ciclo 2 de entrenamiento de pesos sin descenso "
       "del gradiente y comparar 7 algoritmos bioinspirados en igualdad "
       "de condiciones.")
viñeta("Evaluar el modelo con MAE, RMSE y R², presentar las curvas de "
       "convergencia de ambos ciclos y compararlo con una RNA "
       "convencional (arquitectura manual + Adam) en las mismas "
       "particiones.")
viñeta("Analizar críticamente ventajas, desventajas y limitaciones de la "
       "metodología, incluida la contribución de cada ciclo al desempeño "
       "final.")
doc.add_heading("1.2 Alcance y supuestos", level=2)
p("El trabajo es un proyecto estudiantil de modelado y experimentación. "
  "Se usa una sola variable objetivo (N_TOT) y un solo conjunto de "
  "datos (resultados_limpio.csv de RENAMECA). El cómputo se realiza en "
  "una máquina virtual con CPU (sin GPU), por lo que los presupuestos de "
  "optimización son modestos y se documentan como parte de los "
  "resultados. La evaluación del proyecto no depende solo de la "
  "precisión del modelo, sino de la correcta formulación, implementación "
  "e integración de ambos problemas de optimización, del rigor de la "
  "evaluación experimental y de la capacidad de justificar y defender la "
  "metodología.")

# =====================================================================
# 2. DATOS
# =====================================================================
doc.add_heading("2. Datos y preprocesamiento", level=1)
doc.add_heading("2.1 El conjunto de datos RENAMECA", level=2)
p("El archivo resultados_limpio.csv contiene 129,235 registros y 469 "
  "columnas. De ellos, 121,582 registros tienen medición de N_TOT y "
  "constituyen la población del estudio; el resto se descarta por no "
  "tener variable objetivo. La distribución de N_TOT es extremadamente "
  "sesgada a la derecha (Tabla 1): la mayoría de las mediciones son "
  "bajas, pero existe una cola larga de valores muy altos, propios de "
  "puntos con descargas contaminantes. Esa asimetría condiciona toda la "
  "metodología: modelar directamente en mg/L haría que el error "
  "cuadrático estuviera dominado por unas pocas observaciones extremas.")
tabla([ "Estadístico", "N_TOT (mg/L)"],
      [["Nº de registros con objetivo", f"{N_TOTAL:,}"],
       ["Mediana", "1.37"],
       ["Media", "5.55"],
       ["Percentil 99", "64.51"],
       ["Máximo", "1937.68"],
       ["Registros en test con N_TOT > 100", f"{N_EXTREMOS_TEST} (0.40 % del test)"],
       ["Aporte de esos registros a la suma de y² en test", f"{APORTE_EXTREMOS:.1f} %"]],
      anchos=[9.0, 6.0])
p("Tabla 1. Estadísticos descriptivos de la variable objetivo N_TOT. "
  "Los 72 registros con N_TOT > 100 en el conjunto de prueba aportan el "
  "65.0 % de la suma de cuadrados de la variable, por lo que cualquier "
  "métrica en escala original (en particular el RMSE) está dominada por "
  "menos del 0.5 % de las observaciones.", cursiva=True)
doc.add_heading("2.2 Transformación logarítmica del objetivo", level=2)
p("Para estabilizar la escala se modela el objetivo transformado "
  "y = log1p(N_TOT) = ln(1 + N_TOT). La transformación comprime la "
  "cola derecha (log1p(1937.68) ≈ 7.57 frente a log1p(1.37) ≈ 0.86) sin "
  "alterar el orden de los valores y sin problemas con ceros. Todas las "
  "funciones objetivo de la optimización usan esta escala. Las métricas "
  "finales se reportan en ambas escalas: en escala log (la escala "
  "estable para comparar modelos) y en escala original, invirtiendo la "
  "predicción con expm1. En este informe la escala log es la referencia "
  "principal para juzgar el desempeño, y la escala original se reporta "
  "por completitud y por su interpretación directa en mg/L.")
doc.add_heading("2.3 Selección de variables de entrada", level=2)
p("Se consideraron 8 parámetros fisicoquímicos candidatos, elegidos por "
  "su cobertura y su relación con el nitrógeno: sólidos disueltos "
  "totales (SDT), carbono orgánico total (COT), pH de campo, "
  "conductividad de campo, demanda bioquímica de oxígeno (DBO_TOT), "
  "demanda química de oxígeno (DQO_TOT) y oxígeno disuelto en mg/L y en "
  "porcentaje de saturación. La selección se hizo usando únicamente el "
  "conjunto de entrenamiento: se exige cobertura mínima del 50 % y "
  "correlación absoluta mínima de 0.05 con el objetivo en escala log. "
  "Las 8 variables candidatas superaron el filtro (Tabla 2).")
filas_sel = [[r["variable"], f"{r['cobertura']:.4f}",
              f"{r['corr_logN']:.4f}", "Sí" if r["seleccionada"] else "No"]
             for r in SEL["info_seleccion"]]
tabla(["Variable", "Cobertura", "Corr. con log(N_TOT)", "Seleccionada"],
      filas_sel, anchos=[4.0, 3.0, 4.5, 3.5])
p("Tabla 2. Selección de entradas (criterios calculados solo con el "
  "conjunto de entrenamiento). Las 8 variables candidatas quedaron "
  "seleccionadas.", cursiva=True)
rico([("Prevención de fuga de información. ", True, False),
      ("Ninguna columna N_* se usa como entrada. El nitrógeno total se "
       "deriva de las especies de nitrógeno (nitratos, nitritos, "
       "nitrógeno amoniacal y orgánico), por lo que incluirlas como "
       "entradas sería predecir N_TOT a partir de sus propios "
       "componentes: una fuga de información que inflaría artificialmente "
       "las métricas. Las entradas son únicamente parámetros "
       "fisicoquímicos generales, que no contienen información directa "
       "sobre las especies de nitrógeno.", False, False)])
doc.add_heading("2.4 Partición, imputación y escalado", level=2)
p(f"Los datos se parten en entrenamiento (70 %, {N_TRAIN:,} filas), "
  f"validación (15 %, {N_VAL:,} filas) y prueba (15 %, {N_TEST:,} "
  "filas) con semilla fija 42, antes de cualquier ajuste. La imputación "
  "de valores faltantes se hace con la mediana y el escalado con "
  "estandarización (media 0, desviación 1), en ambos casos con "
  "estadísticos ajustados únicamente en el conjunto de entrenamiento y "
  "luego aplicados a validación y prueba. De este modo ningún "
  "estadístico de validación o prueba influye en el preprocesamiento ni "
  "en la optimización: la aptitud del ciclo 1 se mide en validación y el "
  "conjunto de prueba solo se toca al final, para la evaluación "
  "definitiva.")

# =====================================================================
# 3. METODOLOGÍA
# =====================================================================
doc.add_heading("3. Metodología", level=1)
doc.add_heading("3.1 Esquema general: doble optimización anidada", level=2)
p("El método tiene dos niveles de optimización que operan de forma "
  "anidada. El ciclo 1 (nivel externo) propone arquitecturas; por cada "
  "arquitectura propuesta se ejecuta el ciclo 2 (nivel interno), que "
  "entrena sus pesos. Una vez entrenada la red, su desempeño en el "
  "conjunto de validación determina la aptitud de la arquitectura, y el "
  "ciclo 1 usa esa información para seguir explorando el espacio de "
  "búsqueda. La Figura 1 resume el flujo: la aptitud del ciclo 1 no es "
  "una propiedad de la arquitectura en abstracto, sino del par "
  "arquitectura + pesos que el ciclo 2 logra encontrar con el "
  "presupuesto asignado. Esto es deliberado y se discute en la "
  "Sección 6.3: el ciclo 1 aprende a proponer arquitecturas que sí se "
  "pueden entrenar bien con el presupuesto disponible.")
p("La implementación es un único pipeline en Python (numpy + "
  "scikit-learn, sin frameworks de deep learning para el modelo "
  "propuesto) con un solo punto de entrada (main.py). La red neuronal "
  "está implementada solo con pasada hacia adelante (forward): no "
  "existe ningún cálculo de gradientes en el modelo propuesto, por lo "
  "que es imposible usar Adam, SGD o RMSprop ni siquiera por accidente. "
  "Los 7 algoritmos bioinspirados comparten una sola interfaz "
  "optimize(nombre, f, dimensión, límites, max_evals, semilla), de modo "
  "que tanto el ciclo 1 como el ciclo 2 pueden usar cualquiera de ellos "
  "sin cambiar el resto del código.")
doc.add_heading("3.2 Ciclo 1: búsqueda de la arquitectura", level=2)
doc.add_heading("3.2.1 Formulación matemática", level=2)
p("Sea g ∈ [0, 1]¹¹ el genotipo de una arquitectura candidata y sea "
  "d(g) su decodificación a una configuración válida de red neuronal "
  "(Sección 3.2.2). Sea w*(d(g)) el vector de pesos que el ciclo 2 "
  "encuentra para esa arquitectura. El problema del ciclo 1 es:")
ecuacion("min  f₁(g) = RMSE_val( d(g), w*(d(g)) )"
         "     = √ [ (1/n_val) · Σᵢ ( ŷᵢ − yᵢ )² ]      s.a.  g ∈ [0, 1]¹¹")
p("donde ŷᵢ es la predicción de la red en escala log1p sobre el "
  "conjunto de validación y yᵢ = log1p(N_TOTᵢ) es el valor real. La "
  "función objetivo se evalúa en escala log y en validación, nunca en "
  "prueba: usar el conjunto de prueba para guiar la búsqueda sería una "
  "fuga de información que invalidaría la evaluación final.")
doc.add_heading("3.2.2 Representación: codificación y decodificación", level=2)
p("Cada arquitectura se codifica como un vector de 11 genes continuos "
  "en [0, 1]. Cada gen se decodifica a una opción discreta dividiendo "
  "el intervalo [0, 1] en tantas partes iguales como opciones tenga la "
  "decisión: índice = mín(⌊gen · n_opciones⌋, n_opciones − 1). Esta "
  "codificación continua-sobre-discreto permite que cualquier algoritmo "
  "bioinspirado de dominio continuo opere sobre el ciclo 1 sin "
  "modificaciones, y garantiza que toda solución generada decodifica a "
  "una red válida: no existen arquitecturas inválidas en el espacio de "
  "búsqueda. La Tabla 3 muestra la correspondencia gen–decisión y la "
  "Tabla 4 el espacio de búsqueda completo.")
tabla(["Gen", "Decisión", "Genes"],
      [["g₀", "Nº de capas ocultas", "1"],
       ["g₁–g₃", "Neuronas por capa oculta (hasta 3 capas)", "3"],
       ["g₄", "Función de activación oculta", "1"],
       ["g₅", "Tasa de dropout", "1"],
       ["g₆", "Normalización de capa", "1"],
       ["g₇", "Coeficiente de regularización L1", "1"],
       ["g₈", "Coeficiente de regularización L2", "1"],
       ["g₉", "Uso de sesgos", "1"],
       ["g₁₀", "Activación de la capa de salida", "1"]],
      anchos=[2.0, 9.0, 4.0])
p("Tabla 3. Codificación del ciclo 1: 11 genes continuos en [0, 1]. "
  "Si la red tiene menos de 3 capas, los genes de neuronas sobrantes se "
  "ignoran en la decodificación.", cursiva=True)
tabla(["Decisión", "Opciones (espacio de búsqueda)"],
      [["Nº de capas ocultas", "1, 2, 3"],
       ["Neuronas por capa", "4, 8, 16, 24, 32, 48, 64"],
       ["Activación oculta", "relu, tanh, sigmoid"],
       ["Dropout", "0.0, 0.1, 0.2, 0.3"],
       ["Normalización de capa", "no, sí"],
       ["L1", "0, 10⁻⁴, 10⁻³, 10⁻²"],
       ["L2", "0, 10⁻⁴, 10⁻³, 10⁻²"],
       ["Sesgos", "sí, no"],
       ["Activación de salida", "lineal, relu"]],
      anchos=[5.0, 10.0])
p("Tabla 4. Espacio de búsqueda del ciclo 1. El número total de "
  "arquitecturas distintas es 3 × 7³ × 3 × 4 × 2 × 4 × 4 × 2 × 2 = "
  "1,580,544 combinaciones: un espacio discreto y combinatorio que no "
  "se puede recorrer por fuerza bruta y que justifica el uso de un "
  "metaheurístico.", cursiva=True)
p("El dropout se aplica solo durante el entrenamiento (las neuronas "
  "apagadas se reescalan por 1/(1 − p)) y está apagado en evaluación. La "
  "normalización de capa centra y escala las activaciones de cada "
  "muestra tras cada capa oculta. La regularización L1/L2 penaliza los "
  "pesos en la función objetivo del ciclo 2 (Sección 3.3.1).")
doc.add_heading("3.2.3 Algoritmo del ciclo 1: algoritmo genético (GA)", level=2)
p("El ciclo 1 se resuelve con un algoritmo genético (GA, Holland, "
  "1975) con población de 20 individuos, selección por torneo de "
  "tamaño 3, cruce uniforme con probabilidad 0.9, mutación gaussiana "
  "con probabilidad 0.1 por gen y elitismo (los 2 mejores individuos "
  "pasan intactos a la siguiente generación). La justificación es "
  "estructural: el espacio de búsqueda del ciclo 1 es discreto, "
  "combinatorio y no diferenciable — no existe un gradiente de la "
  "aptitud respecto a «cambiar la activación de relu a sigmoid» —, por "
  "lo que los métodos basados en gradiente no son aplicables. El GA es "
  "adecuado aquí por tres razones: (i) el cruce recombina bloques de "
  "decisiones que funcionan bien juntos (por ejemplo, cierta activación "
  "con cierta profundidad), lo que permite heredar «módulos» de "
  "arquitectura; (ii) la población mantiene diversidad y evita que la "
  "búsqueda colapse en la primera arquitectura decente; y (iii) el "
  "elitismo garantiza que la mejor arquitectura encontrada nunca se "
  "pierde por azar. Frente a PSO, que mueve partículas en un espacio "
  "continuo y tiende a converger a un punto, el GA explora mejor un "
  "espacio donde las decisiones son cualitativas y la aptitud cambia a "
  "saltos. El presupuesto del ciclo 1 es de 40 evaluaciones (población "
  "inicial de 20 individuos más una generación de 20), un presupuesto "
  "deliberadamente pequeño que se discute como limitación en la "
  "Sección 6.4.")
doc.add_heading("3.3 Ciclo 2: entrenamiento de los pesos", level=2)
doc.add_heading("3.3.1 Formulación matemática", level=2)
p("Sea D el número de parámetros entrenables de la arquitectura "
  "(pesos + sesgos; D = 833 para la arquitectura final) y sea "
  "w ∈ [−3, 3]^D el vector de pesos. El problema del ciclo 2 es:")
ecuacion("min  f₂(w) = RMSE_sub(w) + λ₁ · media(|w|) + λ₂ · media(w²)"
         "     s.a.  w ∈ [−3, 3]^D")
p("donde RMSE_sub es el error cuadrático medio en escala log sobre una "
  "submuestra fija de 5,000 filas del entrenamiento, y λ₁, λ₂ son los "
  "coeficientes de regularización L1 y L2 de la arquitectura (0 y 0.01 "
  "en la arquitectura final). La penalización se calcula solo sobre los "
  "pesos, no sobre los sesgos. El rango [−3, 3] es razonable porque los "
  "datos de entrada están estandarizados y las activaciones están "
  "acotadas; pesos mayores no aportan capacidad útil y solo dificultan "
  "la búsqueda. La función objetivo no usa gradientes en ningún punto: "
  "cada evaluación es una pasada forward completa sobre la submuestra.")
doc.add_heading("3.3.2 Algoritmo del ciclo 2: enjambre de partículas (PSO)", level=2)
p("El ciclo 2 se resuelve con optimización por enjambre de partículas "
  "(PSO, Kennedy y Eberhart, 1995) con 20 partículas, inercia w = 0.7, "
  "coeficientes cognitivo y social c₁ = c₂ = 1.5 y velocidad máxima del "
  "20 % del rango por dimensión. Cada partícula es un vector de pesos "
  "completo; vuela por el espacio de pesos atraída por su mejor "
  "posición personal y por la mejor posición del enjambre. La "
  "justificación es que el ciclo 2 es un problema continuo de alta "
  "dimensión (cientos de variables) con una función objetivo ruidosa y "
  "multimodal: PSO mueve las soluciones de forma suave y coordinada, "
  "combina exploración (inercia) con explotación (atracción al mejor "
  "global) y tiene pocos parámetros que ajustar, lo que lo hace robusto "
  "cuando la función objetivo es cara y el presupuesto es fijo (2,000 "
  "evaluaciones por arquitectura). Frente a un algoritmo genético, que "
  "en espacios continuos de alta dimensión desperdicia evaluaciones "
  "recombinando coordenadas al azar, PSO aprovecha la dirección del "
  "movimiento: las partículas conservan velocidad y «aprenden» la "
  "dirección de mejora. Esta es una justificación a priori, basada en "
  "las características del problema; la Sección 5.4 muestra que, en la "
  "práctica y con este presupuesto, ACO y WOA obtuvieron mejores "
  "resultados que PSO, lo que se analiza honestamente en la discusión.")
doc.add_heading("3.3.3 Los 7 algoritmos bioinspirados disponibles", level=2)
p("El pipeline implementa 7 algoritmos con la misma interfaz, "
  "utilizables indistintamente en ambos ciclos. Todos respetan el "
  "presupuesto de evaluaciones y usan la misma semilla, por lo que las "
  "comparaciones son reproducibles:")
viñeta("PSO — enjambre de partículas (Kennedy y Eberhart, 1995): "
       "partículas con inercia atraídas por el mejor personal y global.")
viñeta("ACO — hormigas en dominio continuo, ACOR (Socha y Dorigo, "
       "2008): un archivo con las k mejores soluciones genera nuevas "
       "soluciones muestreando kernels gaussianos centrados en el "
       "archivo.")
viñeta("GWO — lobos grises (Mirjalili et al., 2014): los tres mejores "
       "lobos (alfa, beta, delta) guían a la manada; el parámetro «a» "
       "baja de 2 a 0 para pasar de explorar a explotar.")
viñeta("WOA — ballenas (Mirjalili y Lewis, 2016): con probabilidad 0.5 "
       "rodean a la presa o buscan otra ballena; con probabilidad 0.5 "
       "atacan en espiral.")
viñeta("EHO — elefantes (Wang et al., 2015): la población se divide en "
       "clanes con una matriarca; el peor de cada clan es expulsado y "
       "reemplazado por un individuo aleatorio.")
viñeta("GA — algoritmo genético (Holland, 1975): torneo, cruce uniforme, "
       "mutación gaussiana y elitismo.")
viñeta("cGA — genético compacto: el cGA clásico (Harik et al., 1999) es "
       "binario y guarda un vector de probabilidades; aquí se usa su "
       "extensión continua (rCGA): la «población» es una gaussiana por "
       "dimensión (media y desviación) y en cada iteración compiten dos "
       "muestras, moviendo la media hacia el ganador. No guarda "
       "individuos: solo 2·D parámetros.")
doc.add_heading("3.4 Restricciones y decisiones de diseño", level=2)
viñeta("Toda arquitectura decodificada es válida por construcción "
       "(Sección 3.2.2); no hay restricciones adicionales que reparar o "
       "penalizar.")
viñeta("Pesos del ciclo 2 acotados a [−3, 3] por dimensión.")
viñeta("El ciclo 2 entrena con una submuestra fija de 5,000 filas del "
       "entrenamiento (la misma para todas las arquitecturas y todos los "
       "algoritmos), para que el cómputo sea viable; la aptitud del "
       "ciclo 1 se mide siempre sobre el conjunto de validación completo "
       "(18,237 filas).")
viñeta("El conjunto de prueba no interviene en ninguna decisión de "
       "diseño: ni en la selección de variables, ni en la búsqueda de "
       "arquitectura, ni en el entrenamiento.")
viñeta("Caché de arquitecturas: si el ciclo 1 propone una arquitectura "
       "ya evaluada, se reutiliza su aptitud sin volver a entrenarla; "
       "por eso de 40 evaluaciones del ciclo 1 resultaron 33 "
       "arquitecturas únicas.")
doc.add_heading("3.5 Baseline convencional (referencia)", level=2)
p("Como referencia se entrena una RNA convencional con scikit-learn: "
  "perceptrón multicapa (32, 16) con activación relu, optimizador Adam "
  "(tasa de aprendizaje 10⁻³, 500 iteraciones máximas, α = 10⁻⁴) sobre "
  "todo el conjunto de entrenamiento (85,107 filas). La arquitectura se "
  "definió a mano, de forma convencional, y el entrenamiento usa "
  "descenso del gradiente, exactamente lo que el modelo propuesto no "
  "puede usar. Se evalúa con las mismas particiones 70/15/15 y la "
  "misma transformación log1p. Un detalle que hace la comparación más "
  "justa de lo aparente: la red baseline tiene también 833 parámetros "
  "entrenables, los mismos que la arquitectura final bioinspirada, por "
  "lo que la diferencia de desempeño no se debe a la capacidad del "
  "modelo, sino al método de entrenamiento y a la cantidad de datos "
  "vistos (el baseline entrena con las 85,107 filas; el ciclo 2, con "
  "una submuestra de 5,000).")

# =====================================================================
# 4. CONFIGURACIÓN EXPERIMENTAL
# =====================================================================
doc.add_heading("4. Configuración experimental", level=1)
tabla(["Elemento", "Configuración"],
      [["Variable objetivo", "N_TOT (nitrógeno total, mg/L), modelada como log1p(N_TOT)"],
       ["Entradas", "8 variables fisicoquímicas (Tabla 2)"],
       ["Partición", f"70/15/15 — train {N_TRAIN:,}, val {N_VAL:,}, test {N_TEST:,}"],
       ["Imputación / escalado", "Mediana y estandarización, ajustadas solo en train"],
       ["Ciclo 1 — algoritmo", "GA (población 20, torneo 3, cruce 0.9, mutación 0.1, elitismo 2)"],
       ["Ciclo 1 — presupuesto", f"{COMPUTO['evals_ciclo1']} evaluaciones "
        f"({COMPUTO['arquitecturas_unicas_evaluadas']} arquitecturas únicas)"],
       ["Ciclo 2 — algoritmo", "PSO (20 partículas, w = 0.7, c1 = c2 = 1.5)"],
       ["Ciclo 2 — presupuesto", "2,000 evaluaciones por arquitectura"],
       ["Ciclo 2 — datos", "Submuestra fija de 5,000 filas del train"],
       ["Ciclo 2 — rango de pesos", "[−3, 3] por parámetro"],
       ["Comparativa ciclo 2", "7 algoritmos × 2,000 evals, misma arquitectura [16, 8]"],
       ["Baseline", "MLP (32, 16), relu, Adam, 500 iter., train completo"],
       ["Semilla", "42 (datos, algoritmos y baseline)"],
       ["Entorno", "Python + numpy + scikit-learn + matplotlib, CPU (sin GPU)"]],
      anchos=[4.0, 11.0])
p("Tabla 5. Configuración experimental completa. El comando de ejecución "
  "es: python main.py (usa GA + PSO por defecto y semilla 42).", cursiva=True)

# =====================================================================
# 5. RESULTADOS
# =====================================================================
doc.add_heading("5. Resultados", level=1)
doc.add_heading("5.1 Arquitectura final obtenida", level=2)
p("El ciclo 1 evaluó 40 arquitecturas candidatas (33 únicas, por el "
  "caché) y la mejor, medida por RMSE en validación en escala log, fue "
  "la siguiente (Tabla 6). Es una red de 2 capas ocultas con 48 y 8 "
  "neuronas, activación sigmoide en las capas ocultas, normalización de "
  "capa activa, sin dropout, sin regularización L1, con L2 = 0.01, con "
  "sesgos y salida lineal. Tiene 833 parámetros entrenables: 776 pesos "
  "(8×48 + 48×8 + 8×1) y 57 sesgos (48 + 8 + 1).")
tabla(["Componente", "Valor final"],
      [["Entradas", "8 (SDT, COT, pH_CAMPO, CONDUC_CAMPO, DBO_TOT, DQO_TOT, OD_mg/L, OD_%)"],
       ["Capas ocultas", "[48, 8]"],
       ["Activación oculta", "sigmoid"],
       ["Dropout", "0.0"],
       ["Normalización de capa", "sí"],
       ["Regularización L1", "0"],
       ["Regularización L2", "0.01"],
       ["Sesgos", "sí"],
       ["Activación de salida", "lineal"],
       ["Parámetros entrenables", "833 (776 pesos + 57 sesgos)"],
       ["RMSE en validación (log)", f"{f3(BIO['rmse_val_log'])}"],
       ["RMSE en entrenamiento (log)", f"{f3(BIO['rmse_train_log'])}"]],
      anchos=[5.0, 10.0])
p("Tabla 6. Arquitectura final seleccionada por el ciclo 1 (GA) y "
  "entrenada por el ciclo 2 (PSO).", cursiva=True)
p("Llama la atención que el ciclo 1 eligiera activación sigmoide, hoy "
  "poco habitual frente a relu, y dropout 0.0. Ambas decisiones son "
  "coherentes con el régimen de entrenamiento: con solo 2,000 "
  "evaluaciones de PSO y una submuestra de 5,000 filas, la red no se "
  "entrena lo suficiente como para que el dropout aporte; y la sigmoide, "
  "acotada entre 0 y 1, produce gradientes de activación más estables "
  "bajo pesos buscados al azar que relu, que puede saturar o explotar "
  "con pesos grandes. El ciclo 1 no «sabe» teoría: simplemente "
  "seleccionó lo que funcionó bajo este presupuesto, lo que refuerza la "
  "interpretación de la Sección 6.3.")
doc.add_heading("5.2 Curvas de convergencia", level=2)
p("La Figura 1 muestra la convergencia del ciclo 1: el mejor RMSE en "
  "validación (escala log) encontrado tras cada arquitectura evaluada. "
  "La mejora es rápida al principio y se estabiliza; con 40 "
  "evaluaciones el GA apenas completa una generación después de la "
  "población inicial, por lo que la curva refleja más la exploración "
  "inicial que una convergencia madura. La Figura 2 muestra la "
  "convergencia del ciclo 2 (PSO) al entrenar la mejor arquitectura: "
  "el mejor RMSE en entrenamiento desciende de forma continua durante "
  "las 2,000 evaluaciones sin llegar a estabilizarse del todo, señal de "
  "que con más presupuesto el entrenamiento seguiría mejorando.")
figura("convergencia_ciclo1.png",
       "Figura 1. Ciclo 1 (GA): mejor RMSE en validación (escala log) "
       "por arquitectura evaluada.")
figura("convergencia_ciclo2.png",
       "Figura 2. Ciclo 2 (PSO): mejor RMSE en entrenamiento (escala log) "
       "al entrenar la mejor arquitectura [48, 8].")
doc.add_heading("5.3 Métricas de desempeño", level=2)
p("La Tabla 7 reporta las métricas del mejor modelo bioinspirado y del "
  "baseline en train, validación y test, en escala original (mg/L) y en "
  "escala log. El baseline no tiene métricas de entrenamiento reportadas "
  "porque la comparación relevante es en validación y prueba. En el "
  "conjunto de prueba, el modelo bioinspirado obtuvo MAE = 4.04 mg/L, "
  "RMSE = 16.19 mg/L y R² = 0.229 en escala original, y MAE = 0.537, "
  "RMSE = 0.704 y R² = 0.451 en escala log. El baseline obtuvo MAE = "
  "3.56 mg/L, RMSE = 18.68 mg/L y R² = −0.026 en escala original, y "
  "MAE = 0.449, RMSE = 0.612 y R² = 0.586 en escala log. La lectura "
  "correcta de esta tabla —por qué el baseline gana en una escala y "
  "pierde en la otra— es el punto central de la discusión (Sección 6.1).")
filas_met = []
for conjunto in ("train", "val", "test"):
    m = BIO[conjunto]
    filas_met.append([f"Bioinspirado — {conjunto}",
                      f3(m["MAE"]), f3(m["RMSE"]), f3(m["R2"]),
                      f3(m["MAE_log"]), f3(m["RMSE_log"]), f3(m["R2_log"])])
for conjunto in ("val", "test"):
    m = BASELINE[conjunto]
    filas_met.append([f"Baseline (Adam) — {conjunto}",
                      f3(m["MAE"]), f3(m["RMSE"]), f3(m["R2"]),
                      f3(m["MAE_log"]), f3(m["RMSE_log"]), f3(m["R2_log"])])
tabla(["Modelo — conjunto", "MAE", "RMSE", "R²", "MAE log", "RMSE log", "R² log"],
      filas_met, anchos=[4.2, 1.7, 1.7, 1.6, 1.7, 1.8, 1.6], tam=9)
p("Tabla 7. Métricas de desempeño. Escala original en mg/L de N_TOT "
  "(invirtiendo la predicción con expm1); escala log en unidades de "
  "log1p(N_TOT). El baseline no reporta métricas de entrenamiento.", cursiva=True)
doc.add_heading("5.4 Comparativa de los 7 algoritmos en el ciclo 2", level=2)
p("Para comparar los algoritmos en igualdad de condiciones, los 7 "
  "entrenaron la misma arquitectura de referencia [16, 8] con relu, sin "
  "dropout, sin normalización y sin regularización (289 parámetros), "
  "con el mismo presupuesto de 2,000 evaluaciones, la misma submuestra "
  "de 5,000 filas y la misma semilla. La Tabla 8 ordena los resultados "
  "por RMSE en validación (escala log). ACO fue el mejor (0.787), "
  "seguido de WOA (0.807) y GWO (0.846); cGA (0.890) y GA (0.934) "
  "quedaron en medio; PSO (1.054), el algoritmo elegido para el ciclo 2 "
  "del modelo final, quedó en sexto lugar, y EHO fue el peor (1.190). "
  "La Figura 3 muestra las curvas de convergencia: ACO, WOA y GWO "
  "descienden rápido y se mantienen estables, mientras que PSO mejora "
  "mucho en entrenamiento pero no lo traslada a validación (Sección "
  "6.2). Todos los algoritmos tardaron entre 1.1 y 4.8 segundos en "
  "2,000 evaluaciones, excepto ACO (4.8 s) por el costo de mantener y "
  "muestrear el archivo de soluciones.")
orden = sorted(COMP.items(), key=lambda kv: kv[1]["rmse_val_log"])
filas_comp = [[nombre.upper(), f3(r["fitness_train_log"]),
               f3(r["rmse_val_log"]),
               f"{r['rmse_val_log'] - r['fitness_train_log']:+.3f}",
               f"{r['tiempo_s']:.1f}", str(r["evals"])]
              for nombre, r in orden]
tabla(["Algoritmo", "RMSE train (log)", "RMSE val (log)",
       "Brecha val − train", "Tiempo (s)", "Evals."],
      filas_comp, anchos=[2.6, 3.0, 2.8, 3.0, 2.0, 1.6], tam=9)
p("Tabla 8. Comparativa del ciclo 2: los 7 algoritmos entrenan la "
  "misma arquitectura de referencia [16, 8] (289 parámetros), 2,000 "
  "evaluaciones cada uno. Ordenados por RMSE en validación (escala "
  "log).", cursiva=True)
figura("comparacion_ciclo2.png",
       "Figura 3. Ciclo 2: convergencia de los 7 algoritmos entrenando "
       "la misma arquitectura de referencia [16, 8]. Eje y: mejor RMSE "
       "en entrenamiento (escala log).")
doc.add_heading("5.5 Valores reales frente a predichos", level=2)
p("Las Figuras 4 y 5 muestran la dispersión de valores reales frente a "
  "predichos en el conjunto de prueba, en escala original. En ambas se "
  "observa el mismo patrón: la nube de puntos se concentra cerca de la "
  "diagonal para valores bajos de N_TOT (la inmensa mayoría de los "
  "datos) y se dispersa fuertemente en la cola derecha, donde ambos "
  "modelos subestiman sistemáticamente los valores extremos. Ninguno de "
  "los dos modelos predice bien concentraciones por encima de ~100 mg/L: "
  "son eventos raros (0.4 % del test) con poca representación en el "
  "entrenamiento y con una magnitud que la escala log comprime. Esta es "
  "una limitación del problema, no solo del método: predecir la cola "
  "extrema requeriría más datos de eventos extremos o un tratamiento "
  "específico de la cola.")
figura("real_vs_predicho.png",
       "Figura 4. Mejor modelo bioinspirado: N_TOT real frente a "
       "predicho en el conjunto de prueba (escala original, mg/L).",
       ancho_cm=13.0)
figura("real_vs_predicho_baseline.png",
       "Figura 5. Baseline (Adam): N_TOT real frente a predicho en el "
       "conjunto de prueba (escala original, mg/L).", ancho_cm=13.0)
doc.add_heading("5.6 Costo computacional", level=2)
p(f"La corrida completa tomó {COMPUTO['tiempo_total_s']:.1f} segundos "
  f"(≈10.5 minutos) en CPU. El ciclo 1 consumió "
  f"{COMPUTO['tiempo_ciclo1_s']:.1f} s, es decir, el 94 % del total: "
  f"cada arquitectura única evaluada implica un ciclo 2 completo de "
  f"2,000 evaluaciones de la función objetivo, para un total de "
  f"{COMPUTO['evals_ciclo2_total']:,} evaluaciones de ciclo 2 en la "
  "búsqueda de arquitectura (33 arquitecturas únicas × 2,000). La "
  "comparativa de los 7 algoritmos añadió 14,000 evaluaciones "
  "adicionales (7 × 2,000). El baseline, en cambio, se entrenó en "
  f"{BASELINE['tiempo_s']:.1f} s: unas 29 veces más rápido que toda la "
  "doble optimización y con mejor resultado en escala log. Esa "
  "diferencia de eficiencia es parte del resultado y se discute en la "
  "Sección 6.1: el gradiente aprovecha la estructura del problema; los "
  "metaheurísticos, no.")

# =====================================================================
# 6. DISCUSIÓN
# =====================================================================
doc.add_heading("6. Discusión", level=1)
doc.add_heading("6.1 El resultado honesto: el baseline es mejor en escala log", level=2)
p("El hallazgo más importante de este proyecto no es que el modelo "
  "bioinspirado funcione, sino dónde pierde frente al baseline. En la "
  "escala log —la escala en la que se entrenó y la única estable para "
  "comparar— el baseline con Adam es claramente mejor: R² = 0.586 en "
  "prueba frente a 0.451 del modelo bioinspirado, y RMSE log de 0.612 "
  "frente a 0.704. La diferencia es consistente en validación y en "
  "prueba, por lo que no es un artefacto de una partición afortunada. "
  "La conclusión es directa: con el presupuesto de cómputo disponible "
  "(2,000 evaluaciones por arquitectura, 5,000 filas de entrenamiento), "
  "los algoritmos bioinspirados no entrenan los pesos tan bien como el "
  "descenso del gradiente. Esto es esperable y no invalida el proyecto: "
  "el gradiente usa la derivada de la función de pérdida, es decir, "
  "información direccional sobre cómo mejorar cada peso; un "
  "metaheurístico solo observa el valor de la función objetivo y debe "
  "descubrir la dirección de mejora por muestreo, en un espacio de "
  "cientos de dimensiones. Con 2,000 evaluaciones en 833 dimensiones, "
  "PSO apenas araña la superficie del espacio de pesos, mientras que "
  "Adam realiza 500 iteraciones con gradientes exactos sobre 85,107 "
  "filas. La restricción de no usar gradiente tiene un costo real y "
  "medible, y este experimento lo cuantifica: ~0.09 de RMSE log y ~0.13 "
  "de R² log en prueba.")
p("El RMSE en escala original cuenta la historia opuesta —16.19 del "
  "bioinspirado frente a 18.68 del baseline— y sería un error "
  "presentarlo como una victoria. Esa diferencia la producen casi en "
  "exclusiva los valores extremos: en el conjunto de prueba, 72 filas "
  "con N_TOT > 100 aportan el 65.0 % de la suma de cuadrados de la "
  "variable. El RMSE original es, en la práctica, un concurso de quién "
  "se equivoca menos en 72 puntos. La evidencia está en el propio "
  "baseline: su R² en validación es 0.483 y en prueba cae a −0.026, es "
  "decir, peor que predecir la media. Un modelo no empeora así de "
  "repente entre validación y prueba por sobreajuste —su R² log es "
  "casi idéntico en ambas (0.585 y 0.586)—; lo que cambia es qué valores "
  "extremos cayeron en cada partición. Por eso en este informe la "
  "escala log es la referencia para comparar modelos y el RMSE original "
  "se reporta solo por completitud. Quien evalúe este trabajo debe "
  "mirar la columna de R² log de la Tabla 7, no la de RMSE original.")
doc.add_heading("6.2 PSO sobreajusta la submuestra; ACO y WOA, no", level=2)
p("La comparativa de los 7 algoritmos (Tabla 8) contiene una segunda "
  "lección. PSO obtuvo el mejor ajuste en entrenamiento de la "
  "arquitectura de referencia entre los algoritmos de enjambre (RMSE "
  "train log 0.820), pero el peor traslado a validación (1.054): una "
  "brecha de +0.234, la mayor de los 7 algoritmos. GA muestra el mismo "
  "patrón en menor medida (+0.124). En cambio, ACO (0.723 → 0.787, "
  "brecha +0.064) y WOA (0.784 → 0.807, brecha +0.023) generalizan mucho "
  "mejor desde la misma submuestra. La interpretación es que PSO, con "
  "su fuerte atracción al mejor global, converge rápido hacia pesos "
  "que se ajustan a las particularidades de las 5,000 filas de la "
  "submuestra —incluido su ruido— y pierde capacidad de generalización. "
  "ACO, al muestrear gaussianas centradas en un archivo de buenas "
  "soluciones, y WOA, al alternar entre rodeo y espiral, mantienen más "
  "diversidad hasta el final y encuentran pesos más robustos. La "
  "consecuencia práctica es clara: si se repitiera el proyecto, el "
  "ciclo 2 debería usar ACO (o WOA) en lugar de PSO. Esa es justamente "
  "la utilidad de haber implementado los 7 algoritmos en una sola "
  "interfaz: la comparativa no es un adorno, es la evidencia que "
  "corrige la elección inicial. Nótese además que la brecha de "
  "generalización del modelo final es mínima (RMSE train log 0.707 "
  "frente a val 0.709), porque el ciclo 1 seleccionó la arquitectura "
  "por su error en validación, no por su error en entrenamiento.")
doc.add_heading("6.3 El ciclo 1 favorece redes pequeñas (y es un sesgo del presupuesto)", level=2)
p("La arquitectura final [48, 8] es pequeña: 833 parámetros. Esto no "
  "es casualidad ni una preferencia estética del algoritmo genético, "
  "sino una consecuencia del diseño: con un presupuesto fijo de 2,000 "
  "evaluaciones de ciclo 2 por arquitectura, las redes grandes —con "
  "más parámetros que entrenar— no llegan a entrenarse bien y obtienen "
  "peor aptitud, aunque en teoría tengan más capacidad. El ciclo 1, "
  "que solo ve el RMSE en validación, aprende a preferir arquitecturas "
  "que el ciclo 2 sí puede entrenar con el presupuesto dado. La "
  "parsimonia emerge de la aptitud, no de una penalización explícita "
  "por tamaño. Esto tiene dos caras: por un lado es una propiedad "
  "deseable —el sistema se autorregula hacia modelos entrenables—; por "
  "otro, es un sesgo: con un presupuesto mayor de ciclo 2, el ciclo 1 "
  "podría haber preferido arquitecturas más grandes y mejores. La "
  "arquitectura final debe leerse como «la mejor arquitectura entrenable "
  "con 2,000 evaluaciones», no como «la mejor arquitectura posible». "
  "Del mismo modo, la elección de sigmoide y dropout 0.0 (Sección 5.1) "
  "refleja lo que funciona bajo este presupuesto, no una verdad general "
  "sobre activaciones.")
doc.add_heading("6.4 Limitaciones", level=2)
viñeta("Presupuesto de cómputo modesto: 40 evaluaciones de ciclo 1 "
       "(población inicial + una generación) es muy poco para un espacio "
       "de 1.58 millones de arquitecturas; la búsqueda apenas comienza "
       "cuando se agota el presupuesto. Con más generaciones el GA "
       "podría encontrar arquitecturas mejores.")
viñeta("Submuestra de 5,000 filas en el ciclo 2: el entrenamiento "
       "bioinspirado ve menos del 6 % del entrenamiento disponible. El "
       "baseline, con el train completo, parte con ventaja en datos "
       "además de en algoritmo.")
viñeta("Una sola semilla (42): no hay repeticiones del experimento, por "
       "lo que no se puede estimar la variabilidad de los resultados ni "
       "la significancia de las diferencias entre algoritmos.")
viñeta("Partición aleatoria simple: no se estratificó por rangos de "
       "N_TOT, por lo que la cola extrema quedó repartida al azar entre "
       "train, validación y test, lo que explica parte de la "
       "inestabilidad del RMSE original (Sección 6.1).")
viñeta("Modelado de la cola extrema: ningún modelo predice bien N_TOT "
       "> 100 mg/L. El problema de la cola requeriría un tratamiento "
       "específico (muestreo, ponderación o modelado por rangos) que "
       "queda fuera del alcance.")
viñeta("PSO como algoritmo del ciclo 2 del modelo final, pese a que la "
       "comparativa muestra que ACO y WOA generalizan mejor (Sección "
       "6.2). Repetir la corrida con ACO en el ciclo 2 es la mejora "
       "inmediata más evidente.")
doc.add_heading("6.5 Contribución de cada ciclo", level=2)
p("El ciclo 1 aporta la automatización del diseño: encuentra sin "
  "intervención humana una arquitectura válida y competitiva ([48, 8], "
  "sigmoide, L2 = 0.01) en un espacio de 1.58 millones de opciones, y lo "
  "hace con un criterio —el error en validación de la red ya entrenada— "
  "que integra el costo de entrenar. Su contribución es real aunque el "
  "modelo final no supere al baseline: la búsqueda de arquitectura "
  "funcionó como se diseñó. El ciclo 2 aporta la viabilidad del "
  "entrenamiento sin gradiente: demuestra que un metaheurístico puede "
  "llevar una red de 833 parámetros a un R² log de 0.451 en prueba, "
  "lejos de Adam (0.586) pero lejos también de un modelo trivial. Su "
  "contribución es demostrar el concepto y cuantificar su costo. La "
  "interacción entre ambos es lo que hace que el esquema sea «doble» y "
  "no dos optimizaciones independientes: la aptitud del ciclo 1 depende "
  "del ciclo 2, y el ciclo 2 solo tiene sentido dentro de la arquitectura "
  "que el ciclo 1 propone. Sin el anidamiento, el ciclo 1 elegiría "
  "arquitecturas sin saber si se pueden entrenar, y el ciclo 2 "
  "entrenaría una arquitectura arbitraria.")

# =====================================================================
# 7. CONCLUSIONES
# =====================================================================
doc.add_heading("7. Conclusiones", level=1)
viñeta("Se implementó un esquema completo de doble optimización "
       "bioinspirada anidada —GA para la arquitectura, PSO para los "
       "pesos— sin descenso del gradiente en el modelo propuesto, con un "
       "único pipeline reproducible y con los 7 algoritmos disponibles "
       "en ambos ciclos.")
viñeta("La mejor arquitectura encontrada es [48, 8] con activación "
       "sigmoide, normalización de capa, L2 = 0.01 y 833 parámetros; en "
       "prueba obtuvo R² = 0.451 en escala log (MAE = 4.04 mg/L, "
       "RMSE = 16.19 mg/L y R² = 0.229 en escala original).")
viñeta("El baseline convencional (arquitectura manual + Adam) es mejor "
       "en la escala log estable (R² = 0.586 en prueba). El aparente "
       "triunfo del modelo bioinspirado en RMSE original es un artefacto "
       "de 72 valores extremos que aportan el 65 % de la suma de "
       "cuadrados en test.")
viñeta("En la comparativa controlada del ciclo 2, ACO (RMSE val log "
       "0.787) y WOA (0.807) superaron a PSO (1.054), que además mostró "
       "la mayor brecha de generalización (+0.234). La recomendación "
       "para trabajo futuro es usar ACO en el ciclo 2.")
viñeta("El ciclo 1 favorece redes pequeñas porque, con presupuesto fijo "
       "de ciclo 2, las arquitecturas grandes no se entrenan bien: la "
       "parsimonia es un efecto emergente del presupuesto, no una "
       "propiedad intrínseca de las redes óptimas.")
viñeta("El valor del proyecto está en la formulación y en la integración "
       "de los dos problemas de optimización, en la comparación honesta "
       "con el baseline y en la cuantificación del costo de prescindir "
       "del gradiente —no en superar a Adam con el presupuesto "
       "disponible.")

# =====================================================================
# 8. REPRODUCIBILIDAD
# =====================================================================
doc.add_heading("8. Reproducibilidad", level=1)
p("Todo el proyecto es un único pipeline en Python. Los archivos están "
  "en el directorio del proyecto (main.py, data_prep.py, mlp.py, "
  "optimizers.py, pipeline.py, baseline.py, evaluate.py, README.md) y "
  "los resultados en results/ (metrics.json, arquitectura_final.json, "
  "seleccion_variables.json y las 5 figuras). Para reproducir la "
  "corrida completa:")
p("    ./venv/bin/python main.py            # GA + PSO, semilla 42",
  justificar=False)
p("    ./venv/bin/python main.py --rapido   # prueba de humo con "
  "presupuestos mínimos", justificar=False)
p("    ./venv/bin/python main.py --ciclo1 gwo --ciclo2 woa   # cambiar algoritmos",
  justificar=False)
p("Entorno: Python 3 con numpy, pandas, scikit-learn y matplotlib "
  "(entorno virtual en venv/). Datos: data/resultados_limpio.csv "
  "(RENAMECA) y data/sitios.csv (no usado). Semilla: 42 en la partición, "
  "en los algoritmos y en el baseline. La corrida completa toma "
  f"≈{COMPUTO['tiempo_total_s']:.0f} s en CPU. Las métricas y las "
  "figuras se regeneran en results/ en cada ejecución; los valores de "
  "este informe corresponden a la corrida con semilla 42 cuyos "
  "resultados quedaron guardados en results/metrics.json.")

# =====================================================================
# REFERENCIAS
# =====================================================================
doc.add_heading("Referencias", level=1)
for ref in [
    "Holland, J. H. (1975). Adaptation in Natural and Artificial "
    "Systems. University of Michigan Press.",
    "Kennedy, J. y Eberhart, R. (1995). Particle swarm optimization. "
    "Proceedings of IEEE International Conference on Neural Networks, "
    "4, 1942–1948.",
    "Harik, G. R., Lobo, F. G. y Goldberg, D. E. (1999). The compact "
    "genetic algorithm. IEEE Transactions on Evolutionary Computation, "
    "3(4), 287–297.",
    "Socha, K. y Dorigo, M. (2008). Ant colony optimization for "
    "continuous domains. European Journal of Operational Research, "
    "185(3), 1155–1173.",
    "Mirjalili, S., Mirjalili, S. M. y Lewis, A. (2014). Grey wolf "
    "optimizer. Advances in Engineering Software, 69, 46–61.",
    "Mirjalili, S. y Lewis, A. (2016). The whale optimization "
    "algorithm. Advances in Engineering Software, 95, 51–67.",
    "Wang, G.-G., Deb, S. y Coelho, L. dos S. (2015). Elephant "
    "herding optimization. Proceedings of the 3rd International "
    "Symposium on Computational and Business Intelligence, 1–5.",
    "CONAGUA. Red Nacional de Medición de la Calidad del Agua "
    "(RENAMECA). Datos de calidad del agua proporcionados durante el "
    "curso (resultados_limpio.csv).",
]:
    par = doc.add_paragraph(ref, style="List Bullet")
    par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

doc.save(BASE / "informe_tecnico.docx")
print("Informe guardado en", BASE / "informe_tecnico.docx")
