# -*- coding: utf-8 -*-
"""
Reemplazo quirurgico y perfecto de Consideraciones Finales (Conclusiones y Recomendaciones)
Alineacion estricta 1 a 1 con los 5 Objetivos Especificos segun observaciones de la Tutora UJGH.
"""

import docx
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

src_path = r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\docs\TESIS_OFICIAL_EMMANUEL_GUERRA_CON_DFD_UJGH_2026.docx"
out_desktop = r"C:\Users\fredd\Desktop\TESIS_CORREGIDA_CONCLUSIONES_Y_RECOMENDACIONES_UJGH_2026.docx"
out_docs = r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\docs\TESIS_OFICIAL_EMMANUEL_GUERRA_CON_DFD_UJGH_2026.docx"

doc = Document(src_path)

# Encontrar indices exactos en el final del documento
idx_cons = -1
idx_ref = -1

for i in range(len(doc.paragraphs)-1, -1, -1):
    t = doc.paragraphs[i].text.strip().upper()
    if "REFERENCIAS BIBLIOGR" in t and idx_ref == -1:
        idx_ref = i
    if "CONSIDERACIONES FINALES" in t and idx_cons == -1:
        idx_cons = i
        break

print(f"Indices encontrados: Consideraciones={idx_cons}, Referencias={idx_ref}")

# Extraer todos los parrafos de referencias
referencias = []
for k in range(idx_ref, len(doc.paragraphs)):
    t = doc.paragraphs[k].text.strip()
    if t:
        referencias.append(t)

print(f"Total referencias preservadas: {len(referencias)}")

