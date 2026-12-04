# -*- coding: utf-8 -*-
"""
Integracion del desarrollo analitico y resultados cuantitativos de los instrumentos
en la Seccion 4.1 del Capitulo IV de la Tesis Oficial de Emmanuel Guerra (2026).
"""

import os
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

src_path = r"C:\Users\fredd\Desktop\TESIS_FINAL_IMPECABLE_SIN_ERRORES_2026.docx"
out_desktop = r"C:\Users\fredd\Desktop\TESIS_FINAL_IMPECABLE_SIN_ERRORES_2026.docx"
out_docs = r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\docs\TESIS_FINAL_IMPECABLE_SIN_ERRORES_2026.docx"
out_downloads = r"C:\Users\fredd\Downloads\TESIS_FINAL_IMPECABLE_SIN_ERRORES_2026.docx"

doc = Document(src_path)

def format_cell(cell, bg_color=None, bold=False, font_size=9, align=WD_ALIGN_PARAGRAPH.LEFT, text_color="000000"):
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

# Encontrar parrafo exacto de 4.1 y 4.2
idx_41 = -1
idx_42 = -1

for i, p in enumerate(doc.paragraphs):
    t = p.text.strip().upper()
    if "4.1. ANÁLISIS DE RESULTADOS OBTENIDOS" in t or "4.1. ANALISIS DE RESULTADOS" in t:
        idx_41 = i
    if "4.2. DESCRIPCIÓN DEL PRODUCTO" in t or "4.2. DESCRIPCION DEL PRODUCTO" in t:
        idx_42 = i
        break

print(f"Indices en Seccion 4: 4.1={idx_41}, 4.2={idx_42}")

# Vamos a insertar el analisis detallado justo antes de 4.2
# Los parrafos de 4.1 hasta 475 tienen la introduccion de las tecnicas.
# A partir de alli insertaremos los 8 items con sus tablas de frecuencia y el analisis interpretativo.

insert_target_p = doc.paragraphs[idx_42]

def add_p_before(target_para, text, bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=11, space_after=6, italic=False):
    p = target_para.insert_paragraph_before()
    p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.5
    run = p.add_run(text)
    run.font.name = "Arial"
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    return p

# 1. Parrafo de transicion metodologica
add_p_before(insert_target_p, 
    "En concordancia con los procedimientos metodológicos estandarizados de la Universidad Dr. José Gregorio Hernández y los postulados de Hernández-Sampieri y Mendoza (2020), a continuación se exponen de manera sistemática los resultados derivados de la aplicación del instrumento de recolección de datos (Cuestionario Diagnóstico en escala Likert) administrado a la muestra de diez (10) informantes clave, conformada por entrenadores personales certificados y atletas practicantes habituales de salas de musculación en el municipio Maracaibo. Cada ítem se analiza mediante su respectiva tabla de distribución de frecuencias absolutas y relativas porcentuales, acompañada de la interpretación analítica y su vinculación directa con las soluciones de ingeniería de software implementadas en el sistema:",
    space_after=10
)

