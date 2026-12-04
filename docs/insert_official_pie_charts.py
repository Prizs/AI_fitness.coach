# -*- coding: utf-8 -*-
"""
Incrustar exactamente las 5 tablas y los 5 graficos de torta oficiales
(grafico_1_torta.png a grafico_5_torta.png) en la Seccion 4.1 del Capitulo IV
de la Tesis Oficial de Emmanuel Guerra (2026), replicando con fidelidad
absoluta el diseno de las diapositivas UJGH.
"""

import os
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml

doc_path = r"C:\Users\fredd\Desktop\TESIS_FINAL_IMPECABLE_SIN_ERRORES_2026.docx"
docs_dir = r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\docs"
torta_dir = r"C:\Users\fredd\Desktop\EMMANUEL CAPS\diagramas_cap4"

# Datos exactos de las 5 tortas y preguntas de las diapositivas
survey_items = [
    {
        "num": 1,
        "question": "¿Considera que los planes tradicionales de entrenamiento físico carecen de adaptación inmediata frente al estado fisiológico diario (fatiga, dolor muscular, desvelo o estrés) del usuario?",
        "options": ["Totalmente de acuerdo.", "De acuerdo.", "Neutral."],
        "counts": ["(7)", "(2)", "(1)"],
        "chart_img": os.path.join(docs_dir, "grafico_1_torta.png"),
        "chart_title": "Gráfico 1. Percepción sobre la falta de adaptabilidad dinámica en la prescripción manual de rutinas.",
        "analysis": "La encuesta realizada a los Usuarios y Entrenadores determina que un 70% de los participantes está totalmente de acuerdo con que los planes tradicionales de entrenamiento físico carecen de adaptación inmediata frente al estado fisiológico diario del atleta, sumado a un 20% que expresó estar de acuerdo. Por otro lado, un 10% adoptó una posición neutral. La aceptación combinada del 90% respalda la necesidad imperiosa de implementar un motor de inferencia algorítmica capaz de calibrar las cargas, ejercicios e intensidades a partir de un check-in de fatiga, horas de sueño y dolor articular, validando técnicamente el núcleo adaptativo del sistema AI Fitness Coach."
    },
    {
        "num": 2,
        "question": "¿Considera útil que la aplicación le permita elegir con qué equipo entrenar (mancuernas, máquinas, barras o su propio cuerpo) y le varíe los ejercicios para que no siempre haga lo mismo?",
        "options": ["Totalmente de acuerdo.", "De acuerdo.", "Neutral."],
        "counts": ["(8)", "(1)", "(1)"],
        "chart_img": os.path.join(docs_dir, "grafico_2_torta.png"),
        "chart_title": "Gráfico 2. Utilidad de la selección por equipamiento real disponible y variedad de ejercicios sin monotonía.",
        "analysis": "En lo concerniente a la adaptabilidad de los implementos deportivos y la dinamización de las sesiones, un 80% de los informantes expresó estar totalmente de acuerdo con disponer de una función que les permita seleccionar con qué equipos cuentan en el momento (mancuernas, máquinas, barras o peso corporal) y les ofrezca variantes de movimientos para no caer en la monotonía, complementado por un 10% que manifestó estar de acuerdo y un 10% en postura neutral. El 90% de coincidencia favorable respalda directamente una de las mayores soluciones prácticas ofrecidas por el software: eliminar la frustración generada cuando una máquina del gimnasio está ocupada o cuando el atleta entrena en casa sin equipo especializado. Para la ingeniería del sistema, este resultado consolida la implementación del algoritmo de memoria de equipamiento persistente por usuario."
    },
    {
        "num": 3,
        "question": "¿Estima de alto valor interactuar con un asistente virtual interactivo (Coach IA) con capacidad de responder dudas biomecánicas y adaptar series, repeticiones y cargas en tiempo real?",
        "options": ["Totalmente de acuerdo.", "De acuerdo.", "Neutral."],
        "counts": ["(6)", "(3)", "(1)"],
        "chart_img": os.path.join(docs_dir, "grafico_3_torta.png"),
        "chart_title": "Gráfico 3. Aceptación del asistente virtual interactivo en el celular para resolver dudas y ajustar cargas en tiempo real.",
        "analysis": "Al consultar sobre la integración de un asistente conversacional inteligente en el teléfono celular, el 60% de los encuestados manifestó estar totalmente de acuerdo y un 30% adicional expresó estar de acuerdo, totalizando un 90% de valoración positiva frente a un 10% que asumió una posición neutral. La realidad observada en los gimnasios locales constata que los instructores presenciales deben supervisar frecuentemente a decenas de personas al mismo tiempo, lo que impide resolver con inmediatez las dudas sobre la postura correcta o el peso adecuado para cada serie. En consecuencia, la elevada receptividad de la muestra valida la integración del modelo de lenguaje multimodal Gemini 2.5 Flash como Coach IA en la aplicación móvil, permitiendo al usuario entablar un diálogo fluido en lenguaje natural y recibir retroalimentación técnica instantánea."
    },
    {
        "num": 4,
        "question": "¿Considera que la visualización anatómica tridimensional (3D) de los grupos musculares agonistas y antagonistas facilita la técnica correcta de ejecución y ayuda a prevenir lesiones deportivas?",
        "options": ["Totalmente de acuerdo.", "De acuerdo.", "Neutral."],
        "counts": ["(7)", "(2)", "(1)"],
        "chart_img": os.path.join(docs_dir, "grafico_4_torta.png"),
        "chart_title": "Gráfico 4. Valoración del modelo anatómico en 3D para la orientación postural y prevención de lesiones musculares.",
        "analysis": "Respecto a la componente visual y pedagógica de la herramienta, el 70% de los evaluados indicó estar totalmente de acuerdo en que observar una figura anatómica tridimensional interactiva que ilustre qué grupos musculares se están contrayendo y la dirección exacta del movimiento facilita una mejor técnica de ejecución, sumado a un 20% que estuvo de acuerdo y únicamente un 10% con respuesta neutral. Este 90% de aprobación concluyente corrobora la hipótesis de la investigación sobre las serias deficiencias pedagógicas de las guías impresas o imágenes estáticas 2D. La integración del visor tridimensional en Flutter proporciona al practicante una referencia visual intuitiva y espacialmente precisa, reduciendo drásticamente las malas posturas y sobrecargas articulares."
    },
    {
        "num": 5,
        "question": "¿Considera favorable que los entrenadores dispongan de una consola digital centralizada para monitorear el progreso de los alumnos y recibir alertas tempranas de sobreentrenamiento o fatiga acumulada?",
        "options": ["Totalmente de acuerdo.", "De acuerdo.", "Neutral."],
        "counts": ["(8)", "(2)", "(0)"],
        "chart_img": os.path.join(docs_dir, "grafico_5_torta.png"),
        "chart_title": "Gráfico 5. Percepción sobre la consola de supervisión para entrenadores y las alertas de sobreentrenamiento.",
        "analysis": "En lo referente a la dimensión de supervisión profesional y auditoría deportiva, un 80% de los participantes manifestó estar totalmente de acuerdo con la existencia de una consola web especializada que permita a los entrenadores revisar el progreso de sus alumnos y recibir alertas automatizadas de sobreentrenamiento o sobrecarga, complementado con un 20% de informantes de acuerdo, sin registrarse ninguna opinión neutral o en desacuerdo (0%). Este respaldo unánime del 100% constituye un hallazgo de extraordinario valor para el proyecto, pues ratifica que los usuarios aprecian profundamente el acompañamiento y validación de un profesional, al tiempo que los entrenadores perciben al sistema como una potente herramienta de monitoreo preventivo que automatiza el control de cargas."
    }
]