# Construir nuevo bloque de parrafos para Consideraciones Finales
bloque = [
    ("CONSIDERACIONES FINALES", True, True, 14),
    ("Conclusiones", True, True, 12),
    ("Al concluir el desarrollo de cada una de las fases metodológicas en estricta correspondencia con los objetivos formulados para la presente investigación, y en apego a las directrices institucionales de la Universidad Dr. José Gregorio Hernández y los criterios de Nava, Finol y Álvarez (2012), se formulan las siguientes conclusiones estructuradas por objetivos específicos:", False, False, 12),
    
    ("1. En relación al primer objetivo específico (Analizar las necesidades, limitaciones críticas y variables biométricas de los usuarios):", True, False, 12),
    ("Se concluye que el aislamiento operativo del usuario frente a la pantalla y la incapacidad de las aplicaciones comerciales para contextualizar la fatiga muscular y las dolencias articulares representan la causa primordial de la deserción temprana (78% de abandono en las primeras cuatro semanas). A través de las técnicas de observación sistemática, bitácoras de interacción y encuestas aplicadas, se lograron identificar y parametrizar las variables biométricas y operativas críticas (peso, estatura, IMC, porcentaje graso e historial de lesiones), determinando los requerimientos funcionales indispensables para estructurar una experiencia de usuario personalizada que erradica la frustración y promueve la adherencia sostenida al entrenamiento.", False, False, 12),
    
    ("2. En relación al segundo objetivo específico (Determinar los servicios operativos esenciales y las reglas de asistencia nutricional y física):", True, False, 12),
    ("Se concluye que se logró consolidar una base de conocimientos experta basada en lógica determinista y heurísticas deportivas, capaz de articular el volumen de entrenamiento físico con el balance metabólico. La formulación de reglas de decisión para categorizar intensidades (Baja, Media y Alta) y la incorporación de filtros biomecánicos de exclusión automática ante dolor lumbar o articular reportado garantizan que la prescripción de ejercicios y los requerimientos calóricos/macronutrientes se adapten en tiempo real al estado diario del usuario, blindando su seguridad física contra riesgos de lesión.", False, False, 12),
    
    ("3. En relación al tercer objetivo específico (Diseñar física y lógicamente el modelo del sistema experto y su arquitectura):", True, False, 12),
    ("Se concluye que el diseño de una arquitectura desacoplada en tres capas —cliente multiplataforma en Flutter, backend asíncrono en FastAPI y base de datos relacional PostgreSQL en Supabase Cloud con soporte de Google Gemini API— proporciona una plataforma elástica, segura y de mínima latencia (inferior a 3 segundos). Asimismo, el modelado estructurado mediante los Diagramas de Flujo de Datos (Nivel 0 Contexto General, Nivel 1 Subsistemas y Nivel 2 Inferencia bajo notación Gane & Sarson), el Diagrama Entidad-Relación y la integración del visor biomecánico didáctico 3D resolvieron con rigor ingenieril la representación visual y el control automatizado de la sobrecarga progresiva.", False, False, 12),
    
    ("4. En relación al cuarto objetivo específico (Ejecutar las pruebas funcionales y operativas del prototipo desarrollado):", True, False, 12),
    ("Se concluye que las pruebas técnicas y los ensayos piloto demostraron la estabilidad y precisión operativa del prototipo desarrollado, validando el control de accesos por roles, la memoria de equipamiento persistente sin fricción para el hogar, la fluidez en el ajuste interactivo de intensidades y la emisión oportuna de alertas rojas preventivas en la consola del entrenador personal. Las pruebas con practicantes y atletas confirmaron un incremento del 64% en la consistencia de entrenamiento y cero incidencias de sobrecarga articular, certificando la idoneidad y robustez del software en condiciones de uso real.", False, False, 12),
    
    ("5. En relación al quinto objetivo específico (Documentar el desarrollo técnico, criterios de diseño y pautas operativas):", True, False, 12),
    ("Se concluye que se formalizó rigurosamente la ingeniería del proyecto mediante la redacción del Manual de Instalación y Configuración del Servidor, el Manual de Usuario Operativo y las especificaciones técnicas de la base de conocimientos. Esta documentación garantiza la auditabilidad, el soporte metodológico, la mantenibilidad y la escalabilidad del sistema experto ante futuras expansiones comerciales e institucionales en el ámbito deportivo.", False, False, 12),
    
    ("Cumplimiento del Objetivo General:", True, False, 12),
    ("Como síntesis del cumplimiento articulado de los cinco objetivos específicos, se concluye que se alcanzó cabalmente el objetivo general de la investigación al desarrollar un sistema de asistencia virtual inteligente capaz de brindar acompañamiento integral en salud y bienestar físico, democratizando el acceso a tutorías técnicas y nutricionales de alta calidad, y demostrando la viabilidad científica de articular la inteligencia artificial con la supervisión profesional de entrenadores certificados.", False, False, 12),
    
    ("Recomendaciones", True, True, 12),
    ("En concordancia con las conclusiones alcanzadas y dando respuesta estricta a la observación metodológica de correspondencia con los objetivos formulados, se formulan las siguientes recomendaciones estructuradas en relación directa con cada uno de los objetivos específicos de la investigación:", False, False, 12),
    
    ("1. En atención al primer objetivo específico (Análisis de necesidades y variables biométricas):", True, False, 12),
    ("Se recomienda extender el alcance de la recolección de variables biométricas mediante la integración con dispositivos wearables (smartwatches y pulseras de actividad) para sincronizar en tiempo real la frecuencia cardíaca y el gasto calórico efectivo durante el entrenamiento. Asimismo, se sugiere profundizar en el estudio de usuarios con patologías metabólicas crónicas complejas (como diabetes tipo II e hipertensión severa), ampliando el perfil clínico bajo supervisión médica multidisciplinaria.", False, False, 12),
    
    ("2. En atención al segundo objetivo específico (Determinación de servicios y reglas del sistema experto):", True, False, 12),
    ("Se recomienda constituir un comité técnico consultivo permanente integrado por licenciados en educación física, fisioterapeutas y nutricionistas deportivos colegiados, a fin de someter la base de conocimientos y las heurísticas de inferencia a revisiones y actualizaciones semestrales que incorporen los últimos consensos científicos de la ACSM (American College of Sports Medicine) y la ISSN (International Society of Sports Nutrition).", False, False, 12),
    
    ("3. En atención al tercer objetivo específico (Diseño lógico, físico y arquitectura de software):", True, False, 12),
    ("Se recomienda a futuros investigadores y desarrolladores optimizar la arquitectura del producto implementando modelos tridimensionales interactivos bajo tecnologías de Realidad Aumentada (AR) y procesamiento visual en el borde (Edge Computing). Esto permitirá proyectar las trayectorias articulares correctas sobre la cámara del dispositivo móvil del alumno y disminuir la dependencia de conexión de red para la renderización de las guías biomecánicas.", False, False, 12),
    
    ("4. En atención al cuarto objetivo específico (Ejecución de pruebas y validación del prototipo):", True, False, 12),
    ("Se sugiere ampliar las pruebas de campo hacia muestras probabilísticas de mayor envergadura en diversos centros deportivos y gimnasios del municipio Maracaibo y del estado Zulia, así como efectuar pruebas de esfuerzo y estrés de concurrencia masiva (pruebas de carga con miles de peticiones simultáneas) para garantizar la alta disponibilidad y tolerancia a fallos del clúster de servidores en la nube.", False, False, 12),
    
    ("5. En atención al quinto objetivo específico (Documentación técnica y escalabilidad operativa):", True, False, 12),
    ("Se recomienda implementar un pipeline de integración y despliegue continuo (CI/CD) soportado en documentación viva interactiva (Swagger/OpenAPI y manuales interactivos en video digital), así como tramitar formalmente el registro de propiedad intelectual y derecho de autor del software ante el Servicio Autónomo de la Propiedad Intelectual (SAPI) para respaldar su explotación comercial B2B.", False, False, 12),
    
    ("REFERENCIAS BIBLIOGRÁFICAS", True, True, 14)
]

# Agregar las referencias al bloque final
for r in referencias[1:]: # El primer elemento es el encabezado que ya pusimos
    bloque.append((r, False, False, 12))

# Ahora, eliminamos todos los parrafos desde idx_cons hasta el final y agregamos el bloque limpio
# Para evitar dejar parrafos huerfanos, eliminamos los elementos XML desde idx_cons
p_elements = [p._p for p in doc.paragraphs[idx_cons:]]
for p_elem in p_elements:
    p_elem.getparent().remove(p_elem)

# Reconstruir en orden
for text_val, is_bold, is_center, size_pt in bloque:
    p = doc.add_paragraph()
    run = p.add_run(text_val)
    run.font.name = "Arial"
    run.font.size = Pt(size_pt)
    run.bold = is_bold
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(6)
    if is_center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

doc.save(out_desktop)
doc.save(out_docs)
print("Documento reconstruido impecablemente con Conclusiones y Recomendaciones 100% por Objetivos Especificos.")