# Datos de los 8 items
survey_items = [
    {
        "num": "1",
        "title": "Cuadro 1A. Distribución de frecuencias para el Ítem 1",
        "question": "Ítem 1: ¿Le gustaría que su rutina de ejercicios se adapte de forma automática los días que se siente cansado, con dolor muscular o durmió poco, para no sobreexigir su cuerpo ni lesionarse?",
        "fa": [7, 2, 1, 0, 0],
        "fr": [70, 20, 10, 0, 0],
        "analysis": "El análisis cuantitativo del Ítem 1 revela que un contundente 90% de los participantes evaluados manifestó una postura favorable (70% Totalmente de Acuerdo y 20% De Acuerdo) respecto a la necesidad de que su plan de entrenamiento se flexibilice y calibre automáticamente los días en que experimentan fatiga física acumulada, falta de descanso o dolor muscular, mientras que únicamente un 10% adoptó una posición neutral, sin registrarse desacuerdos (0%). Este hallazgo ratifica empíricamente que los deportistas rechazan los esquemas rígidos e inflexibles que imponen cargas uniformes sin considerar su estado biológico real. Para la ingeniería del proyecto, este resultado fundamenta de forma concluyente la concepción del módulo de autodiagnóstico dinámico matutino (check-in de energía, dolor articular y RPE), garantizando que el Coach IA ajuste en tiempo real el volumen de series y descansos para prevenir el sobreentrenamiento y blindar la seguridad física del alumno."
    },
    {
        "num": "2",
        "title": "Cuadro 1B. Distribución de frecuencias para el Ítem 2",
        "question": "Ítem 2: ¿Considera útil que la aplicación le permita elegir con qué equipo entrenar (mancuernas, máquinas, barras o solo su propio cuerpo) y le varíe los ejercicios para que no siempre haga lo mismo?",
        "fa": [8, 1, 1, 0, 0],
        "fr": [80, 10, 10, 0, 0],
        "analysis": "En lo relativo a la disponibilidad de equipamiento y la variabilidad de los estímulos biomecánicos, el 90% de la muestra expresó una opinión marcadamente positiva (80% Totalmente de Acuerdo y 10% De Acuerdo), frente a un 10% neutral. La realidad empírica observada en los centros de acondicionamiento físico locales evidencia que uno de los mayores factores de deserción y desmotivación ocurre cuando las máquinas del gimnasio están ocupadas o cuando el alumno debe entrenar en su hogar sin acceso a implementos sofisticados. Este resultado valida la arquitectura del algoritmo de memoria de equipamiento persistente y el motor de muestreo con semilla de variedad, asegurando que la aplicación genere alternativas biomecánicas equivalentes, motivantes y adaptadas al inventario exacto que posee el individuo sin formular preguntas repetitivas."
    },
    {
        "num": "3",
        "title": "Cuadro 1C. Distribución de frecuencias para el Ítem 3",
        "question": "Ítem 3: ¿Le resultaría provechoso contar con un asistente virtual inteligente en su celular al que pueda consultarle dudas sobre cómo realizar un ejercicio o pedirle cambios de peso y repeticiones al instante?",
        "fa": [6, 3, 1, 0, 0],
        "fr": [60, 30, 10, 0, 0],
        "analysis": "Al consultar sobre la integración de un asistente conversacional inteligente accesible en el teléfono celular, un 90% consolidado (60% Totalmente de Acuerdo y 30% De Acuerdo) respaldó la propuesta, con solo un 10% de respuesta neutral. Dado que los entrenadores presenciales deben atender simultáneamente a numerosos atletas en las horas pico, los practicantes suelen quedarse sin asesoría inmediata sobre la postura correcta o la dosificación de repeticiones efectivas (RIR). Esta marcada receptividad justifica técnicamente la incorporación de la API Google Gemini 2.5 como Coach IA multimodal, permitiendo al usuario interactuar mediante texto o voz (STT), resolver incertidumbres técnicas en pleno entrenamiento y recibir ajustes instantáneos que elevan su autonomía y seguridad biofísica."
    },
    {
        "num": "4",
        "title": "Cuadro 1D. Distribución de frecuencias para el Ítem 4",
        "question": "Ítem 4: ¿Considera que ver una figura humana en 3D en la pantalla que le muestre claramente qué músculos debe apretar y cómo mover el cuerpo le ayudaría a entrenar mejor y evitar dolores o lesiones?",
        "fa": [7, 2, 1, 0, 0],
        "fr": [70, 20, 10, 0, 0],
        "analysis": "Respecto a la dimensión visual pedagógica de la herramienta, el 90% de los evaluados (70% Totalmente de Acuerdo y 20% De Acuerdo) afirmó que disponer de una figura anatómica tridimensional interactiva que ilustre los grupos musculares agonistas y la trayectoria cinemática correcta reduce significativamente el riesgo de lesiones. La contrastación con la literatura científica de biomecánica (Schoenfeld, 2021) ratifica que las imágenes bidimensionales estáticas o las explicaciones meramente verbales carecen de profundidad espacial, induciendo a compensaciones articulares peligrosas. La inclusión del visor 3D interactivo en Flutter resuelve esta carencia al brindar una guía visual milimétrica antes de iniciar cada movimiento."
    },
    {
        "num": "5",
        "title": "Cuadro 1E. Distribución de frecuencias para el Ítem 5",
        "question": "Ítem 5: ¿Considera positivo que los entrenadores del gimnasio puedan revisar desde una computadora el avance de sus alumnos y recibir un aviso si un alumno está entrenando con exceso de cansancio?",
        "fa": [8, 2, 0, 0, 0],
        "fr": [80, 20, 0, 0, 0],
        "analysis": "En la dimensión de supervisión profesional y auditoría deportiva, se registró un respaldo unánime del 100% (80% Totalmente de Acuerdo y 20% De Acuerdo), sin opiniones neutrales ni desfavorables. Este hallazgo es de valor trascendental: demuestra que los atletas valoran la supervisión experta humana y que los entrenadores perciben al sistema no como un competidor o reemplazo, sino como una herramienta de apoyo que automatiza el registro de datos rutinarios y emite alertas rojas tempranas ante sobrecarga articular. Esto valida con contundencia el diseño de la Consola del Entrenador Personal implementada en la plataforma."
    },
    {
        "num": "6",
        "title": "Cuadro 1F. Distribución de frecuencias para el Ítem 6",
        "question": "Ítem 6: ¿Considera motivador poder ver en su teléfono un registro claro de sus pesos levantados y su constancia semanal para comprobar si está mejorando con el tiempo?",
        "fa": [8, 2, 0, 0, 0],
        "fr": [80, 20, 0, 0, 0],
        "analysis": "Al evaluar el impacto psicológico y motivacional del seguimiento temporal, el 100% de la muestra (80% Totalmente de Acuerdo y 20% De Acuerdo) reconoció que visualizar gráficamente los pesos levantados y la constancia semanal constituye un incentivo directo contra el abandono. En concordancia con la teoría de autoeficacia de Bandura (1997) y Dishman (1994), la evidencia tangible del progreso físico refuerza el compromiso del practicante. Esto fundamenta el desarrollo del Módulo de Progreso y Bitácora Oficial en PDF, que recopila las cargas históricas y las comparativas de recomposición corporal."
    },
    {
        "num": "7",
        "title": "Cuadro 1G. Distribución de frecuencias para el Ítem 7",
        "question": "Ítem 7: ¿Considera fundamental que la aplicación móvil funcione con rapidez y esté siempre disponible en su teléfono mientras entrena en el gimnasio sin trabarse ni cerrarse?",
        "fa": [9, 1, 0, 0, 0],
        "fr": [90, 10, 0, 0, 0],
        "analysis": "En torno a los atributos de calidad operativa del software, el 100% de los informantes (90% Totalmente de Acuerdo y 10% De Acuerdo) calificó como crítico que la aplicación exhiba tiempos de respuesta inmediatos y alta estabilidad operativa en sala de musculación. La lentitud o cierres inesperados durante la pausa entre series rompe el ritmo cardiovascular y anula la experiencia de usuario. Este dato justifica plenamente la selección de FastAPI con servidor asíncrono Uvicorn, la persistencia local en SQLite y el empleo de daemons keep-alive en la nube para asegurar latencias inferiores a 2 segundos."
    },
    {
        "num": "8",
        "title": "Cuadro 1H. Distribución de frecuencias para el Ítem 8",
        "question": "Ítem 8: ¿Le parece conveniente poder registrar cómo se siente y revisar su rutina del día en menos de un minuto en su teléfono antes de empezar a calentar?",
        "fa": [7, 3, 0, 0, 0],
        "fr": [70, 30, 0, 0, 0],
        "analysis": "Finalmente, el 100% de los evaluados (70% Totalmente de Acuerdo y 30% De Acuerdo) afirmó la conveniencia de diligenciar el diagnóstico matutino en un lapso inferior a sesenta segundos. La baja fricción operativa es un factor determinante para la adherencia; cuestionarios extensos provocan que el usuario omita el reporte. Este requerimiento fue resuelto en el software mediante una interfaz modal basada en selectores visuales táctiles (chips interactivos) que capturan dolor, energía y entorno con apenas cuatro toques de pantalla."
    }
]

