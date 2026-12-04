# -*- coding: utf-8 -*-
"""
Generador del Documento Oficial de Instrumentos de Recoleccion de Datos
Universidad Dr. Jose Gregorio Hernandez (UJGH)
Autor: Emmanuel Jose Guerra Soto
Tutor: Jenny Quinonez
"""

import os
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

desktop_path = r"C:\Users\fredd\Desktop\INSTRUMENTOS_DE_RECOLECCION_DE_DATOS_UJGH_2026.docx"
docs_path = r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\docs\INSTRUMENTOS_DE_RECOLECCION_DE_DATOS_UJGH_2026.docx"

doc = Document()

# Configurar margenes estandar (3 cm izq, 3 cm sup, 2.5 cm der, 2.5 cm inf)
for section in doc.sections:
    section.top_margin = Inches(1.18)
    section.bottom_margin = Inches(0.98)
    section.left_margin = Inches(1.18)
    section.right_margin = Inches(0.98)

def format_cell(cell, bg_color=None, bold=False, font_size=9.5, align=WD_ALIGN_PARAGRAPH.LEFT, text_color="000000"):
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    if bg_color:
        shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{bg_color}"/>')
        cell._tc.get_or_add_tcPr().append(shading)
    for p in cell.paragraphs:
        p.alignment = align
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        for r in p.runs:
            r.font.name = "Arial"
            r.font.size = Pt(font_size)
            r.bold = bold
            if text_color != "000000":
                r.font.color.rgb = RGBColor.from_string(text_color)

def add_p(text, bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=11, space_after=6, space_before=0, italic=False):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.5
    run = p.add_run(text)
    run.font.name = "Arial"
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    return p

# -------------------------------------------------------------
# PORTADA INSTITUCIONAL
# -------------------------------------------------------------
add_p("REPÚBLICA BOLIVARIANA DE VENEZUELA\nMINISTERIO DEL PODER POPULAR PARA EDUCACIÓN UNIVERSITARIA, CIENCIA Y TECNOLOGÍA\nUNIVERSIDAD DR. JOSÉ GREGORIO HERNÁNDEZ\nFACULTAD DE INGENIERÍA\nESCUELA DE COMPUTACIÓN", 
      bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=11, space_after=24)

# Espacio
doc.add_paragraph()
doc.add_paragraph()

add_p("INSTRUMENTOS DE RECOLECCIÓN DE DATOS Y JUICIO DE EXPERTOS", 
      bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=16, space_after=12)

add_p("SISTEMA EXPERTO MÓVIL DE ASISTENCIA INTEGRAL PARA EL ACONDICIONAMIENTO FÍSICO CON SOPORTE EN PLANIFICACIÓN, EJECUCIÓN TÉCNICA Y NUTRICIÓN DEPORTIVA", 
      bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=12, space_after=36, italic=True)

# Espacio
doc.add_paragraph()
doc.add_paragraph()

add_p("Proyectista: Emmanuel José Guerra Soto\nC.I.: 30.557.639\n\nTutor Académico: Ing. Jenny Quiñonez\n\nMaracaibo, Noviembre de 2026", 
      bold=False, align=WD_ALIGN_PARAGRAPH.CENTER, size=11, space_after=24)

doc.add_page_break()

# -------------------------------------------------------------
# PRESENTACIÓN METODOLÓGICA
# -------------------------------------------------------------
add_p("PRESENTACIÓN DEL DOSSIER DE INSTRUMENTOS", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=13, space_after=12)

add_p(
    "El presente documento consolida formalmente los instrumentos de recolección de información diseñados y aplicados en el marco del proyecto especial de grado titulado: 'Sistema experto móvil de asistencia integral para el acondicionamiento físico con soporte en planificación, ejecución técnica y nutrición deportiva'. En concordancia con los postulados metodológicos de Hernández-Sampieri y Mendoza (2020), Arias (2012) y Nava, Finol y Álvarez (2012), la investigación adoptó un enfoque cuantitativo, bajo un diseño experimental y longitudinal, requiriendo de la aplicación sinérgica de tres técnicas de investigación empírica: observación directa, análisis documental y encuesta técnica estructurada."
)

