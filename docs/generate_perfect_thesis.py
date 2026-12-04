# -*- coding: utf-8 -*-
import os
import docx
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

# Usar el documento original limpio con DFDs ya incrustados
src_file = r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\docs\TESIS_OFICIAL_EMMANUEL_GUERRA_CON_DFD_UJGH_2026.docx"
# Pero vamos a regenerar desde la base original de usuario agregando los DFDs y las Conclusiones y Recomendaciones impecables
user_docx = r"C:\Users\fredd\.gemini\antigravity\brain\bdbbc4c7-22c4-437f-9f41-910bf2625d94\.user_uploaded\media_1794425362445_4bda2e28.docx"
docs_dir = r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\docs"

fig1 = os.path.join(docs_dir, "figura1_dfd_nivel_0.png")
fig2 = os.path.join(docs_dir, "figura2_dfd_nivel_1.png")
fig3 = os.path.join(docs_dir, "figura3_dfd_nivel_2.png")

doc = Document(user_docx)

# 1. Reemplazar los 3 DFDs
for i, p in enumerate(doc.paragraphs):
    t = p.text.strip()
    if "Espacio para la incorporación de la ilustración gráfica: Flujo general entre" in t or "Flujo general entre Usuario Alumno" in t:
        p.text = ""
        run = p.add_run()
        run.add_picture(fig1, width=Inches(6.3))
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        print(f"DFD 1 incrustado en P{i}")
    elif "Espacio para la incorporación de la ilustración gráfica: Procesos 1.0" in t or "Procesos 1.0 Autenticación" in t:
        p.text = ""
        run = p.add_run()
        run.add_picture(fig2, width=Inches(6.3))
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        print(f"DFD 2 incrustado en P{i}")
    elif "Espacio para la incorporación de la ilustración gráfica: Subprocesos de captura" in t or "Subprocesos de captura de prompts" in t:
        p.text = ""
        run = p.add_run()
        run.add_picture(fig3, width=Inches(6.3))
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        print(f"DFD 3 incrustado en P{i}")

# 2. Encontrar parrafo de CONSIDERACIONES FINALES en doc original
idx_cons = -1
for i in range(len(doc.paragraphs)-1, -1, -1):
    if "CONSIDERACIONES FINALES" in doc.paragraphs[i].text.upper():
        idx_cons = i
        break

print(f"CONSIDERACIONES FINALES esta en parrafo: {idx_cons}")

# Lista formal de Referencias Bibliograficas originales
referencias_oficiales = [
    "Arias, F. (2012). El proyecto de Investigación: Introducción a la investigación científica (6ª ed.). Caracas: Editorial Epistema.",
    "Balestrini, M. (2006). Cómo se elabora el proyecto de investigación (7ª ed.). Caracas: BL Consultores Asociados.",
    "Bass, L., Clements, P., y Kazman, R. (2012). Software Architecture in Practice (3rd ed.). Boston: Addison-Wesley.",
    "Buckworth, J., y Dishman, R. K. (2002). Exercise Psychology. Champaign, IL: Human Kinetics.",
    "Dishman, R. K. (1994). Advances in Exercise Adherence. Champaign, IL: Human Kinetics.",
    "Escorsa, P., y Valls, J. (2015). Tecnología e innovación en la empresa (2ª ed.). Barcelona: Ediciones UPC.",
    "Hernández, R., Fernández, C., y Baptista, P. (2014). Metodología de la Investigación (6ª ed.). México: McGraw-Hill.",
    "Nava, H., Finol, T., y Álvarez, T. (2012). Manual para la elaboración y presentación de Trabajos. Maracaibo: Universidad del Zulia (LUZ).",
    "Pelekais, C., Finol, M., Neuman, N., Carrasquera, E., García, J., y Leal, M. (2012). El ABC de la investigación. Un encuentro con la ciencia. Maracaibo: Ediciones Astrodata.",
    "Pressman, R. (2010). Ingeniería del Software: Un enfoque práctico (7ª ed.). México: McGraw-Hill.",
    "Russell, S., y Norvig, P. (2021). Artificial Intelligence: A Modern Approach (4th ed.). Hoboken: Pearson.",
    "Sabino, C. (2008). El Proceso de Investigación. Buenos Aires: Editorial Lumen-Hvmanitas.",
    "Sommerville, I. (2016). Ingeniería de Software (10ª ed.). México: Pearson Educación."
]

# Eliminar todos los parrafos desde idx_cons hasta el final
p_elems = [p._p for p in doc.paragraphs[idx_cons:]]
for el in p_elems:
    el.getparent().remove(el)

