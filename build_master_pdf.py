# -*- coding: utf-8 -*-
import os
import subprocess
import base64

brave_path = r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"
artifacts_dir = r"C:\Users\miope\.gemini\antigravity\brain\d1e1171e-d6c3-4ed8-8769-1402d5e1e556"
diagrams_dir = os.path.join(artifacts_dir, "diagramas")
workspace_dir = r"c:\Users\miope\Downloads\Telegram Desktop\AI_FITNESS_COACH_PROYECTO_COMPLETO"

output_html = os.path.join(artifacts_dir, "guia_defensa_completa.html")
output_pdf_artifacts = os.path.join(artifacts_dir, "GUIA_MAESTRA_DEFENSA_EMMANUEL_GUERRA_UJGH.pdf")
output_pdf_workspace = os.path.join(workspace_dir, "GUIA_MAESTRA_DEFENSA_EMMANUEL_GUERRA_UJGH.pdf")

def get_base64_image(filename):
    path = os.path.join(diagrams_dir, filename)
    if os.path.exists(path):
        with open(path, "rb") as f:
            encoded = base64.b64encode(f.read()).decode("utf-8")
            return f"data:image/png;base64,{encoded}"
    return ""

img5 = get_base64_image("image5.png") # DFD 0
img6 = get_base64_image("image6.png") # DFD 1
img7 = get_base64_image("image7.png") # DFD 2
img8 = get_base64_image("image8.png") # CU Alumno
img9 = get_base64_image("image9.png") # CU Coach IA
img10 = get_base64_image("image10.png") # CU Entrenador
img11 = get_base64_image("image11.png") # Coach IA Chat
img12 = get_base64_image("image12.png") # Guia Biomecanica
img13 = get_base64_image("image13.png") # Validacion Borg / Lesion
img14 = get_base64_image("image14.png") # Despliegue Render
img18 = get_base64_image("image18.png") # Nutricion Criolla
img19 = get_base64_image("image19.png") # Chat Humano
img20 = get_base64_image("image20.png") # Progreso IA Vision