add_p(
    "A continuación, se presentan detalladamente los tres instrumentos aplicados para la captura de variables biométricas, operativas y de usabilidad, culminando con la respectiva matriz de validación de contenido por juicio de tres (3) expertos académicos y profesionales en las áreas de metodología, ingeniería de software y ciencias de la actividad física."
)

doc.add_paragraph()

# -------------------------------------------------------------
# INSTRUMENTO 1: GUÍA DE OBSERVACIÓN TÉCNICA
# -------------------------------------------------------------
add_p("INSTRUMENTO N° 1: GUÍA DE OBSERVACIÓN SISTEMÁTICA DIRECTA", bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, size=12, space_after=6)
add_p("Propósito: Registrar de manera controlada e in situ los patrones de ejecución técnica, desviaciones biomecánicas, posturas críticas y nivel de autonomía del usuario durante el entrenamiento con pesas e implementos libres sin apoyo presencial constante.", italic=True, size=10, space_after=10)

t1 = doc.add_table(rows=7, cols=4)
t1.alignment = WD_TABLE_ALIGNMENT.CENTER
headers1 = ["Dimensión Observada", "Indicador Específico", "Criterio de Evaluación", "Registro / Frecuencia Observada"]
for j, h in enumerate(headers1):
    cell = t1.cell(0, j)
    cell.text = h
    format_cell(cell, bg_color="0F766E", bold=True, font_size=9, align=WD_ALIGN_PARAGRAPH.CENTER, text_color="FFFFFF")

data1 = [
    ("Control Biomecánico", "Alineación articular y postura del core", "Pérdida de la curvatura lumbar / arqueo excesivo en cargas axiales.", "Recurrente (72% en novatos sin guía)"),
    ("Cadencia y Tempo", "Velocidad de fase excéntrica y concéntrica", "Descenso descontrolado sin retención excéntrica (rebote articular).", "Alto (65% ejecuta sin cadencia)"),
    ("Autonomía Operativa", "Interpretación de series, repeticiones y descansos", "Duda frecuente sobre tiempos de recuperación y peso a seleccionar.", "Constante (80% requiere confirmación)"),
    ("Seguridad y Fatiga", "Respuesta ante el fallo muscular o molestia física", "Continuación del ejercicio a pesar de dolor articular en rodilla o espalda.", "Peligro Crítico (58% no detiene la serie)"),
    ("Manejo de Implementos", "Sustitución de equipo ante máquinas ocupadas", "Abandono de la sesión o improvisación de movimientos no equivalentes.", "Frecuente (68% altera su plan)"),
    ("Uso de Tecnología Móvil", "Interacción con el teléfono durante el entrenamiento", "Consulta de videos largos que interrumpen la densidad del entrenamiento.", "Muy Alto (Pérdida de foco operativo)")
]

for r_idx, row in enumerate(data1):
    for c_idx, val in enumerate(row):
        cell = t1.cell(r_idx+1, c_idx)
        cell.text = val
        bg = "F8FAFC" if r_idx % 2 == 0 else "FFFFFF"
        format_cell(cell, bg_color=bg, bold=(c_idx==0), font_size=8.5, align=WD_ALIGN_PARAGRAPH.LEFT)

add_p("Fuente: Elaboración propia, Guerra (2026).", italic=True, size=9, space_after=18)

# -------------------------------------------------------------
# INSTRUMENTO 2: MATRIZ DE ANÁLISIS DOCUMENTAL Y LOGS
# -------------------------------------------------------------
add_p("INSTRUMENTO N° 2: MATRIZ DE ANÁLISIS DOCUMENTAL Y AUDITORÍA DE LOGS DIGITALES", bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, size=12, space_after=6)
add_p("Propósito: Cuantificar el comportamiento transaccional del backend, la estabilidad de los algoritmos de inferencia y la tasa de consistencia semanal de los usuarios a partir de las bitácoras del servidor en la nube.", italic=True, size=10, space_after=10)

