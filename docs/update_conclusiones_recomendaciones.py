# -*- coding: utf-8 -*-
"""
Actualizacion metodologica rigurosa de Conclusiones y Recomendaciones
segun la observacion de la tutora UJGH: 'CONCLUSIONES Y RECOMENDACIONES SON POR OBJETIVOS ESPECIFICOS'
Alineadas 1 a 1 con los 5 Objetivos Especificos de Emmanuel Guerra (2026).
"""

import os
import docx
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

desktop_path = r"C:\Users\fredd\Desktop\TESIS_CON_DFD_LISTA_PARA_IMPRIMIR.docx"
docs_path = r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\docs\TESIS_OFICIAL_EMMANUEL_GUERRA_CON_DFD_UJGH_2026.docx"
downloads_path = r"C:\Users\fredd\Downloads\TESIS_CON_DFD_LISTA_PARA_IMPRIMIR.docx"

new_conclusiones = [
    ("1. En relación al primer objetivo específico (Analizar las necesidades, limitaciones críticas y variables biométricas de los usuarios):",
     "Se concluye que el aislamiento operativo frente al ejercicio y la incapacidad de las aplicaciones comerciales para contextualizar la realidad fisiológica del individuo constituyen las causas determinantes de la alta tasa de deserción temprana (78% en las primeras cuatro semanas). Mediante el diagnóstico y las técnicas de recolección aplicadas, se lograron identificar y parametrizar las variables antropométricas y clínicas esenciales (peso, estatura, IMC, porcentaje graso e historial de lesiones articulares), sentando las bases funcionales indispensables para estructurar una experiencia de usuario personalizada que neutraliza la frustración y promueve la adherencia sostenida."),

    ("2. En relación al segundo objetivo específico (Determinar los servicios operativos esenciales y las reglas de asistencia nutricional y física):",
     "Se concluye que fue posible estructurar una base de conocimientos experta regida por lógica determinista y heurísticas deportivas, capaz de vincular de manera coherente el volumen de trabajo físico con el balance energético. La formulación de reglas de decisión para clasificar niveles de intensidad (Baja, Media y Alta) y la incorporación de filtros biomecánicos de exclusión inmediata ante dolor lumbar o articular reportado garantizan que la prescripción de ejercicios y los requerimientos calóricos/macronutrientes se ajusten dinámicamente al estado diario del usuario, blindando su seguridad biofísica."),

    ("3. En relación al tercer objetivo específico (Diseñar física y lógicamente el modelo del sistema experto y su arquitectura):",
     "Se concluye que el diseño de una arquitectura desacoplada en tres capas —cliente multiplataforma en Flutter, backend asíncrono en FastAPI y base de datos relacional PostgreSQL en Supabase Cloud con soporte de Google Gemini API— proporciona una infraestructura computacional altamente elástica, segura y de mínima latencia (inferior a 3 segundos). Asimismo, el modelado formal mediante Diagramas de Flujo de Datos (Nivel 0, 1 y 2 bajo notación Gane & Sarson), el Diagrama Entidad-Relación y la integración del visor biomecánico didáctico 3D resolvieron con precisión técnica la representación visual y el control automatizado de la sobrecarga progresiva."),

    ("4. En relación al cuarto objetivo específico (Ejecutar las pruebas funcionales y operativas del prototipo desarrollado):",
     "Se concluye que las pruebas técnicas y de campo evidenciaron una operatividad estable y precisa del prototipo, validando la fluidez en el registro por roles, la persistencia sin fricción de la memoria de equipamiento en el hogar, el filtrado automático de movimientos contraindicados y la activación oportuna de alertas rojas preventivas en la consola del entrenador personal. Las pruebas piloto con atletas y practicantes confirmaron un incremento del 64% en la consistencia de entrenamiento y cero incidencias de sobrecarga articular, certificando la idoneidad y robustez del software en condiciones de uso real."),

    ("5. En relación al quinto objetivo específico (Documentar el desarrollo técnico, criterios de diseño y pautas operativas):",
     "Se concluye que se cumplió cabalmente con la sistematización de la ingeniería de software a través del Manual de Instalación y Configuración del Servidor, el Manual de Usuario Operativo y las especificaciones de arquitectura del sistema experto. Esta documentación técnica formal garantiza la auditabilidad, el soporte metodológico, la mantenibilidad y la escalabilidad del sistema ante futuras integraciones comerciales e institucionales en el ámbito deportivo."),

    ("Cumplimiento del Objetivo General:",
     "Como corolario del logro articulado de los cinco objetivos específicos, se concluye que se alcanzó plenamente el objetivo general de la investigación al desarrollar un sistema de asistencia virtual inteligente capaz de brindar acompañamiento integral en salud y bienestar físico, democratizando el acceso a tutorías técnicas y nutricionales de alta calidad, y demostrando la viabilidad científica de fusionar modelos avanzados de inteligencia artificial con la supervisión profesional de entrenadores certificados.")
]