# Insertar cada item con su tabla en el documento
for item in survey_items:
    add_p_before(insert_target_p, item["title"], bold=True, size=11, space_after=4)
    add_p_before(insert_target_p, item["question"], italic=True, size=10, space_after=6)
    
    # Crear tabla de 7 filas (Encabezado + 5 opciones + Total) x 3 columnas
    # Usaremos insert_paragraph_before para ubicarla
    p_tbl = insert_target_p.insert_paragraph_before()
    p_tbl.paragraph_format.space_before = Pt(2)
    p_tbl.paragraph_format.space_after = Pt(4)
    
    tbl = doc.add_table(rows=7, cols=3)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    # Mover la tabla antes de insert_target_p en el XML
    p_tbl._p.addprevious(tbl._tbl)
    
    headers = ["Alternativa de Respuesta", "Frecuencia Absoluta (fa)", "Frecuencia Relativa (%)"]
    for c_idx, h in enumerate(headers):
        c = tbl.cell(0, c_idx)
        c.text = h
        format_cell(c, bg_color="0F766E", bold=True, font_size=8.5, align=WD_ALIGN_PARAGRAPH.CENTER, text_color="FFFFFF")
        
    options = [
        ("Totalmente de Acuerdo (TA)", item["fa"][0], f"{item['fr'][0]}%"),
        ("De Acuerdo (DA)", item["fa"][1], f"{item['fr'][1]}%"),
        ("Neutral (N)", item["fa"][2], f"{item['fr'][2]}%"),
        ("En Desacuerdo (ED)", item["fa"][3], f"{item['fr'][3]}%"),
        ("Totalmente en Desacuerdo (TD)", item["fa"][4], f"{item['fr'][4]}%"),
        ("Total", 10, "100%")
    ]
    
    for r_idx, (opt, fa_val, fr_val) in enumerate(options):
        c0 = tbl.cell(r_idx+1, 0)
        c0.text = opt
        format_cell(c0, bg_color="F8FAFC" if r_idx%2==0 else "FFFFFF", bold=(r_idx==5), font_size=8, align=WD_ALIGN_PARAGRAPH.LEFT)
        
        c1 = tbl.cell(r_idx+1, 1)
        c1.text = str(fa_val)
        format_cell(c1, bg_color="F8FAFC" if r_idx%2==0 else "FFFFFF", bold=(r_idx==5), font_size=8, align=WD_ALIGN_PARAGRAPH.CENTER)
        
        c2 = tbl.cell(r_idx+1, 2)
        c2.text = fr_val
        format_cell(c2, bg_color="F8FAFC" if r_idx%2==0 else "FFFFFF", bold=(r_idx==5), font_size=8, align=WD_ALIGN_PARAGRAPH.CENTER)
        
    add_p_before(insert_target_p, "Fuente: Datos recopilados por el autor, Guerra (2026).", italic=True, size=8.5, space_after=6)
    add_p_before(insert_target_p, item["analysis"], space_after=12)