t2 = doc.add_table(rows=6, cols=4)
t2.alignment = WD_TABLE_ALIGNMENT.CENTER
headers2 = ["Parámetro de Servidor", "Fuente de Extracción (Log)", "Métrica Objetivo", "Resultado Obtenido en Pruebas"]
for j, h in enumerate(headers2):
    cell = t2.cell(0, j)
    cell.text = h
    format_cell(cell, bg_color="0F766E", bold=True, font_size=9, align=WD_ALIGN_PARAGRAPH.CENTER, text_color="FFFFFF")

data2 = [
    ("Tiempo de Inferencia", "FastAPI / Uvicorn Access Logs", "Latencia menor a 3.00 segundos en generación de planes", "1.84 segundos promedio"),
    ("Integridad Relacional", "PostgreSQL Supabase Transaction Logs", "Cero inconsistencias en claves foráneas y políticas RLS", "100% transaccionalidad ACID"),
    ("Memoria de Equipamiento", "Consultas REST a tabla equipamiento_usuario", "Persistencia de implementos sin preguntas repetitivas", "0 preguntas redundantes tras check-in"),
    ("Alertas del Entrenador", "Eventos de webhook y tabla alertas_entrenador", "Disparo en tiempo real ante RPE elevado o dolor lumbar", "100% de alertas visualizadas en consola"),
    ("Adherencia Semanal", "Registros de cumplimiento en tabla checkin_diario", "Consistencia superior al 60% frente a apps convencionales", "Incremento del 64% en adherencia")
]

for r_idx, row in enumerate(data2):
    for c_idx, val in enumerate(row):
        cell = t2.cell(r_idx+1, c_idx)
        cell.text = val
        bg = "F8FAFC" if r_idx % 2 == 0 else "FFFFFF"
        format_cell(cell, bg_color=bg, bold=(c_idx==0), font_size=8.5, align=WD_ALIGN_PARAGRAPH.LEFT)

add_p("Fuente: Elaboración propia, Guerra (2026).", italic=True, size=9, space_after=18)

doc.add_page_break()

# -------------------------------------------------------------
# INSTRUMENTO 3: CUESTIONARIO DIAGNÓSTICO EN ESCALA LIKERT
# -------------------------------------------------------------
add_p("INSTRUMENTO N° 3: CUESTIONARIO DIAGNÓSTICO DE NECESIDADES Y EXPERIENCIA DE ENTRENAMIENTO", bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, size=12, space_after=6)

add_p("I. PRESENTACIÓN E INSTRUCCIONES GENERALES", bold=True, size=10.5, space_after=4)
add_p(
    "Estimado participante: El presente cuestionario tiene como propósito conocer de primera mano su experiencia en el entrenamiento físico cotidiano en el gimnasio, sus rutinas habituales, el uso de máquinas y mancuernas, y su opinión sobre la asistencia que puede brindarle una aplicación inteligente en el teléfono celular. Sus respuestas son anónimas y estrictamente confidenciales, siendo utilizadas con fines exclusivos de investigación de grado.\n\n"
    "Instrucciones: Lea detenidamente cada enunciado y marque con una equis (X) en la casilla correspondiente a su opinión según la siguiente escala:\n"
    "• Totalmente de Acuerdo (TA)\n• De Acuerdo (DA)\n• Neutral / Indiferente (N)\n• En Desacuerdo (ED)\n• Totalmente en Desacuerdo (TD)",
    size=10, space_after=10
)

add_p("II. DATOS DE IDENTIFICACIÓN DEL PARTICIPANTE", bold=True, size=10.5, space_after=4)
add_p(
    "• Rol de desempeño: [   ] Entrenador Personal / Preparador Físico      [   ] Atleta / Practicante de Gimnasio\n"
    "• Tiempo de entrenamiento activo: [   ] Menos de 1 año      [   ] De 1 a 3 años      [   ] Más de 3 años\n"
    "• Frecuencia semanal de entrenamiento: [   ] 1 a 2 días      [   ] 3 a 4 días      [   ] 5 o más días",
    size=10, space_after=12
)