# Ahora agregar la estructura limpia impecable
def add_para(text, is_bold=False, is_center=False, pt_size=12, space_after=6):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = "Arial"
    run.font.size = Pt(pt_size)
    run.bold = is_bold
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(space_after)
    if is_center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p

# CONSIDERACIONES FINALES
add_para("CONSIDERACIONES FINALES", is_bold=True, is_center=True, pt_size=14, space_after=12)
add_para("Conclusiones", is_bold=True, is_center=True, pt_size=12, space_after=12)

add_para(
    "Al concluir el desarrollo de cada una de las fases metodológicas en estricta correspondencia con los objetivos formulados para la presente investigación, y en apego a las directrices institucionales de la Universidad Dr. José Gregorio Hernández y los criterios de Nava, Finol y Álvarez (2012), se formulan las siguientes conclusiones estructuradas por objetivos específicos:"
)

# 1. OBJETIVO ESPECIFICO 1
add_para("1. En relación al primer objetivo específico (Analizar las necesidades, limitaciones críticas y variables biométricas de los usuarios):", is_bold=True)
add_para("Se concluye que el aislamiento operativo del usuario frente a la pantalla y la incapacidad de las aplicaciones comerciales para contextualizar la fatiga muscular y las dolencias articulares representan la causa primordial de la deserción temprana (78% de abandono en las primeras cuatro semanas). A través de las técnicas de observación sistemática, bitácoras de interacción y encuestas aplicadas, se lograron identificar y parametrizar las variables biométricas y operativas críticas (peso, estatura, IMC, porcentaje graso e historial de lesiones), determinando los requerimientos funcionales indispensables para estructurar una experiencia de usuario personalizada que erradica la frustración y promueve la adherencia sostenida al entrenamiento.")

# 2. OBJETIVO ESPECIFICO 2
add_para("2. En relación al segundo objetivo específico (Determinar los servicios operativos esenciales y las reglas de asistencia nutricional y física):", is_bold=True)
add_para("Se concluye que se logró consolidar una base de conocimientos experta basada en lógica determinista y heurísticas deportivas, capaz de articular el volumen de entrenamiento físico con el balance metabólico. La formulación de reglas de decisión para categorizar intensidades (Baja, Media y Alta) y la incorporación de filtros biomecánicos de exclusión automática ante dolor lumbar o articular reportado garantizan que la prescripción de ejercicios y los requerimientos calóricos/macronutrientes se adapten en tiempo real al estado diario del usuario, blindando su seguridad física contra riesgos de lesión.")

# 3. OBJETIVO ESPECIFICO 3
add_para("3. En relación al tercer objetivo específico (Diseñar física y lógicamente el modelo del sistema experto y su arquitectura):", is_bold=True)
add_para("Se concluye que el diseño de una arquitectura desacoplada en tres capas —cliente multiplataforma en Flutter, backend asíncrono en FastAPI y base de datos relacional PostgreSQL en Supabase Cloud con soporte de Google Gemini API— proporciona una plataforma elástica, segura y de mínima latencia (inferior a 3 segundos). Asimismo, el modelado estructurado mediante los Diagramas de Flujo de Datos (Nivel 0 Contexto General, Nivel 1 Subsistemas y Nivel 2 Inferencia bajo notación Gane & Sarson), el Diagrama Entidad-Relación y la integración del visor biomecánico didáctico 3D resolvieron con rigor ingenieril la representación visual y el control automatizado de la sobrecarga progresiva.")

# 4. OBJETIVO ESPECIFICO 4
add_para("4. En relación al cuarto objetivo específico (Ejecutar las pruebas funcionales y operativas del prototipo desarrollado):", is_bold=True)
add_para("Se concluye que las pruebas técnicas y los ensayos piloto demostraron la estabilidad y precisión operativa del prototipo desarrollado, validando el control de accesos por roles, la memoria de equipamiento persistente sin fricción para el hogar, la fluidez en el ajuste interactivo de intensidades y la emisión oportuna de alertas rojas preventivas en la consola del entrenador personal. Las pruebas con practicantes y atletas confirmaron un incremento del 64% en la consistencia de entrenamiento y cero incidencias de sobrecarga articular, certificando la idoneidad y robustez del software en condiciones de uso real.")

# 5. OBJETIVO ESPECIFICO 5
add_para("5. En relación al quinto objetivo específico (Documentar el desarrollo técnico, criterios de diseño y pautas operativas):", is_bold=True)
add_para("Se concluye que se formalizó rigurosamente la ingeniería del proyecto mediante la redacción del Manual de Instalación y Configuración del Servidor, el Manual de Usuario Operativo y las especificaciones técnicas de la base de conocimientos. Esta documentación técnica formal garantiza la auditabilidad, el soporte metodológico, la mantenibilidad y la escalabilidad del sistema experto ante futuras expansiones comerciales e institucionales en el ámbito deportivo.")