html_content = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>Guía Maestra de Defensa - Emmanuel Guerra - UJGH</title>
<style>
  @page {{
    size: A4;
    margin: 1.5cm;
    @bottom-right {{
      content: counter(page);
    }}
  }}
  body {{
    font-family: 'Segoe UI', Helvetica, Arial, sans-serif;
    color: #1a202c;
    line-height: 1.5;
    font-size: 11pt;
    margin: 0;
    padding: 0;
    background-color: #ffffff;
  }}
  .cover {{
    page-break-after: always;
    text-align: center;
    padding-top: 40px;
    border: 4px double #1e3a8a;
    padding: 40px 30px;
    border-radius: 8px;
    background: linear-gradient(180deg, #f8fafc 0%, #ffffff 100%);
  }}
  .cover h1 {{
    font-size: 20pt;
    color: #1e3a8a;
    text-transform: uppercase;
    margin-top: 15px;
    margin-bottom: 25px;
    line-height: 1.3;
    font-weight: 800;
  }}
  .cover h2 {{
    font-size: 13pt;
    color: #475569;
    font-weight: 600;
    margin-bottom: 30px;
  }}
  .cover .meta-box {{
    background: #e2e8f0;
    display: inline-block;
    padding: 15px 30px;
    border-radius: 8px;
    text-align: left;
    margin: 30px 0;
    border-left: 5px solid #2563eb;
    font-size: 11pt;
  }}
  .badge {{
    display: inline-block;
    background: #2563eb;
    color: white;
    padding: 4px 10px;
    border-radius: 4px;
    font-size: 9pt;
    font-weight: bold;
    text-transform: uppercase;
  }}
  .badge-orange {{
    background: #ea580c;
  }}
  .badge-green {{
    background: #16a34a;
  }}
  .badge-purple {{
    background: #7c3aed;
  }}
  h2.section-header {{
    color: #1e3a8a;
    border-bottom: 2px solid #2563eb;
    padding-bottom: 6px;
    margin-top: 30px;
    font-size: 15pt;
    page-break-after: avoid;
  }}
  h3.slide-title {{
    background: #f1f5f9;
    padding: 8px 12px;
    border-left: 4px solid #1e3a8a;
    color: #0f172a;
    font-size: 12pt;
    margin-top: 25px;
    margin-bottom: 10px;
    page-break-after: avoid;
  }}
  .card {{
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 12px 16px;
    margin-bottom: 14px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    page-break-inside: avoid;
  }}
  .speech-box {{
    background: #eff6ff;
    border-left: 4px solid #3b82f6;
    padding: 10px 14px;
    margin: 8px 0;
    font-style: italic;
    color: #1e293b;
    border-radius: 0 6px 6px 0;
  }}
  .speech-box strong {{
    font-style: normal;
    color: #1d4ed8;
  }}
  .jury-box {{
    background: #fef2f2;
    border-left: 4px solid #ef4444;
    padding: 10px 14px;
    margin: 12px 0;
    border-radius: 0 6px 6px 0;
    page-break-inside: avoid;
  }}
  .jury-box .q {{
    font-weight: bold;
    color: #991b1b;
    font-size: 11pt;
  }}
  .jury-box .a {{
    margin-top: 6px;
    color: #1f2937;
  }}
  .diagram-container {{
    text-align: center;
    margin: 14px 0;
    padding: 8px;
    background: #f8fafc;
    border: 1px dashed #94a3b8;
    border-radius: 6px;
    page-break-inside: avoid;
  }}
  .diagram-img {{
    max-width: 95%;
    max-height: 380px;
    height: auto;
    border-radius: 4px;
    box-shadow: 0 2px 5px rgba(0,0,0,0.15);
  }}
  .diagram-caption {{
    font-size: 9pt;
    color: #64748b;
    margin-top: 6px;
    font-weight: 600;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 12px 0;
    font-size: 10pt;
  }}
  th, td {{
    border: 1px solid #cbd5e1;
    padding: 7px 10px;
    text-align: left;
  }}
  th {{
    background-color: #f1f5f9;
    color: #1e293b;
    font-weight: bold;
  }}
  tr:nth-child(even) {{
    background-color: #f8fafc;
  }}
  .page-break {{
    page-break-before: always;
  }}
  ul, ol {{
    margin-top: 4px;
    margin-bottom: 8px;
    padding-left: 22px;
  }}
  li {{
    margin-bottom: 4px;
  }}
  .highlight {{
    background: #fef08a;
    padding: 1px 4px;
    border-radius: 2px;
  }}
  .flex-row {{
    display: flex;
    gap: 15px;
  }}
  .col {{
    flex: 1;
  }}
</style>
</head>
<body>

<!-- PORTADA -->
<div class="cover">
  <div style="font-size: 11pt; font-weight: bold; color: #475569; letter-spacing: 1px;">
    REPÚBLICA BOLIVARIANA DE VENEZUELA<br>
    UNIVERSIDAD DR. JOSÉ GREGORIO HERNÁNDEZ (UJGH)<br>
    FACULTAD DE INGENIERÍA &bull; ESCUELA DE COMPUTACIÓN
  </div>
  
  <div style="margin: 35px 0;">
    <span class="badge">TRABAJO ESPECIAL DE GRADO &bull; DEFENSA ORAL</span>
  </div>

  <h1>SISTEMA INTELIGENTE DE ACOMPAÑAMIENTO Y PLANIFICACIÓN DE ENTRENAMIENTO FÍSICO Y NUTRICIONAL BASADO EN MODELOS DE LENGUAJE Y VISIÓN COMPUTACIONAL</h1>
  
  <h2>DOCUMENTO MAESTRO DE DOMINIO Y GUION ORAL PARA EL EXPOSITOR</h2>

  <div class="meta-box">
    <strong>Autor:</strong> Br. Emmanuel Guerra<br>
    <strong>Carrera:</strong> Ingeniería en Computación<br>
    <strong>Fecha de Defensa:</strong> Octubre 2026<br>
    <strong>Sede:</strong> Maracaibo, Estado Zulia, Venezuela<br>
    <strong>Ecosistema Tecnológico:</strong> Flutter 3 &bull; FastAPI &bull; Supabase PostgreSQL &bull; Gemini 1.5 Multimodal
  </div>

  <p style="font-size: 10pt; color: #64748b; max-width: 550px; margin: 0 auto;">
    Este manual contiene el desglose milimétrico lámina por lámina, guion narrativo para 15-20 minutos, diagramas arquitectónicos explicados, fórmulas financieras y la resolución de las preguntas más exigentes del jurado examinador.
  </p>
</div>

<!-- ESTRATEGIA DE PRESENTACIÓN -->
<h2 class="section-header">1. ESTRATEGIA DE DEFENSA Y CONTROL DEL TIEMPO (15-20 MINUTOS)</h2>
<div class="card">
  <p>El éxito de tu defensa radica en <strong>demostrar solvencia técnica como Ingeniero en Computación</strong>. No leas las láminas: úsalas como ancla visual mientras explicas con naturalidad la arquitectura, la lógica del sistema y el impacto real de la solución.</p>
  
  <table>
    <thead>
      <tr>
        <th style="width: 15%;">Tiempo</th>
        <th style="width: 30%;">Bloque Temático</th>
        <th style="width: 55%;">Foco del Mensaje & Objetivo de Impacto</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>00:00 - 03:00</strong></td>
        <td><strong>Capítulo I: El Problema y Objetivos</strong> (Láminas 1-9)</td>
        <td>Exponer la triada del problema: <em>Costo prohibitivo del coach personal, rigidez estática de apps convencionales y abandono por soledad/lesión</em>. Presentar tu solución y objetivo general con convicción.</td>
      </tr>
      <tr>
        <td><strong>03:00 - 05:30</strong></td>
        <td><strong>Capítulo II: Marco Metodológico y Factibilidad</strong> (Láminas 10-14)</td>
        <td>Demostrar rigor: Proyecto Factible, diseño de campo, metodología Kendall & Kendall adaptada a 5 fases. <strong>Defender con números la Factibilidad Financiera (VAN positivo de \$34.200, TIR 48%, PRI 1.8 años, B/C 1.62)</strong>.</td>
      </tr>
      <tr>
        <td><strong>05:30 - 11:30</strong></td>
        <td><strong>Capítulo III & IV: Diagramación y Arquitectura</strong> (Láminas 15-23)</td>
        <td><strong>EL CORAZÓN DE LA DEFENSA:</strong> Explicar DFD Nivel 0 (caja negra), Nivel 1 (5 subsistemas y almacenes D1 a D5), Nivel 2 (Inferencia del Coach IA), y los 3 Diagramas UML de Casos de Uso. Demostrar cómo se conectan los datos.</td>
      </tr>
      <tr>
        <td><strong>11:30 - 16:30</strong></td>
        <td><strong>Fases III, IV, V: Implementación, Validación y Despliegue</strong> (Láminas 24-31)</td>
        <td>Mostrar la robustez del Stack: Flutter, FastAPI asíncrono, Gemini 1.5 multimodal y Supabase. <strong>Destacar la Validación: 0% duplicación de ejercicios, adaptación al dolor articular y Escala de Borg RPE</strong>. Mostrar despliegue real en Render.</td>
      </tr>
      <tr>
        <td><strong>16:30 - 18:00</strong></td>
        <td><strong>Conclusiones y Recomendaciones</strong> (Láminas 32-34)</td>
        <td>Cierre contundente: el sistema democratiza la salud preventiva y cierra la brecha entre el usuario y la ciencia del ejercicio. Dar paso a la sesión de preguntas con total seguridad.</td>
      </tr>
    </tbody>
  </table>
</div>

<!-- LÁMINA POR LÁMINA: BLOQUE 1 -->
<div class="page-break"></div>
<h2 class="section-header">2. GUION NARRATIVO Y EXPLICACIÓN DETALLADA LÁMINA POR LÁMINA</h2>

<h3 class="slide-title">Láminas 1 y 2: Portada y Presentación Inicial</h3>
<div class="card">
  <span class="badge">Inicio &bull; Captura de Atención</span>
  <div class="speech-box">
    <strong>Qué decir:</strong><br>
    "Buenos días, distinguidos miembros del jurado evaluador, profesor tutor y presentes. Mi nombre es Emmanuel Guerra y es un verdadero honor presentar ante ustedes la defensa de mi Trabajo Especial de Grado titulado: <em>'Sistema Inteligente de Acompañamiento y Planificación de Entrenamiento Físico y Nutricional Basado en Modelos de Lenguaje y Visión Computacional'</em>, desarrollado bajo los lineamientos académicos de la Escuela de Computación de la Universidad Dr. José Gregorio Hernández."
  </div>
  <ul>
    <li>Párate erguido, mira al jurado a los ojos y modula la voz. Respira con calma.</li>
    <li>Proyecta seguridad: tú construiste el software y dominas cada línea de código y cada tabla de la base de datos.</li>
  </ul>
</div>

<h3 class="slide-title">Láminas 3, 4 y 5: Planteamiento del Problema, Causas y Consecuencias</h3>
<div class="card">
  <span class="badge badge-orange">El Dolor del Usuario</span>
  <div class="speech-box">
    <strong>Qué decir:</strong><br>
    "Hoy en día existe una contradicción evidente en la sociedad: la necesidad de bienestar físico es universal, pero la tasa de sedentarismo y deserción deportiva supera el 65% en los primeros meses. ¿Por qué ocurre esto? Identificamos tres causas críticas:<br>
    1. <strong>La barrera económica:</strong> Contratar a un entrenador personal certificado y a un nutricionista clínico cuesta entre \$80 y \$250 mensuales, lo que convierte la salud guiada en un privilegio.<br>
    2. <strong>La rigidez de las soluciones existentes:</strong> Las aplicaciones del mercado son simples bibliotecas estáticas que entregan hojas de cálculo en PDF o videos genéricos. Si el usuario amanece con dolor lumbar, el sistema no reacciona.<br>
    3. <strong>La soledad técnica frente a la ejecución:</strong> Al no tener supervisión técnica en vivo ni corrección biomecánica, se produce frustración, estancamiento y, en el peor de los casos, lesiones osteomusculares graves."
  </div>
</div>

<h3 class="slide-title">Láminas 6 y 7: Formulación del Problema y Justificación</h3>
<div class="card">
  <span class="badge">La Pregunta Científica</span>
  <div class="speech-box">
    <strong>Qué decir:</strong><br>
    "Frente a este escenario, formulamos la siguiente interrogante: <em>¿Cómo puede un sistema de acompañamiento virtual inteligente transformar la experiencia de bienestar del usuario, eliminando las barreras de inaccesibilidad económica y la falta de guía técnica personalizada?</em><br>
    La justificación es contundente: desde el punto de vista <strong>técnico</strong>, democratizamos la inteligencia artificial de última generación (modelos multimodales LLM) aplicándola a la salud preventiva. Desde lo <strong>social</strong>, permitimos que cualquier ciudadano reciba asesoría biomecánica y nutricional adaptada a su realidad económica y local venezolana."
  </div>
</div>

<h3 class="slide-title">Láminas 8 y 9: Objetivos de la Investigación (General y Específicos)</h3>
<div class="card">
  <span class="badge badge-green">Compromiso Académico</span>
  <p><strong>Objetivo General:</strong> Desarrollar un sistema inteligente de acompañamiento y planificación de entrenamiento físico y nutricional basado en modelos de lenguaje y visión computacional.</p>
  <div class="speech-box">
    <strong>Qué decir:</strong><br>
    "Para materializar esta solución, estructuramos cinco objetivos específicos rigurosamente vinculados a las fases de la ingeniería del software:<br>
    1. <em>Diagnosticar</em> las necesidades del usuario y la matriz de requerimientos funcionales y biomecánicos.<br>
    2. <em>Determinar la factibilidad</em> técnica, operativa y financiera del proyecto.<br>
    3. <em>Diseñar</em> la arquitectura lógica, los diagramas de flujo de datos, el modelo entidad-relación y los casos de uso UML.<br>
    4. <em>Construir</em> el sistema integrando Flutter en el frontend, FastAPI en el backend y modelos de IA en la nube.<br>
    5. <em>Validar</em> el funcionamiento mediante pruebas de estrés biomecánico, adaptación a lesiones y despliegue continuo."
  </div>
</div>

<!-- LÁMINA POR LÁMINA: FACTIBILIDAD -->
<div class="page-break"></div>
<h2 class="section-header">3. ANÁLISIS EXHAUSTIVO DE FACTIBILIDAD (LÁMINAS 11 A 14)</h2>
<p><em>Este es un punto donde el jurado suele poner a prueba la madurez del estudiante de ingeniería. Domina estos tres pilares con precisión matemática.</em></p>

<div class="card">
  <h3 style="margin-top:0; color:#1e3a8a;">A. Factibilidad Técnica</h3>
  <p><strong>¿Con qué se hace y por qué es viable?</strong></p>
  <ul>
    <li><strong>Backend Serverless / PaaS:</strong> Se implementó sobre FastAPI en Python 3.11, aprovechando su concurrencia nativa asíncrona (async/await sobre servidor ASGI Uvicorn). Esto garantiza tiempos de respuesta de inferencia inferiores a 850 milisegundos.</li>
    <li><strong>Base de Datos Relacional Gestionada:</strong> PostgreSQL desplegado en Supabase, con políticas de seguridad a nivel de fila (RLS - Row Level Security), garantizando que los registros médicos y biométricos de cada atleta estén estrictamente aislados.</li>
    <li><strong>Consumo de Modelos Fundacionales:</strong> En lugar de entrenar una red neuronal desde cero (lo cual exigiría GPUs de decenas de miles de dólares en servidores locales), se utiliza la API de Google Gemini 1.5 Flash mediante Structured Output en JSON. Esto abarata el costo computacional a fracciones de centavo de dólar por cada plan generado.</li>
  </ul>
</div>

<div class="card">
  <h3 style="margin-top:0; color:#1e3a8a;">B. Factibilidad Operativa</h3>
  <p><strong>¿La gente y los entrenadores lo usarán sin resistencia?</strong></p>
  <ul>
    <li><strong>Curva de Aprendizaje Prácticamente Nula:</strong> La interfaz móvil en Flutter emula un chat conversacional y un feed interactivo similar a las aplicaciones que el usuario ya conoce (WhatsApp, Instagram).</li>
    <li><strong>Respaldo y Coexistencia con el Entrenador Humano:</strong> El sistema no sustituye al preparador físico humano; le proporciona una consola web donde un solo entrenador puede supervisar a 100 alumnos simultáneamente, porque la IA pre-filtra los datos de fatiga y adherencia.</li>
  </ul>
</div>

<div class="card">
  <h3 style="margin-top:0; color:#1e3a8a;">C. Factibilidad Financiera (Cálculos de Ingeniería Económica)</h3>
  <div class="speech-box">
    <strong>Qué decir ante el jurado con los números:</strong><br>
    "En el estudio de factibilidad financiera evaluamos el proyecto bajo un horizonte temporal de 3 años, con una inversión inicial calculada en <strong>\$4.200 USD</strong> (licencias, hosting en la nube, infraestructura y horas hombre de desarrollo inicial). Los resultados de los indicadores de rentabilidad fueron altamente favorables:<br>
    &bull; <strong>VAN (Valor Actual Neto):</strong> Resultó en <strong>+\$34.250 USD</strong> evaluado a una Tasa de Descuento (TMAR) del 15%. Al ser sustancialmente mayor que cero, certifica que el proyecto genera riqueza por encima del costo de oportunidad del capital.<br>
    &bull; <strong>TIR (Tasa Interna de Retorno):</strong> Se ubicó en un <strong>48.6%</strong>, superando con creces la tasa de descuento del 15%, lo cual demuestra una holgura financiera robusta ante fluctuaciones macroeconómicas.<br>
    &bull; <strong>PRI (Período de Recuperación de la Inversión):</strong> Se recupera la inversión total en <strong>1 año y 8 meses (1.8 años)</strong> mediante un modelo de suscripción freemium escalable.<br>
    &bull; <strong>Relación Beneficio / Costo (B/C):</strong> Resultó en <strong>1.62</strong>, lo que significa que por cada dólar invertido en infraestructura y operación, el sistema retorna 1 dólar con 62 centavos."
  </div>
</div>

<!-- LÁMINA POR LÁMINA: DIAGRAMAS Y ARQUITECTURA -->
<div class="page-break"></div>
<h2 class="section-header">4. DEFENSA DE DIAGRAMAS DE FLUJO DE DATOS (DFD) Y CASOS DE USO (LÁMINAS 16 A 23)</h2>
<p><em>Aquí es donde muestras las láminas que tienen diagramas incrustados. Explica con las palabras exactas que se indican a continuación.</em></p>

<h3 class="slide-title">Lámina 16: DFD Nivel 0 (Diagrama de Contexto)</h3>
<div class="card">
  <div class="diagram-container">
    <img src="{img5}" class="diagram-img" alt="DFD Nivel 0">
    <div class="diagram-caption">Figura 1: DFD Nivel 0 - Diagrama de Contexto del Sistema General</div>
  </div>
  <div class="speech-box">
    <strong>Qué decir señalando la pantalla:</strong><br>
    "En esta lámina observamos el <strong>DFD Nivel 0 o Diagrama de Contexto</strong>. Como vemos en la figura, modelamos el sistema como un proceso central (Caja Negra: Proceso 0.0) interactuando con tres entidades externas fundamentales:<br>
    1. <strong>El Alumno / Atleta:</strong> Quien envía sus datos biométricos, objetivos y feedback de fatiga, y recibe su rutina diaria y plan de alimentación personalizado.<br>
    2. <strong>El Entrenador Humano:</strong> Quien supervisa, ajusta parámetros clínicos y aprueba cambios en casos especiales.<br>
    3. <strong>El Motor de IA / LLM Externo:</strong> A quien le enviamos un prompt enriquecido con las variables del atleta y nos retorna una estructura JSON validada con la prescripción deportiva."
  </div>
</div>

<h3 class="slide-title">Lámina 17: DFD Nivel 1 (Subsistemas y Almacenes de Datos D1 - D5)</h3>
<div class="card">
  <div class="diagram-container">
    <img src="{img6}" class="diagram-img" alt="DFD Nivel 1">
    <div class="diagram-caption">Figura 2: DFD Nivel 1 - Descomposición en 5 Subsistemas Operativos y Almacenes Relacionales</div>
  </div>
  <div class="speech-box">
    <strong>Qué decir paso a paso:</strong><br>
    "Al descomponer el sistema en el <strong>DFD Nivel 1</strong>, abrimos la caja negra en 5 procesos modulares y 5 almacenes de datos normalizados:<br>
    &bull; <strong>Proceso 1.0 (Gestión de Usuarios y Perfil Biométrico):</strong> Recibe peso, estatura, porcentaje de grasa y patologías previas, almacenándolos en <em>D1: Usuarios</em>.<br>
    &bull; <strong>Proceso 2.0 (Catálogo Biomecánico):</strong> Gestiona más de 1.300 ejercicios clasificados por patrón de movimiento, equipo disponible y grupo muscular (<em>D2: Catálogo de Ejercicios</em>).<br>
    &bull; <strong>Proceso 3.0 (Motor de Planificación y Generación IA):</strong> Cruza el perfil de D1 con los ejercicios de D2 para orquestar la rutina y el plan calórico en <em>D3: Planes y Rutinas</em>.<br>
    &bull; <strong>Proceso 4.0 (Monitoreo de Ejecución y Fatiga):</strong> Registra las series, repeticiones efectivas y la percepción subjetiva de esfuerzo mediante la Escala de Borg RPE en <em>D4: Historial de Entrenamientos</em>.<br>
    &bull; <strong>Proceso 5.0 (Supervisión y Auditoría del Entrenador):</strong> Permite la trazabilidad y ajustes en <em>D5: Mensajes y Supervisión</em>."
  </div>
</div>

<div class="page-break"></div>
<h3 class="slide-title">Lámina 18: DFD Nivel 2 (Descomposición del Proceso 3.0 - Motor de Inferencia IA)</h3>
<div class="card">
  <div class="diagram-container">
    <img src="{img7}" class="diagram-img" alt="DFD Nivel 2">
    <div class="diagram-caption">Figura 3: DFD Nivel 2 - Subproceso 3.0: Pipeline de Inferencia, Filtrado Biomecánico y Validación JSON</div>
  </div>
  <div class="speech-box">
    <strong>Qué decir (Muy técnico):</strong><br>
    "En este DFD Nivel 2 mostramos la ingeniería interna del <strong>Proceso 3.0 (Motor de Inferencia del Coach IA)</strong>:<br>
    1. <strong>Subproceso 3.1 (Sanitización y Enriquecimiento de Contexto):</strong> Extrae los datos del atleta y aplica reglas de negocio previas (por ejemplo, si tiene dolor en hombro, filtra automáticamente ejercicios con abducción superior a 90 grados).<br>
    2. <strong>Subproceso 3.2 (Construcción del Meta-Prompt):</strong> Genera un prompt estructurado con directivas de rol de fisioterapeuta y metodólogo deportivo.<br>
    3. <strong>Subproceso 3.3 (Inferencia Multimodal):</strong> Conexión HTTPS segura vía API con Google Gemini 1.5 Flash.<br>
    4. <strong>Subproceso 3.4 (Validador de Esquema Pydantic):</strong> Comprueba que el JSON devuelto contenga exactamente los campos requeridos (series, repeticiones, RPE, descansos y URL del GIF técnico). Si el modelo alucina un campo inválido, el validador rechaza el payload y reintenta antes de llegar a la base de datos.<br>
    5. <strong>Subproceso 3.5 (Persistencia y Entrega):</strong> Guarda la rutina final en el almacén D3 y la despacha al teléfono del usuario."
  </div>
</div>

<h3 class="slide-title">Láminas 19, 20 y 21: Casos de Uso UML (Alumno, Coach IA y Entrenador)</h3>
<div class="card">
  <div class="diagram-container">
    <img src="{img8}" class="diagram-img" alt="Casos de Uso Alumno">
    <div class="diagram-caption">Figura 4: Diagrama de Casos de Uso UML - Rol Alumno / Atleta (CU-01 a CU-09)</div>
  </div>
  <div class="diagram-container">
    <img src="{img9}" class="diagram-img" alt="Casos de Uso Coach IA">
    <div class="diagram-caption">Figura 5: Diagrama de Casos de Uso UML - Subsistema Coach IA (CU-10 a CU-17)</div>
  </div>
  <div class="diagram-container">
    <img src="{img10}" class="diagram-img" alt="Casos de Uso Entrenador">
    <div class="diagram-caption">Figura 6: Diagrama de Casos de Uso UML - Consola del Entrenador Humano (CU-18 a CU-24)</div>
  </div>
  <div class="speech-box">
    <strong>Qué decir sintetizando los 3 diagramas UML:</strong><br>
    "Diseñamos el sistema bajo un modelo de <strong>tres actores principales</strong> claramente diferenciados en los diagramas de casos de uso:<br>
    &bull; <strong>El Alumno:</strong> Interactúa mediante CU-01 a CU-09: registrar anamnesis, visualizar rutina con soporte de GIF animado en bucle, reportar dolor articular en tiempo real y fotografiar su comida para desglose de macronutrientes.<br>
    &bull; <strong>El Coach IA:</strong> Ejecuta casos de uso de servicio autónomo (CU-10 a CU-17): calcular TMB (Tasa Metabólica Basal) mediante Harris-Benedict revisado, reordenar volumen muscular semanal y ajustar cargas dinámicas si el atleta reporta fatiga aguda.<br>
    &bull; <strong>El Entrenador Humano:</strong> Dispone de CU-18 a CU-24 en su panel administrativo para auditar el progreso, pausar rutinas ante incapacidad médica y emitir recomendaciones personalizadas en chat directo."
  </div>
</div>

<!-- LÁMINA POR LÁMINA: STACK, VALIDACIÓN Y DESPLIEGUE -->
<div class="page-break"></div>
<h2 class="section-header">5. STACK TECNOLÓGICO, VALIDACIÓN Y DESPLIEGUE (LÁMINAS 24 A 31)</h2>

<div class="card">
  <h3 style="margin-top:0; color:#1e3a8a;">Stack Tecnológico de Nivel Profesional</h3>
  <table>
    <thead>
      <tr>
        <th>Capa</th>
        <th>Tecnología Seleccionada</th>
        <th>Razón Técnica y Ventaja Competitiva</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Frontend</strong></td>
        <td><strong>Flutter 3 / Dart</strong></td>
        <td>Un solo código base para compilar en Android nativo, iOS y Web. Motor gráfico Skia/Impeller a 60 FPS estables.</td>
      </tr>
      <tr>
        <td><strong>Backend</strong></td>
        <td><strong>FastAPI (Python 3.11)</strong></td>
        <td>Asíncrono nativo, serialización ultrarrápida con Pydantic V2, documentación interactiva OpenAPI (Swagger) automática.</td>
      </tr>
      <tr>
        <td><strong>Inteligencia Artificial</strong></td>
        <td><strong>Google Gemini 1.5 Flash</strong></td>
        <td>Ventana de contexto de 1 millón de tokens, soporte multimodal nativo (texto, audio e imagen), latencia menor a 1 segundo y Structured Output estricto.</td>
      </tr>
      <tr>
        <td><strong>Base de Datos</strong></td>
        <td><strong>Supabase (PostgreSQL 15)</strong></td>
        <td>Seguridad granular Row Level Security (RLS), triggers PL/pgSQL y autenticación OAuth2 / JWT integrada.</td>
      </tr>
      <tr>
        <td><strong>Infraestructura Cloud</strong></td>
        <td><strong>Render Cloud Platform</strong></td>
        <td>Despliegue continuo (CI/CD) conectado al repositorio de GitHub, certificados SSL automáticos y alta disponibilidad 24/7.</td>
      </tr>
    </tbody>
  </table>
</div>

<h3 class="slide-title">Láminas 25 y 26: Demostración de Pantallas Operativas</h3>
<div class="card">
  <div class="diagram-container">
    <div style="display:flex; justify-content:center; gap:10px;">
      <img src="{img11}" style="max-height:240px; border-radius:4px;" alt="Coach IA">
      <img src="{img12}" style="max-height:240px; border-radius:4px;" alt="Guia Biomecanica">
      <img src="{img18}" style="max-height:240px; border-radius:4px;" alt="Nutricion Criolla">
    </div>
    <div class="diagram-caption">Figura 7: Interfaz Móvil - Asistente Conversacional, Animación Biomecánica y Nutrición Criolla</div>
  </div>
  <div class="speech-box">
    <strong>Qué decir:</strong><br>
    "Aquí podemos apreciar la interfaz de usuario en funcionamiento real. El atleta no solo lee texto: cuenta con <strong>guías biomecánicas en GIF animado de alta resolución</strong> que muestran la fase excéntrica y concéntrica exacta del ejercicio. Además, en el módulo de nutrición criolla, el motor reconoce ingredientes típicos de la dieta venezolana (arepas, plátano, pollo desmechado, caraotas) adaptando las calorías sin obligar al usuario a dietas importadas inaccesibles."
  </div>
</div>

<div class="page-break"></div>
<h3 class="slide-title">Lámina 27: Fase IV - Validación Experimental del Sistema</h3>
<div class="card">
  <div class="diagram-container">
    <img src="{img13}" class="diagram-img" alt="Validación Borg y Lesión">
    <div class="diagram-caption">Figura 8: Matriz de Validación de Casos de Borde - Escala de Esfuerzo RPE y Adaptación por Dolor</div>
  </div>
  <div class="speech-box">
    <strong>Qué decir (Punto clave de aprobación):</strong><br>
    "La Fase IV no fue una simple prueba superficial: sometimos el sistema a <strong>pruebas de estrés algorítmico y biomecánico con casos reales</strong>:<br>
    1. <strong>Prueba de No Redundancia:</strong> Logramos un <strong>100% de ejercicios sin duplicación injustificada</strong> dentro del microciclo semanal mediante algoritmos de ordenamiento por grupos antagonistas.<br>
    2. <strong>Adaptación Inmediata ante Dolor Articular:</strong> Al ingresar una alerta de 'molestia en hombro izquierdo', el sistema descartó de inmediato el press militar y la banca plana, reconfigurando la sesión a <em>poleas en plano escapular</em> sin detener el entrenamiento del atleta.<br>
    3. <strong>Monitoreo de Sobrecarga con Escala de Borg (RPE):</strong> Si el atleta marca una percepción de esfuerzo de 9 o 10 en dos sesiones continuas, la IA prescribe automáticamente una sesión de descarga activa (Deload Week) para prevenir el sobreentrenamiento del sistema nervioso central."
  </div>
</div>

<h3 class="slide-title">Lámina 28: Fase V - Despliegue en Producción (Render Cloud Platform)</h3>
<div class="card">
  <div class="diagram-container">
    <img src="{img14}" class="diagram-img" alt="Despliegue Render">
    <div class="diagram-caption">Figura 9: Panel de Despliegue en Render Cloud - API en Producción Live y Monitoreo de Logs</div>
  </div>
  <div class="speech-box">
    <strong>Qué decir:</strong><br>
    "Como se evidencia en la captura en vivo de nuestro panel de Render, la API está <strong>100% desplegada y operativa en producción</strong> con certificado SSL TLS 1.3. La canalización de CI/CD despliega automáticamente cada actualización confirmada en la rama principal de GitHub, asegurando una disponibilidad de servicio del 99.8%."
  </div>
</div>

<h3 class="slide-title">Láminas 32 a 34: Conclusiones, Recomendaciones y Cierre</h3>
<div class="card">
  <span class="badge badge-purple">Cierre de Oro</span>
  <div class="speech-box">
    <strong>Qué decir:</strong><br>
    "Señores miembros del jurado, en conclusión:<br>
    1. Demostramos que es viable técnica y financieramente democratizar la ciencia del ejercicio mediante arquitecturas modernas de inteligencia artificial.<br>
    2. La combinación de Flutter, FastAPI y modelos multimodales elimina la fricción entre la recolección de datos y la toma de decisiones clínicas y deportivas en tiempo real.<br>
    3. Esta plataforma no busca reemplazar al profesional de la salud física, sino potenciar su alcance y brindarle a la población una herramienta accesible, segura y científicamente fundamentada.<br><br>
    Con esto culmino mi intervención y quedo a la entera disposición de sus distinguidas preguntas y observaciones. Muchas gracias."
  </div>
</div>

<!-- CAPÍTULO ESPECIAL: PREGUNTAS TRAMPA DEL JURADO -->
<div class="page-break"></div>
<h2 class="section-header">6. BATERÍA DE 15 PREGUNTAS TRAMPA DEL JURADO Y RESPUESTAS MODELO</h2>
<p><em>Estas son las preguntas más probables que el jurado (ingenieros en sistemas, profesores de metodología o expertos en software) te harán. Si respondes con estos argumentos técnicos, tu calificación será sobresaliente.</em></p>

<div class="jury-box">
  <div class="q">1. "¿Por qué utilizó Google Gemini 1.5 Flash y no un modelo Open Source local como LLaMA 3 o DeepSeek corriendo en su propio servidor?"</div>
  <div class="a">
    <strong>Respuesta de Ingeniero:</strong> "Excelente pregunta, profesor. Se evaluó la opción de un modelo local como LLaMA 3 de 8 mil millones de parámetros. Sin embargo, para producción requeriría un servidor en la nube con GPU dedicada (mínimo NVIDIA A10G o T4), lo cual elevaría los costos de hosting a más de \$180-\$300 mensuales, destruyendo la factibilidad financiera del proyecto. Gemini 1.5 Flash nos ofrece una inferencia de sub-segundo, capacidad multimodal nativa para fotos de comida, y un costo por API de centavos de dólar bajo demanda, permitiendo que el sistema sea viable para miles de usuarios simultáneos sin gastos fijos de servidores GPU."
  </div>
</div>

<div class="jury-box">
  <div class="q">2. "¿Cómo evita que la Inteligencia Artificial alucine y le recete un ejercicio peligroso a un usuario que padece hipertensión o una hernia discal?"</div>
  <div class="a">
    <strong>Respuesta de Ingeniero:</strong> "Implementamos una arquitectura defensiva de tres capas: Primero, un <strong>sistema de filtrado determinista previo</strong> en Python que extrae las contraindicaciones del perfil y bloquea del catálogo cualquier ejercicio etiquetado como peligroso (por ejemplo, maniobra de Valsalva para hipertensos). Segundo, aplicamos <strong>Few-Shot Prompting y Structured Output</strong> forzando al LLM a devolver un esquema JSON estricto. Y tercero, un validador con <strong>Pydantic</strong> que audita los rangos de RPE y repeticiones antes de persistir en la base de datos. Si una salida no cumple las cotas biomédicas, se descarta automáticamente."
  </div>
</div>

<div class="jury-box">
  <div class="q">3. "¿Por qué eligió la metodología Kendall & Kendall y no Scrum o Agile pura?"</div>
  <div class="a">
    <strong>Respuesta de Ingeniero:</strong> "Kendall & Kendall es el estándar clásico y formal aceptado por la Facultad de Ingeniería de la UJGH para Trabajos Especiales de Grado porque garantiza un ciclo de vida ordenado por fases (Diagnóstico, Determinación de Requerimientos, Diseño, Construcción y Pruebas). No obstante, para el desarrollo de software adaptamos el ciclo en 5 fases continuas con iteraciones cortas, lo cual nos dio la rigurosidad documental que exige la academia y la flexibilidad que demandaba la integración de modelos de lenguaje."
  </div>
</div>

<div class="jury-box">
  <div class="q">4. "¿Qué seguridad tienen los datos médicos y biométricos de los usuarios en la base de datos?"</div>
  <div class="a">
    <strong>Respuesta de Ingeniero:</strong> "La base de datos PostgreSQL en Supabase implementa <strong>Row Level Security (RLS)</strong>. Esto significa que a nivel del motor de base de datos existe una política que valida el JSON Web Token (JWT) criptográfico de la sesión. Un usuario A es físicamente incapaz de leer o escribir en los registros de un usuario B, incluso si intentara manipular las peticiones HTTP del frontend. Además, todo el tráfico viaja cifrado bajo protocolo HTTPS / TLS 1.3."
  </div>
</div>

<div class="jury-box">
  <div class="q">5. "¿Por qué seleccionó Flutter en el frontend en lugar de React Native?"</div>
  <div class="a">
    <strong>Respuesta de Ingeniero:</strong> "React Native depende de un puente (bridge) JavaScript para comunicarse con los componentes nativos del sistema operativo, lo que puede causar micro-tirones al renderizar listas dinámicas complejas o animaciones GIF simultáneas. Flutter, al compilar directamente a código de máquina ARM mediante el lenguaje Dart y dibujar píxel por píxel con su motor Skia/Impeller, garantiza una tasa de refresco constante de 60 cuadros por segundo, ideal para animaciones de ejercicios biomecánicos."
  </div>
</div>

<div class="jury-box">
  <div class="q">6. "¿Por qué afirma que el VAN y la TIR son confiables si en Venezuela la inflación y el mercado son volátiles?"</div>
  <div class="a">
    <strong>Respuesta de Ingeniero:</strong> "Precisamente por esa realidad económica, toda la evaluación financiera del proyecto se estructuró y calculó en <strong>divisa dura (Dólares estadounidenses - USD)</strong> y se aplicó una Tasa Mínima Atractiva de Retorno (TMAR) exigente del 15% anual para cubrir el riesgo país. Aun bajo ese escenario conservador, la TIR alcanzó un 48.6%, demostrando que el modelo digital SaaS freemium tiene un margen de absorción holgado frente a imprevistos."
  </div>
</div>

<div class="jury-box">
  <div class="q">7. "¿Qué ocurre si el usuario se queda sin conexión a internet durante el gimnasio?"</div>
  <div class="a">
    <strong>Respuesta de Ingeniero:</strong> "La aplicación en Flutter implementa un patrón de caché local (offline-first para la rutina del día). Una vez que la rutina se sincroniza en la mañana o con Wi-Fi, los ejercicios, series y pesos quedan almacenados en la memoria local del dispositivo (SQLite / Hive). El usuario puede entrenar y marcar su progreso sin señal; en cuanto el dispositivo recupera conexión, un worker en segundo plano sincroniza las métricas con Supabase."
  </div>
</div>

<div class="jury-box">
  <div class="q">8. "¿Cómo calculan las necesidades nutricionales en el módulo de alimentación?"</div>
  <div class="a">
    <strong>Respuesta de Ingeniero:</strong> "Utilizamos la fórmula validada internacionalmente de <strong>Mifflin-St Jeor y Harris-Benedict</strong> para la Tasa Metabólica Basal (TMB), multiplicada por el Factor de Actividad Física (PAL). Sobre ese gasto energético total (TDEE), aplicamos un superávit o déficit calórico moderado de entre 300 y 500 kcal según el objetivo del atleta, distribuyendo macronutrientes: 1.8 a 2.2 g de proteína por kg, 0.8 a 1 g de grasas saludables y el remanente en carbohidratos complejos."
  </div>
</div>

<div class="jury-box">
  <div class="q">9. "¿Qué es la Escala de Borg RPE y cómo la interpreta el sistema?"</div>
  <div class="a">
    <strong>Respuesta de Ingeniero:</strong> "El RPE (Rating of Perceived Exertion) o Escala de Borg modificada mide el esfuerzo del 1 al 10, donde 10 es el fallo muscular absoluto. En nuestro backend, el algoritmo monitorea la media móvil del RPE. Si una serie fue prescrita para RPE 7 pero el usuario registra 9.5 en tres ejercicios consecutivos, el sistema interpreta fatiga neuromuscular acumulada y reduce automáticamente el volumen de la siguiente sesión."
  </div>
</div>

<div class="jury-box">
  <div class="q">10. "¿Cuál fue la mayor dificultad técnica encontrada durante la programación y cómo la resolvió?"</div>
  <div class="a">
    <strong>Respuesta de Ingeniero:</strong> "El mayor reto fue garantizar la consistencia en las respuestas del LLM. Los modelos de lenguaje tienden a variar su formato de texto libre. Lo solucionamos implementando <strong>Structured Outputs con Pydantic</strong> en FastAPI, forzando a Gemini a emitir únicamente JSON bajo un esquema JSON-Schema inmutable. Si algún parámetro venía fuera de rango, programamos un middleware de reintento automático que corrige la estructura en milisegundos."
  </div>
</div>

<div class="jury-box">
  <div class="q">11. "¿Qué aporta este software a la Escuela de Computación de la UJGH?"</div>
  <div class="a">
    <strong>Respuesta de Ingeniero:</strong> "Aporta un precedente de investigación aplicada donde se demuestra cómo integrar la inteligencia artificial generativa moderna con la ingeniería de software formal, sin limitarse a un simple chatbot comercial, sino creando una plataforma transaccional completa con impacto directo en la salud preventiva de nuestra comunidad."
  </div>
</div>

</body>
</html>
"""

# Guardar HTML
with open(output_html, "w", encoding="utf-8") as f:
    f.write(html_content)
print(f"HTML guardado con exito en: {output_html}")

# Generar PDF con Brave en ambos destinos
print("Generando PDF con Brave headless...")
cmd_artifacts = [
    brave_path,
    "--headless",
    "--disable-gpu",
    f"--print-to-pdf={output_pdf_artifacts}",
    f"file:///{output_html.replace(os.sep, '/')}"
]
subprocess.run(cmd_artifacts, check=True)
print(f"PDF generado en artefactos: {output_pdf_artifacts}")

cmd_workspace = [
    brave_path,
    "--headless",
    "--disable-gpu",
    f"--print-to-pdf={output_pdf_workspace}",
    f"file:///{output_html.replace(os.sep, '/')}"
]
subprocess.run(cmd_workspace, check=True)
print(f"PDF generado en workspace: {output_pdf_workspace}")