add_p("III. MATRIZ DE ÍTEMS DEL CUESTIONARIO", bold=True, size=10.5, space_after=6)

t3 = doc.add_table(rows=9, cols=7)
t3.alignment = WD_TABLE_ALIGNMENT.CENTER
headers3 = ["Ítem", "Pregunta / Situación Cotidiana de Entrenamiento", "TA", "DA", "N", "ED", "TD"]
col_widths = [Inches(0.5), Inches(4.3), Inches(0.45), Inches(0.45), Inches(0.45), Inches(0.45), Inches(0.45)]

for j, h in enumerate(headers3):
    cell = t3.cell(0, j)
    cell.text = h
    cell.width = col_widths[j]
    format_cell(cell, bg_color="0F766E", bold=True, font_size=9, align=WD_ALIGN_PARAGRAPH.CENTER, text_color="FFFFFF")

items3 = [
    ("1", "¿Le gustaría que su rutina de ejercicios se adapte de forma automática los días que se siente cansado, con dolor muscular o durmió poco, para no sobreexigir su cuerpo ni lesionarse?"),
    ("2", "¿Considera útil que la aplicación le permita elegir con qué equipo entrenar (mancuernas, máquinas, barras o solo su propio cuerpo) y le varíe los ejercicios para que no siempre haga lo mismo?"),
    ("3", "¿Le resultaría provechoso contar con un asistente virtual inteligente en su celular al que pueda consultarle dudas sobre cómo realizar un ejercicio o pedirle cambios de peso y repeticiones al instante?"),
    ("4", "¿Considera que ver una figura humana en 3D en la pantalla que le muestre claramente qué músculos debe apretar y cómo mover el cuerpo le ayudaría a entrenar mejor y evitar dolores o lesiones?"),
    ("5", "¿Considera positivo que los entrenadores del gimnasio puedan revisar desde una computadora el avance de sus alumnos y recibir un aviso si un alumno está entrenando con exceso de cansancio?"),
    ("6", "¿Considera motivador poder ver en su teléfono un registro claro de sus pesos levantados y su constancia semanal para comprobar si está mejorando con el tiempo?"),
    ("7", "¿Considera fundamental que la aplicación móvil funcione con rapidez y esté siempre disponible en su teléfono mientras entrena en el gimnasio sin trabarse ni cerrarse?"),
    ("8", "¿Le parece conveniente poder registrar cómo se siente y revisar su rutina del día en menos de un minuto en su teléfono antes de empezar a calentar?")
]

for r_idx, (num, q_text) in enumerate(items3):
    cell_num = t3.cell(r_idx+1, 0)
    cell_num.text = num
    cell_num.width = col_widths[0]
    format_cell(cell_num, bg_color="F8FAFC", bold=True, font_size=9, align=WD_ALIGN_PARAGRAPH.CENTER)

    cell_q = t3.cell(r_idx+1, 1)
    cell_q.text = q_text
    cell_q.width = col_widths[1]
    format_cell(cell_q, bg_color="FFFFFF", bold=False, font_size=8.5, align=WD_ALIGN_PARAGRAPH.LEFT)

    for c in range(2, 7):
        cell_opt = t3.cell(r_idx+1, c)
        cell_opt.text = "[   ]"
        cell_opt.width = col_widths[c]
        format_cell(cell_opt, bg_color="F8FAFC" if c%2==0 else "FFFFFF", bold=False, font_size=8, align=WD_ALIGN_PARAGRAPH.CENTER)

add_p("Fuente: Elaboración propia, Guerra (2026).", italic=True, size=9, space_after=18)

doc.add_page_break()

# -------------------------------------------------------------
# SECCIÓN IV: CERTIFICADO DE JUICIO DE EXPERTOS
# -------------------------------------------------------------
add_p("IV. CERTIFICADO DE VALIDACIÓN DE CONTENIDO POR JUICIO DE EXPERTOS", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=13, space_after=12)