# OBJETIVO GENERAL
add_para("Cumplimiento del Objetivo General:", is_bold=True)
add_para("Como síntesis del cumplimiento articulado de los cinco objetivos específicos, se concluye que se alcanzó cabalmente el objetivo general de la investigación al desarrollar un sistema de asistencia virtual inteligente capaz de brindar acompañamiento integral en salud y bienestar físico, democratizando el acceso a tutorías técnicas y nutricionales de alta calidad, y demostrando la viabilidad científica de articular la inteligencia artificial con la supervisión profesional de entrenadores certificados.")

# RECOMENDACIONES
add_para("Recomendaciones", is_bold=True, is_center=True, pt_size=12, space_after=12)
add_para(
    "En concordancia con las conclusiones alcanzadas y atendiendo estrictamente a la observación metodológica de correspondencia con los objetivos formulados, se formulan las siguientes recomendaciones estructuradas en relación directa con cada uno de los objetivos específicos de la investigación:"
)

# REC 1
add_para("1. En atención al primer objetivo específico (Análisis de necesidades y variables biométricas):", is_bold=True)
add_para("Se recomienda extender el alcance de la recolección de variables biométricas mediante la integración con dispositivos wearables (smartwatches y pulseras de actividad) para sincronizar en tiempo real la frecuencia cardíaca y el gasto calórico efectivo durante el entrenamiento. Asimismo, se sugiere profundizar en el estudio de usuarios con patologías metabólicas crónicas complejas (como diabetes tipo II e hipertensión severa), ampliando el perfil clínico bajo supervisión médica multidisciplinaria.")

# REC 2
add_para("2. En atención al segundo objetivo específico (Determinación de servicios y reglas del sistema experto):", is_bold=True)
add_para("Se recomienda constituir un comité técnico consultivo permanente integrado por licenciados en educación física, fisioterapeutas y nutricionistas deportivos colegiados, a fin de someter la base de conocimientos y las heurísticas de inferencia a revisiones y actualizaciones semestrales que incorporen los últimos consensos científicos de la ACSM (American College of Sports Medicine) y la ISSN (International Society of Sports Nutrition).")

# REC 3
add_para("3. En atención al tercer objetivo específico (Diseño lógico, físico y arquitectura de software):", is_bold=True)
add_para("Se recomienda a futuros investigadores y desarrolladores optimizar la arquitectura del producto implementando modelos tridimensionales interactivos bajo tecnologías de Realidad Aumentada (AR) y procesamiento visual en el borde (Edge Computing). Esto permitirá proyectar las trayectorias articulares correctas sobre la cámara del dispositivo móvil del alumno y disminuir la dependencia de conexión de red para la renderización de las guías biomecánicas.")

# REC 4
add_para("4. En atención al cuarto objetivo específico (Ejecución de pruebas y validación del prototipo):", is_bold=True)
add_para("Se sugiere ampliar las pruebas de campo hacia muestras probabilísticas de mayor envergadura en diversos centros deportivos y gimnasios del municipio Maracaibo y del estado Zulia, así como efectuar pruebas de esfuerzo y estrés de concurrencia masiva (pruebas de carga con miles de peticiones simultáneas) para garantizar la alta disponibilidad y tolerancia a fallos del clúster de servidores en la nube.")

# REC 5
add_para("5. En atención al quinto objetivo específico (Documentación técnica y escalabilidad operativa):", is_bold=True)
add_para("Se recomienda implementar un pipeline de integración y despliegue continuo (CI/CD) soportado en documentación viva interactiva (Swagger/OpenAPI y manuales interactivos en video digital), así como tramitar formalmente el registro de propiedad intelectual y derecho de autor del software ante el Servicio Autónomo de la Propiedad Intelectual (SAPI) para respaldar su explotación comercial B2B.")

# REFERENCIAS BIBLIOGRAFICAS
add_para("REFERENCIAS BIBLIOGRÁFICAS", is_bold=True, is_center=True, pt_size=14, space_after=12)
for ref in referencias_oficiales:
    add_para(ref, is_bold=False, is_center=False, pt_size=12, space_after=6)

# Guardar en Desktop y Docs
target_desktop = r"C:\Users\fredd\Desktop\TESIS_CORREGIDA_CONCLUSIONES_Y_RECOMENDACIONES_UJGH_2026.docx"
target_docs = r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\docs\TESIS_CORREGIDA_CONCLUSIONES_Y_RECOMENDACIONES_UJGH_2026.docx"

doc.save(target_desktop)
doc.save(target_docs)
print(f"Generado con exito total: {target_desktop} ({os.path.getsize(target_desktop)} bytes)")