doc = Document(doc_path)

# Encontrar Seccion 4.1 y 4.2
idx_41 = -1
idx_42 = -1

for i, p in enumerate(doc.paragraphs):
    t = p.text.strip().upper()
    if "4.1. ANÁLISIS DE RESULTADOS" in t or "4.1. ANALISIS DE RESULTADOS" in t:
        idx_41 = i
    if "4.2. DESCRIPCIÓN DEL PRODUCTO" in t or "4.2. DESCRIPCION DEL PRODUCTO" in t:
        idx_42 = i
        break

print(f"Indices detectados: 4.1={idx_41}, 4.2={idx_42}")

# Borrar cualquier contenido intermedio antiguo de resultados textuales entre idx_41+1 y idx_42
# Dejando unicamente la introduccion inicial de tecnicas (observacion, analisis documental, encuesta)
p_elems_to_remove = []
for k in range(idx_41 + 1, idx_42):
    p_text = doc.paragraphs[k].text.strip()
    # Si contiene texto de cuadros anteriores de texto plano
    if any(mark in p_text for mark in ["Cuadro 1A", "Cuadro 1B", "Cuadro 1C", "Cuadro 1D", "Cuadro 1E", "Cuadro 1F", "Cuadro 1G", "Cuadro 1H", "Cuadro 1I", "Matriz Consolidada", "En concordancia con los procedimientos"]):
        p_elems_to_remove.append(doc.paragraphs[k]._p)

for el in p_elems_to_remove:
    el.getparent().remove(el)

# Re-identificar idx_42 tras la limpieza
for i, p in enumerate(doc.paragraphs):
    t = p.text.strip().upper()
    if "4.2. DESCRIPCIÓN DEL PRODUCTO" in t or "4.2. DESCRIPCION DEL PRODUCTO" in t:
        idx_42 = i
        break

target_p = doc.paragraphs[idx_42]

def add_p_before(target_para, text="", bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=6, italic=False):
    p = target_para.insert_paragraph_before()
    p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.5
    if text:
        r = p.add_run(text)
        r.font.name = "Arial"
        r.font.size = Pt(11)
        r.bold = bold
        r.italic = italic
    return p