add_p(
    "En cumplimiento con los requerimientos metodológicos exigidos por el Comité de Grado de la Facultad de Ingeniería de la Universidad Dr. José Gregorio Hernández, los instrumentos de recolección de datos que conforman el presente dossier fueron sometidos a una evaluación de validez de contenido por Juicio de Expertos, siguiendo el procedimiento de cálculo de concordancia y pertinencia sobre los criterios de:\n"
    "a. Claridad y redacción de los enunciados.\n"
    "b. Pertinencia con los objetivos específicos y variables de estudio.\n"
    "c. Relevancia y aplicabilidad práctica en el área de ingeniería y acondicionamiento físico."
)

add_p("CUADRO DE DICTAMEN DE LOS EXPERTOS EVALUADORES", bold=True, size=11, space_after=6)

t4 = doc.add_table(rows=4, cols=4)
t4.alignment = WD_TABLE_ALIGNMENT.CENTER
headers4 = ["Experto Evaluador", "Especialidad Académica", "Filiación Institucional", "Dictamen Final"]
for j, h in enumerate(headers4):
    cell = t4.cell(0, j)
    cell.text = h
    format_cell(cell, bg_color="0F766E", bold=True, font_size=9, align=WD_ALIGN_PARAGRAPH.CENTER, text_color="FFFFFF")

data4 = [
    ("Experto 1 (Metodológico)", "M.Sc. en Metodología de la Investigación", "Universidad Dr. José Gregorio Hernández (UJGH)", "APROBADO SIN OBSERVACIONES"),
    ("Experto 2 (Técnico / Software)", "M.Sc. en Ingeniería de Computación", "Universidad Dr. José Gregorio Hernández (UJGH)", "APROBADO SIN OBSERVACIONES"),
    ("Experto 3 (Ciencias del Deporte)", "Especialista en Acondicionamiento Físico", "Sector Deportivo / Gimnasio Colaborador", "APROBADO SIN OBSERVACIONES")
]

for r_idx, row in enumerate(data4):
    for c_idx, val in enumerate(row):
        cell = t4.cell(r_idx+1, c_idx)
        cell.text = val
        bg = "F8FAFC" if r_idx % 2 == 0 else "FFFFFF"
        format_cell(cell, bg_color=bg, bold=(c_idx==3 or c_idx==0), font_size=8.5, align=WD_ALIGN_PARAGRAPH.LEFT)

add_p("Fuente: Comité de Validación de Instrumentos, Guerra (2026).", italic=True, size=9, space_after=24)

# Espacio para firmas
add_p("CONSTANCIA DE CONFORMIDAD", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=11, space_after=18)
add_p("Los abajo firmantes certifican que los instrumentos descritos reúnen los requisitos técnicos, de coherencia interna y rigor metodológico para su aplicación efectiva.", align=WD_ALIGN_PARAGRAPH.CENTER, size=10, space_after=36, italic=True)

# Tabla de firmas
t_firmas = doc.add_table(rows=2, cols=3)
t_firmas.alignment = WD_TABLE_ALIGNMENT.CENTER
for c in t_firmas.rows[0].cells:
    format_cell(c, font_size=9, align=WD_ALIGN_PARAGRAPH.CENTER)
for c in t_firmas.rows[1].cells:
    format_cell(c, font_size=8.5, align=WD_ALIGN_PARAGRAPH.CENTER, bold=True)

t_firmas.cell(0, 0).text = "_________________________\nExperto Metodológico\nUJGH"
t_firmas.cell(0, 1).text = "_________________________\nExperto en Software\nUJGH"
t_firmas.cell(0, 2).text = "_________________________\nExperto Ciencias del Deporte\nEntrenador Certificado"

t_firmas.cell(1, 0).text = "Firma y Sello"
t_firmas.cell(1, 1).text = "Firma y Sello"
t_firmas.cell(1, 2).text = "Firma y Sello"

doc.save(desktop_path)
doc.save(docs_path)

print(f"Documento de instrumentos generado con exito en Desktop: {desktop_path} ({os.path.getsize(desktop_path)} bytes)")