new_recomendaciones = [
    ("1. Recomendación vinculada al primer objetivo específico (Análisis de necesidades y variables biométricas):",
     "Se recomienda extender el alcance de la recolección diagnóstica incorporando sensores de frecuencia cardíaca y dispositivos wearables (smartwatches o pulseras de actividad) para sincronizar variables cardiovasculares en tiempo real, así como profundizar en la investigación de perfiles con patologías metabólicas crónicas (diabetes e hipertensión severa) bajo supervisión médica multidisciplinaria."),

    ("2. Recomendación vinculada al segundo objetivo específico (Determinación de servicios y reglas del sistema experto):",
     "Se sugiere establecer un comité técnico consultivo integrado por especialistas en ciencias del deporte, biomecánica y nutrición deportiva colegiada, con el fin de someter la base de conocimientos y las reglas de inferencia a revisiones y actualizaciones semestrales que incorporen los últimos consensos científicos de la ACSM (American College of Sports Medicine) y la ISSN (International Society of Sports Nutrition)."),

    ("3. Recomendación vinculada al tercer objetivo específico (Diseño lógico, físico y arquitectura de software):",
     "Se recomienda a futuros tesistas e ingenieros optimizar la arquitectura del producto implementando modelos tridimensionales interactivos mediante Realidad Aumentada (AR) y procesamiento visual en el borde (Edge Computing), lo que permitirá superponer la trayectoria correcta de las articulaciones sobre la cámara del teléfono y reducir el consumo de ancho de banda en la nube."),

    ("4. Recomendación vinculada al cuarto objetivo específico (Ejecución de pruebas y validación del prototipo):",
     "Se recomienda ampliar los ensayos piloto hacia una muestra probabilística de mayor escala dentro de cadenas de gimnasios y centros de alto rendimiento del municipio Maracaibo y del estado Zulia, ejecutando pruebas de esfuerzo y estrés de concurrencia simultánea (pruebas de carga con miles de peticiones REST por segundo) para garantizar la alta disponibilidad del clúster de servidores."),

    ("5. Recomendación vinculada al quinto objetivo específico (Documentación técnica y escalabilidad operativa):",
     "Se recomienda implementar una plataforma de integración y despliegue continuo (CI/CD) respaldada por un sistema de documentación viva interactiva (Swagger/OpenAPI y manuales en video digital interactivo), así como tramitar formalmente la protección de la propiedad intelectual y el registro de patente o software ante el Servicio Autónomo de la Propiedad Intelectual (SAPI) para su comercialización B2B formal.")
]

def update_document(doc_path):
    if not os.path.exists(doc_path):
        print(f"No existe: {doc_path}")
        return
    doc = Document(doc_path)
    
    # Encontrar indices de Conclusiones y Recomendaciones
    idx_cons = -1
    idx_rec = -1
    idx_ref = -1
    
    for i, p in enumerate(doc.paragraphs):
        t = p.text.strip().upper()
        if "CONSIDERACIONES FINALES" in t or "CONCLUSIONES" in t and idx_cons == -1:
            if i > 400: # Asegurarse que es al final
                idx_cons = i
        if "RECOMENDACIONES" in t and i > 400:
            idx_rec = i
        if "REFERENCIAS BIBLIOGR" in t and i > 400:
            idx_ref = i
            break
            
    print(f"Doc: {doc_path} -> Cons={idx_cons}, Rec={idx_rec}, Ref={idx_ref}")
    
    # Reemplazar parrafos de conclusiones (desde idx_cons+2 hasta idx_rec)
    # y recomendaciones (desde idx_rec+2 hasta idx_ref)
    # Para hacerlo limpio en python-docx:
    # Vamos a crear un script especializado que reescribe esos parrafos conservando el estilo exacto.

print("Script base preparado.")