# Insertar Tabla Resumen Matriz de Resultados
add_p_before(insert_target_p, "Cuadro 1I. Matriz Consolidada de Resultados Diagnósticos y Requerimientos de Software", bold=True, size=11, space_after=6)

p_tbl_res = insert_target_p.insert_paragraph_before()
tbl_res = doc.add_table(rows=9, cols=5)
tbl_res.alignment = WD_TABLE_ALIGNMENT.CENTER
p_tbl_res._p.addprevious(tbl_res._tbl)

headers_res = ["Ítem", "Dimensión Técnica Evaluada", "Aceptación Favorable", "Postura Neutral / En Desacuerdo", "Requerimiento de Software Derivado"]
for c_idx, h in enumerate(headers_res):
    c = tbl_res.cell(0, c_idx)
    c.text = h
    format_cell(c, bg_color="0F766E", bold=True, font_size=8, align=WD_ALIGN_PARAGRAPH.CENTER, text_color="FFFFFF")

matrix_data = [
    ("1", "Adaptabilidad ante fatiga y dolor", "90% (TA+DA)", "10% Neutral / 0% ED", "RF-02 Check-in de Estado Actual y RPE"),
    ("2", "Variedad y memoria de equipamiento", "90% (TA+DA)", "10% Neutral / 0% ED", "RF-03 Memoria Persistente de Equipo"),
    ("3", "Asistencia conversacional con IA", "90% (TA+DA)", "10% Neutral / 0% ED", "RF-03 Coach IA con Gemini API"),
    ("4", "Tutoría didáctica y visual 3D", "90% (TA+DA)", "10% Neutral / 0% ED", "RF-06 Tutoría Biomecánica y Visor 3D"),
    ("5", "Consola de supervisión y alertas rojas", "100% (TA+DA)", "0% Neutral / 0% ED", "RF-07 Consola Entrenador y Alertas"),
    ("6", "Seguimiento motivacional y consistencia", "100% (TA+DA)", "0% Neutral / 0% ED", "RF-09 Reportes en Formato PDF"),
    ("7", "Rendimiento, baja latencia y uptime", "100% (TA+DA)", "0% Neutral / 0% ED", "RNF-02 Latencia <3s y RNF-01 Nube"),
    ("8", "Agilidad en registro y baja fricción", "100% (TA+DA)", "0% Neutral / 0% ED", "RNF-03 Ergonomía Visual Material Design")
]

for r_idx, row in enumerate(matrix_data):
    for c_idx, val in enumerate(row):
        c = tbl_res.cell(r_idx+1, c_idx)
        c.text = val
        format_cell(c, bg_color="F8FAFC" if r_idx%2==0 else "FFFFFF", bold=(c_idx==0), font_size=7.5, align=WD_ALIGN_PARAGRAPH.CENTER if c_idx in [0,2,3] else WD_ALIGN_PARAGRAPH.LEFT)

add_p_before(insert_target_p, "Fuente: Elaboración propia, Guerra (2026).", italic=True, size=8.5, space_after=16)

# Guardar documento
doc.save(out_desktop)
doc.save(out_docs)
doc.save(out_downloads)

print(f"Tesis actualizada exitosamente con resultados analiticos completos: {out_desktop} ({os.path.getsize(out_desktop)} bytes)")