# Introduccion formal a la presentacion de tortas
add_p_before(target_p, 
    "En concordancia con los procedimientos metodológicos estandarizados de la Universidad Privada Dr. José Gregorio Hernández y los postulados de Hernández-Sampieri y Mendoza (2020), a continuación se exponen los resultados derivados de la aplicación del instrumento de recolección de datos (Cuestionario Diagnóstico en escala Likert) a la muestra de diez (10) informantes clave, conformada por entrenadores personales certificados y atletas practicantes de salas de musculación. Cada ítem se presenta estructurado a través de su matriz de opciones y conteos, su correspondiente representación gráfica porcentual en gráfico de torta y el respectivo análisis e interpretación del investigador:",
    space_after=12
)

def style_cell_run(run, font_size=9.5, bold=False, italic=False):
    run.font.name = "Arial"
    run.font.size = Pt(font_size)
    run.bold = bold
    run.italic = italic

# Insertar cada item con la tabla exacta de la diapositiva, la imagen de torta y el analisis
for item in survey_items:
    # 1. Tabla del item estilo Diapositiva UJGH (3 filas, 4 columnas)
    p_tbl = target_p.insert_paragraph_before()
    p_tbl.paragraph_format.space_before = Pt(4)
    p_tbl.paragraph_format.space_after = Pt(4)
    
    tbl = doc.add_table(rows=3, cols=4)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    p_tbl._p.addprevious(tbl._tbl)

    # Fila 0: Item y Pregunta (merge col 1, 2, 3)
    c00 = tbl.cell(0, 0)
    c00.text = "Ítem\n."
    c00.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    style_cell_run(c00.paragraphs[0].runs[0], font_size=10, bold=True)
    c00.width = Inches(0.8)

    c01 = tbl.cell(0, 1)
    c02 = tbl.cell(0, 2)
    c03 = tbl.cell(0, 3)
    c01.merge(c02).merge(c03)
    c01.text = item["question"]
    c01.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    style_cell_run(c01.paragraphs[0].runs[0], font_size=9.5, bold=True)
    c01.width = Inches(5.4)

    # Fila 1: Opciones
    c10 = tbl.cell(1, 0)
    c10.text = str(item["num"])
    c10.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    style_cell_run(c10.paragraphs[0].runs[0], font_size=10, bold=True)
    c10.width = Inches(0.8)

    for opt_idx, opt_text in enumerate(item["options"], start=1):
        c = tbl.cell(1, opt_idx)
        c.text = opt_text
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        style_cell_run(c.paragraphs[0].runs[0], font_size=9, bold=True)
        c.width = Inches(1.8)

    # Fila 2: Conteos
    c20 = tbl.cell(2, 0)
    c20.text = ""
    c20.width = Inches(0.8)
    for cnt_idx, cnt_text in enumerate(item["counts"], start=1):
        c = tbl.cell(2, cnt_idx)
        c.text = cnt_text
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        style_cell_run(c.paragraphs[0].runs[0], font_size=9)
        c.width = Inches(1.8)

    # Color de fondo estilo diapositiva UJGH (azul suave en encabezados)
    for c_idx in range(4):
        shd0 = parse_xml(r'<w:shd xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" w:fill="2A6F97"/>')
        tbl.cell(0, c_idx)._tc.get_or_add_tcPr().append(shd0)
        # Texto blanco en fila 0
        for p in tbl.cell(0, c_idx).paragraphs:
            for r in p.runs:
                r.font.color.rgb = RGBColor(255, 255, 255)

    for c_idx in range(4):
        shd1 = parse_xml(r'<w:shd xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" w:fill="D8E2DC"/>')
        tbl.cell(1, c_idx)._tc.get_or_add_tcPr().append(shd1)
        shd2 = parse_xml(r'<w:shd xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" w:fill="F1FAEE"/>')
        tbl.cell(2, c_idx)._tc.get_or_add_tcPr().append(shd2)

    # 2. Imagen de Torta Centrada
    p_img = target_p.insert_paragraph_before()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(8)
    p_img.paragraph_format.space_after = Pt(4)
    run_img = p_img.add_run()
    run_img.add_picture(item["chart_img"], width=Inches(4.6))

    # 3. Caption del Grafico
    add_p_before(target_p, item["chart_title"], bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=2)
    add_p_before(target_p, "Fuente: Guerra (2026).", italic=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=8)

    # 4. Analisis del Investigador
    add_p_before(target_p, item["analysis"], space_after=16)

# Guardar documento
doc.save(doc_path)
doc.save(os.path.join(docs_dir, "TESIS_FINAL_IMPECABLE_SIN_ERRORES_2026.docx"))
doc.save(os.path.join(r"C:\Users\fredd\Downloads", "TESIS_FINAL_IMPECABLE_SIN_ERRORES_2026.docx"))

print(f"Documento de Tesis actualizado con las 5 tortas y tablas oficiales de las diapositivas: {doc_path}")
