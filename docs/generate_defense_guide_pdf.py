# -*- coding: utf-8 -*-
"""
Generador del Manual y Guia de Estudio PDF para la Defensa de los DFD
Autor: Emmanuel Jose Guerra Soto
Tutor: Jenny Quinonez
Institucion: Universidad Dr. Jose Gregorio Hernandez (UJGH, 2026)
"""

import os, subprocess, base64

docs_dir = r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\docs"
desktop_dir = r"C:\Users\fredd\Desktop"
downloads_dir = r"C:\Users\fredd\Downloads"
brave_path = r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"

# Cargar imagenes en base64 para que el HTML sea 100% autocontenido y no dependa de rutas
def get_b64(fname):
    p = os.path.join(docs_dir, fname)
    if os.path.exists(p):
        with open(p, "rb") as f:
            return "data:image/png;base64," + base64.b64encode(f.read()).decode("utf-8")
    return ""

img_fig1 = get_b64("figura1_dfd_nivel_0.png")
img_fig2 = get_b64("figura2_dfd_nivel_1.png")
img_fig3 = get_b64("figura3_dfd_nivel_2.png")

html_content = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <title>Guía Maestra de Estudio y Defensa de DFD - Emmanuel Guerra (UJGH)</title>
  <style>
    @page {{
      size: letter;
      margin: 1.8cm 1.5cm 1.8cm 1.5cm;
      @bottom-right {{
        content: counter(page);
      }}
    }}
    body {{
      font-family: 'Segoe UI', Arial, Helvetica, sans-serif;
      color: #1e293b;
      line-height: 1.5;
      font-size: 11pt;
      margin: 0;
      padding: 0;
    }}
    .page-break {{
      page-break-before: always;
    }}
    .no-break {{
      page-break-inside: avoid;
    }}
    /* Encabezados */
    h1.doc-title {{
      font-size: 20pt;
      color: #0f172a;
      text-align: center;
      margin-bottom: 4px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: -0.5px;
    }}
    h2.doc-sub {{
      font-size: 13pt;
      color: #0d9488;
      text-align: center;
      margin-top: 0;
      margin-bottom: 25px;
      font-weight: 600;
    }}
    h2.section-title {{
      font-size: 14pt;
      color: #0f766e;
      border-bottom: 2px solid #0f766e;
      padding-bottom: 5px;
      margin-top: 25px;
      margin-bottom: 12px;
      font-weight: 700;
      text-transform: uppercase;
    }}
    h3.sub-title {{
      font-size: 12pt;
      color: #0369a1;
      margin-top: 16px;
      margin-bottom: 8px;
      font-weight: 700;
    }}
    p {{
      margin-top: 0;
      margin-bottom: 10px;
      text-align: justify;
    }}
    /* Cajas destacadas */
    .banner-box {{
      background: #f8fafc;
      border: 1.5px solid #cbd5e1;
      border-radius: 8px;
      padding: 15px;
      margin-bottom: 20px;
    }}
    .script-box {{
      background-color: #f0fdf4;
      border-left: 4.5px solid #10b981;
      padding: 12px 16px;
      margin: 15px 0;
      border-radius: 0 6px 6px 0;
    }}
    .script-box strong {{
      color: #065f46;
      display: block;
      margin-bottom: 6px;
      font-size: 11.5pt;
    }}
    .script-text {{
      font-style: italic;
      color: #1f2937;
      font-size: 10.5pt;
      line-height: 1.55;
    }}
    .alert-box {{
      background-color: #eff6ff;
      border-left: 4.5px solid #0284c7;
      padding: 12px 16px;
      margin: 15px 0;
      border-radius: 0 6px 6px 0;
    }}
    .qa-box {{
      background-color: #fffbeb;
      border: 1px solid #fef3c7;
      border-left: 4.5px solid #f59e0b;
      padding: 12px 16px;
      margin: 15px 0;
      border-radius: 0 6px 6px 0;
    }}
    .qa-box h4 {{
      margin: 0 0 6px 0;
      color: #92400e;
      font-size: 11pt;
    }}
    /* Tablas */
    table.data-table {{
      width: 100%;
      border-collapse: collapse;
      margin: 14px 0;
      font-size: 9.5pt;
    }}
    table.data-table th {{
      background-color: #0f766e;
      color: #ffffff;
      padding: 8px 10px;
      border: 1px solid #0d9488;
      text-align: left;
    }}
    table.data-table td {{
      padding: 7px 10px;
      border: 1px solid #cbd5e1;
      vertical-align: top;
    }}
    table.data-table tr:nth-child(even) {{
      background-color: #f8fafc;
    }}
    /* Imagenes */
    .fig-container {{
      text-align: center;
      margin: 15px 0;
      border: 1px solid #e2e8f0;
      border-radius: 6px;
      padding: 8px;
      background: #ffffff;
    }}
    .fig-container img {{
      max-width: 100%;
      height: auto;
      border-radius: 4px;
    }}
    .fig-caption {{
      font-size: 9pt;
      color: #64748b;
      font-weight: 600;
      margin-top: 6px;
    }}
    .badge {{
      display: inline-block;
      padding: 2px 7px;
      font-size: 8.5pt;
      font-weight: 700;
      border-radius: 4px;
      color: #fff;
    }}
    .b-blue {{ background: #0284c7; }}
    .b-green {{ background: #059669; }}
    .b-amber {{ background: #d97706; }}
  </style>
</head>
<body>

  <!-- PORTADA / ENCABEZADO -->
  <div class="banner-box" style="text-align: center; border-top: 4px solid #0f766e;">
    <div style="font-size: 10pt; font-weight: 700; color: #475569; letter-spacing: 0.5px; text-transform: uppercase;">
      República Bolivariana de Venezuela • Universidad Dr. José Gregorio Hernández<br>
      Facultad de Ingeniería • Escuela de Computación / Sistemas • Maracaibo, 2026
    </div>
    <div style="height: 12px;"></div>
    <h1 class="doc-title">GUÍA MAESTRA DE ESTUDIO Y DEFENSA DE LOS DFD</h1>
    <h2 class="doc-sub">Estructura, Análisis Biomecánico, Pipeline de Software y Guión para la Defensa Oral</h2>
    
    <table style="width: 100%; margin-top: 15px; font-size: 10pt; text-align: left; border-top: 1px solid #e2e8f0; padding-top: 10px;">
      <tr>
        <td style="width: 50%;"><strong>Tesista / Proyectista:</strong> Emmanuel José Guerra Soto (C.I. 30.557.639)</td>
        <td style="width: 50%;"><strong>Tutor Académico:</strong> Ing. Jenny Quiñonez</td>
      </tr>
      <tr>
        <td><strong>Proyecto:</strong> Sistema Experto Móvil AI Fitness Coach</td>
        <td><strong>Metodología:</strong> Gane &amp; Sarson / Kendall &amp; Kendall</td>
      </tr>
    </table>
  </div>

  <!-- SECCIÓN 1: FUNDAMENTACIÓN -->
  <h2 class="section-title">1. Fundamento Metodológico y Notación de los DFD</h2>
  <p>
    Un <strong>Diagrama de Flujo de Datos (DFD)</strong> es un artefacto formal de la ingeniería de requerimientos que modela cómo los datos transitan a través de un sistema de información, qué transformaciones experimentan y en qué repositorios se almacenan de manera persistente.
  </p>
  <p>
    Para esta investigación se adoptó la <strong>Notación de Gane &amp; Sarson</strong>, la cual se compone de cuatro elementos gráficos rigurosos:
  </p>

  <table class="data-table">
    <thead>
      <tr>
        <th style="width: 22%;">Elemento</th>
        <th style="width: 25%;">Representación Gráfica</th>
        <th>Significado y Función en el Sistema</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Entidad Externa</strong></td>
        <td>Rectángulo de doble línea o borde sólido sombreado.</td>
        <td>Representa actores o sistemas externos fuera de la frontera del software que actúan como emisores de entrada (fuentes) o receptores de salida (sumideros): <em>Usuario Alumno, Entrenador Personal y Agente IA Gemini</em>.</td>
      </tr>
      <tr>
        <td><strong>Proceso</strong></td>
        <td>Rectángulo con bordes redondeados y barra superior.</td>
        <td>Unidad algorítmica de transformación. En la cabecera lleva el código numérico (ej. <em>0.0, 1.0, 3.2</em>) y en el cuerpo la acción activa en infinitivo o sustantivo funcional.</td>
      </tr>
      <tr>
        <td><strong>Almacén de Datos</strong></td>
        <td>Rectángulo abierto por la derecha con barra de ID.</td>
        <td>Estructura de persistencia que retiene información de forma duradera (ej. tablas en PostgreSQL). En nuestro sistema van codificados de <strong>D1 a D5</strong>.</td>
      </tr>
      <tr>
        <td><strong>Flujo de Datos</strong></td>
        <td>Flecha rotulada con paquete de datos sobre placa limpia.</td>
        <td>Indica el movimiento de estructuras o paquetes de datos específicos entre procesos, almacenes y entidades. <em>Nunca se cruzan caóticamente</em>.</td>
      </tr>
    </tbody>
  </table>

  <div class="alert-box">
    <strong>Regla de Oro Metodológica que evaluará el Jurado:</strong>
    Todo flujo de datos debe estar nombrado con un <em>sustantivo</em> (ej. <em>"Rutina JSON"</em>, no <em>"Enviar rutina"</em>). Además, no pueden existir procesos que reciban datos sin producir nada (agujeros negros) ni procesos que generen información mágica de la nada (generación espontánea).
  </div>

  <!-- SECCIÓN 2: FIGURA 1 (NIVEL 0) -->
  <div class="page-break"></div>
  <h2 class="section-title">2. Figura 1: DFD Nivel 0 – Diagrama de Contexto General</h2>
  <p>
    <strong>Propósito:</strong> Delimitar la "frontera del sistema" sin entrar en detalles de programación interna. Muestra qué entra, qué sale y quiénes son los únicos 3 actores que interactúan con la plataforma completa.
  </p>

  <div class="fig-container">
    <img src="{img_fig1}" alt="DFD Nivel 0">
    <div class="fig-caption">Figura 1. Diagrama de Flujo de Datos (DFD) Nivel 0 - Contexto General del Sistema. Fuente: Guerra (2026).</div>
  </div>

  <h3 class="sub-title">Desglose Técnico de Actores y Flujos (Figura 1)</h3>
  <table class="data-table">
    <thead>
      <tr>
        <th style="width: 25%;">Actor / Entidad</th>
        <th style="width: 35%;">Flujo de ENTRADA hacia el Sistema</th>
        <th style="width: 40%;">Flujo de SALIDA desde el Sistema</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Usuario Alumno</strong></td>
        <td><strong>1. Registro, Tests &amp; Fotos:</strong> Cédula, datos antropométricos, respuestas del test FitCraft, fotos de progreso y consultas de texto/voz.</td>
        <td><strong>2. Rutinas, Dietas &amp; Progreso:</strong> Sesiones diarias de entrenamiento con foco muscular, menú nutricional y gráficas de recomposición.</td>
      </tr>
      <tr>
        <td><strong>Entrenador Personal</strong></td>
        <td><strong>3. Pautas &amp; Correcciones:</strong> Modulación de intensidades, recomendaciones presenciales y configuración de agenda deportiva.</td>
        <td><strong>4. Bitácoras &amp; Alertas:</strong> Ficha técnica del alumno, historial de asistencia y alertas rojas inmediatas ante fatiga excesiva.</td>
      </tr>
      <tr>
        <td><strong>Agente IA (Gemini API)</strong></td>
        <td><strong>6. Inferencia JSON &amp; Diagnóstico:</strong> Estructura cruda de series, repeticiones, descansos y evaluación biomecánica.</td>
        <td><strong>5. Prompt Clínico + Perfil:</strong> Parámetros médicos, restricciones articulares, equipamiento de casa/gym y nivel declarado.</td>
      </tr>
    </tbody>
  </table>

  <!-- GUIÓN DE DEFENSA NIVEL 0 -->
  <div class="script-box">
    <strong>Guión de Exposición Oral frente al Jurado (Nivel 0):</strong>
    <div class="script-text">
      "Profesores del jurado, en la Figura 1 observamos el DFD Nivel 0 o Diagrama de Contexto. Siguiendo a Kendall &amp; Kendall, el sistema se conceptualiza como un núcleo integral (Proceso 0.0) que interactúa con tres entidades externas independientes: el Usuario Alumno a la izquierda, y en la derecha el Entrenador Personal junto con el Agente Inteligente Google Gemini.
      <br><br>
      El Alumno alimenta al sistema con sus variables antropométricas y diagnósticos matutinos, recibiendo rutinas personalizadas y guías nutricionales sincronizadas. Paralelamente, el sistema faculta al Entrenador con una consola de supervisión donde se disparan alertas rojas si el alumno reporta sobrecarga física. Por último, la IA se modela como un servicio externo consumido vía API REST, al cual se le remite un prompt clínico desinfectado para recibir prescripciones en formato JSON estructurado."
    </div>
  </div>

  <!-- SECCIÓN 3: FIGURA 2 (NIVEL 1) -->
  <div class="page-break"></div>
  <h2 class="section-title">3. Figura 2: DFD Nivel 1 – Desglose de Subsistemas Principales</h2>
  <p>
    <strong>Propósito:</strong> Descomponer el Proceso 0.0 en los 5 subsistemas troncales que gobiernan la aplicación, demostrando el ciclo de vida de los datos y cómo interactúan con las tablas relacionales de PostgreSQL (Almacenes D1 a D5).
  </p>

  <div class="fig-container">
    <img src="{img_fig2}" alt="DFD Nivel 1">
    <div class="fig-caption">Figura 2. Diagrama de Flujo de Datos (DFD) Nivel 1 - Desglose de Subsistemas Principales. Fuente: Guerra (2026).</div>
  </div>

  <h3 class="sub-title">Pipeline de Procesos y Almacenes de Datos (D1 a D5)</h3>
  <table class="data-table">
    <thead>
      <tr>
        <th style="width: 28%;">Proceso Troncal</th>
        <th style="width: 32%;">Almacén Relacional Asociado</th>
        <th>Lógica de Programación y Transformación</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>1.0 Autenticación</strong></td>
        <td><span class="badge b-amber">D1</span> <strong>Usuarios &amp; Perfiles</strong></td>
        <td>Valida cédula y clave bajo hash Bcrypt. Genera token criptográfico JWT discriminando roles (Alumno vs. Entrenador).</td>
      </tr>
      <tr>
        <td><strong>2.0 Diagnóstico</strong></td>
        <td><span class="badge b-amber">D2</span> <strong>Evaluaciones Físicas</strong></td>
        <td>Procesa el Test FitCraft, calcula IMC y porcentaje de grasa mediante la fórmula oficial U.S. Navy. Registra lesiones articulares previas.</td>
      </tr>
      <tr>
        <td><strong>3.0 Coach IA (Motor)</strong></td>
        <td><span class="badge b-amber">D3</span> <strong>Catálogo de Ejercicios</strong></td>
        <td>Núcleo de razonamiento. Cruza el diagnóstico del usuario con el catálogo biomecánico para generar la rutina segura.</td>
      </tr>
      <tr>
        <td><strong>4.0 Cronograma &amp; Dieta</strong></td>
        <td><span class="badge b-amber">D4</span> <strong>Planes Semanales</strong></td>
        <td>Inyecta los días de entrenamiento garantizando descansos mínimos neuromusculares de 48 a 72 horas y estructura el menú de comidas.</td>
      </tr>
      <tr>
        <td><strong>5.0 Supervisión &amp; Bitácora</strong></td>
        <td><span class="badge b-amber">D5</span> <strong>Bitácora &amp; Progreso</strong></td>
        <td>Auditoría y control de fatiga. Almacena las fotos de recomposición a 30 días, emite la bitácora PDF y genera la retroalimentación hacia 3.0.</td>
      </tr>
    </tbody>
  </table>

  <!-- GUIÓN DE DEFENSA NIVEL 1 -->
  <div class="script-box">
    <strong>Guión de Exposición Oral frente al Jurado (Nivel 1):</strong>
    <div class="script-text">
      "En el Nivel 1 (Figura 2) abrimos la arquitectura interna de la solución. En lugar de un diseño desordenado de flechas cruzadas, implementamos un flujo en tubería (pipeline) que obedece al ciclo de vida del software:
      <br><br>
      El Proceso 1.0 autentica al usuario y persiste su sesión en el almacén D1. Posteriormente, el Proceso 2.0 captura su composición antropométrica en D2. Toda esta data converge en el Proceso 3.0, el cual consulta el catálogo biomecánico D3 para filtrar ejercicios lesivos. Una vez calculada la rutina, el Proceso 4.0 periodiza el cronograma semanal en D4 para evitar el sobreentrenamiento. Finalmente, el Proceso 5.0 recopila las fotos de progreso y feedback de fatiga en D5, retroalimentando en línea punteada al Coach IA para recalibrar las cargas de la semana siguiente."
    </div>
  </div>

  <!-- SECCIÓN 4: FIGURA 3 (NIVEL 2) -->
  <div class="page-break"></div>
  <h2 class="section-title">4. Figura 3: DFD Nivel 2 – Motor de Inferencia del Coach IA</h2>
  <p>
    <strong>Propósito:</strong> Descomponer el <strong>Proceso 3.0</strong> en sus 4 subprocesos internos, demostrando cómo opera el algoritmo de Inteligencia Artificial para evitar que el usuario se lesione.
  </p>

  <div class="fig-container">
    <img src="{img_fig3}" alt="DFD Nivel 2">
    <div class="fig-caption">Figura 3. Diagrama de Flujo de Datos (DFD) Nivel 2 - Proceso de Inferencia y Adaptación del Coach IA. Fuente: Guerra (2026).</div>
  </div>

  <h3 class="sub-title">Las 4 Fases de la Inferencia Algorítmica (3.1 al 3.4)</h3>
  <table class="data-table">
    <thead>
      <tr>
        <th style="width: 25%;">Subproceso</th>
        <th style="width: 35%;">Entradas y Filtros</th>
        <th>Resultado y Salida de Ingeniería</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>3.1 Captura &amp; Normalización</strong></td>
        <td>Audio Whisper / Micrófono STT o texto libre del usuario en el chat.</td>
        <td>Detecta la intención, objetivo del día y extrae el nivel de energía percibido (RPE de entrada).</td>
      </tr>
      <tr>
        <td><strong>3.2 Filtrado Clínico</strong> <em>(Escudo Biomecánico)</em></td>
        <td>Consulta <strong>D2</strong> (Historial de patologías/lesiones) y <strong>D3</strong> (Catálogo de ejercicios con contraindicaciones).</td>
        <td><strong>Genera un "Pool Seguro":</strong> Si el usuario tiene hernia discal o dolor lumbar, descarta sentadillas y peso muerto axial de forma determinista.</td>
      </tr>
      <tr>
        <td><strong>3.3 Motor Gemini &amp; RPE</strong></td>
        <td>Recibe el Pool Seguro + Consulta <strong>D5</strong> (Récords de cargas previas y descansos).</td>
        <td>Invoca a Google Gemini API para calcular volumen de series, repeticiones efectivas y sobrecarga progresiva adaptada.</td>
      </tr>
      <tr>
        <td><strong>3.4 Estructuración &amp; UI</strong></td>
        <td>Recibe la respuesta cruda de Gemini.</td>
        <td>Valida esquema JSON estricto mediante Pydantic, vincula IDs de los modelos anatómicos 3D, almacena en <strong>D4</strong> y renderiza tarjetas en Flutter.</td>
      </tr>
    </tbody>
  </table>

  <!-- GUIÓN DE DEFENSA NIVEL 2 -->
  <div class="script-box">
    <strong>Guión de Exposición Oral frente al Jurado (Nivel 2):</strong>
    <div class="script-text">
      "La Figura 3 representa la mayor innovación técnica de este trabajo especial de titulación: el desglose del Proceso 3.0. Aquí demostramos que nuestro sistema no comete el error de enviar un prompt ciego a la Inteligencia Artificial.
      <br><br>
      El subproceso 3.1 captura la voz o texto del usuario. Inmediatamente, el subproceso 3.2 actúa como un escudo de seguridad clínica: consulta el historial de lesiones en D2 y el catálogo biomecánico en D3, eliminando cualquier movimiento contraindicado antes de llamar a la IA. Solo cuando el 'Pool de Ejercicios' está 100% verificado, el subproceso 3.3 consulta el historial de cargas en D5 e invoca a Gemini para calcular repeticiones y tiempos de descanso. Por último, el subproceso 3.4 valida la integridad del JSON y lo enlaza al visor biomecánico 3D en la pantalla del teléfono."
    </div>
  </div>

  <!-- SECCIÓN 5: PREGUNTAS DEL JURADO -->
  <div class="page-break"></div>
  <h2 class="section-title">5. Banco de Preguntas Críticas del Jurado y Respuestas Maestras</h2>

  <div class="qa-box">
    <h4>Pregunta 1: ¿Por qué en la Figura 1 (Nivel 0) la Inteligencia Artificial aparece como una Entidad Externa y no adentro del proceso central?</h4>
    <p>
      <strong>Respuesta Maestra:</strong> "Excelente observación, profesor. En la metodología de análisis estructurado de sistemas (Kendall &amp; Kendall), una entidad externa se define como cualquier componente o actor que opera fuera de las fronteras físicas del software desarrollado. Debido a que el motor de inferencia principal utiliza los modelos fundacionales de Google Gemini en la nube mediante API REST (FastAPI / HTTPS), el modelo LLM no reside en nuestro servidor local, sino que actúa como un servicio inteligente externo que provee inferencias ante requerimientos estructurados."
    </p>
  </div>

  <div class="qa-box">
    <h4>Pregunta 2: ¿Cómo evitan que la IA tenga 'alucinaciones' y recomiende ejercicios peligrosos a personas lesionadas?</h4>
    <p>
      <strong>Respuesta Maestra:</strong> "Eso se resolvió en la arquitectura del Nivel 2 mediante el Subproceso 3.2 (Filtrado Clínico). El sistema utiliza una arquitectura híbrida: antes de que el prompt llegue a Gemini, un algoritmo determinista en Python cruza el almacén D2 (donde constan las lesiones declaradas por el alumno) con el almacén D3 (catálogo con contraindicaciones articulares). Si el usuario reporta lumbalgia o dolor de rodilla, el algoritmo purga los ejercicios de carga axial y solo le entrega a la IA un conjunto o 'pool' de ejercicios pre-aprobados. Por tanto, la IA nunca puede inventar un ejercicio que no esté en nuestro catálogo validado por especialistas deportivos."
    </p>
  </div>

  <div class="qa-box">
    <h4>Pregunta 3: ¿Qué diferencia técnica existe entre el Almacén D2 y el Almacén D5 en el Nivel 1?</h4>
    <p>
      <strong>Respuesta Maestra:</strong> "El Almacén D2 (Evaluaciones Físicas) contiene la línea base o perfil antropométrico estático del usuario: su estatura, biotipo, test biopsicosocial FitCraft y patologías médicas de partida. En contraste, el Almacén D5 (Bitácora &amp; Progreso) es un almacén dinámico y transaccional que acumula el registro cronológico sesión tras sesión: cargas efectivas levantadas, nivel de fatiga RPE percibido y fotografías de recomposición a los 30 días, permitiendo generar las gráficas evolutivas y la bitácora oficial en PDF."
    </p>
  </div>

  <div class="qa-box">
    <h4>Pregunta 4: ¿Por qué seleccionó la notación Gane &amp; Sarson en lugar de Yourdon &amp; DeMarco?</h4>
    <p>
      <strong>Respuesta Maestra:</strong> "Se seleccionó Gane &amp; Sarson porque es el estándar por excelencia en la ingeniería de software aplicada a sistemas de información empresariales y móviles. A diferencia de Yourdon (que utiliza círculos simples), Gane &amp; Sarson emplea procesos rectangulares redondeados con encabezado formal para la numeración de los paquetes de software, y almacenes de datos abiertos con identificador claro (D1 a D5), lo que facilita enormemente la trazabilidad hacia las tablas relacionales de la base de datos PostgreSQL."
    </p>
  </div>

  <div class="qa-box">
    <h4>Pregunta 5: ¿Por qué en sus DFD no hay líneas cruzadas en diagonal como en otros proyectos?</h4>
    <p>
      <strong>Respuesta Maestra:</strong> "Porque aplicamos el principio de arquitectura limpia y estructuración en pipeline. En ingeniería de software, un DFD con flechas que se cruzan indica acoplamiento indebido y mala distribución de responsabilidades. Al ordenar los procesos en secuencia lógica de vida (Autenticación &rarr; Diagnóstico &rarr; Inferencia &rarr; Cronograma &rarr; Supervisión), los flujos se desplazan de manera ortogonal y predecible, facilitando la auditoría y mantenimiento del código."
    </p>
  </div>

  <!-- SECCIÓN 6: RESUMEN DE BOLSILLO -->
  <div class="banner-box" style="margin-top: 20px; border-left: 4px solid #0f766e;">
    <h3 style="margin-top: 0; color: #0f766e;">Checklist de 30 Segundos para antes de Entrar a la Defensa:</h3>
    <ul style="margin: 0; padding-left: 20px; font-size: 10pt;">
      <li><strong>Nivel 0:</strong> 3 Entidades (Alumno, Entrenador, Gemini) + Proceso 0.0 + 6 flujos de datos balanceados.</li>
      <li><strong>Nivel 1:</strong> 5 Procesos (1.0 a 5.0) + 5 Almacenes (D1 Usuarios, D2 Diagnóstico, D3 Catálogo, D4 Planes, D5 Bitácora).</li>
      <li><strong>Nivel 2:</strong> 4 Fases (3.1 Entrada &rarr; 3.2 Filtro Clínico &rarr; 3.3 Motor Gemini &rarr; 3.4 Renderizado UI).</li>
      <li><strong>Palabra Clave para el Jurado:</strong> "Arquitectura desacoplada, seguridad biomecánica determinista y sobrecarga progresiva adaptativa".</li>
    </ul>
  </div>

</body>
</html>
"""

# 1. Guardar archivo HTML intermedio
html_file = os.path.join(docs_dir, "GUIA_ESTUDIO_DEFENSA_DFD.html")
with open(html_file, "w", encoding="utf-8") as f:
    f.write(html_content)
print(f"HTML generado: {html_file}")

# 2. Compilar a PDF con Brave Headless
pdf_desktop = os.path.join(desktop_dir, "GUIA_ESTUDIO_Y_DEFENSA_DFD_EMMANUEL_GUERRA_UJGH.pdf")
pdf_downloads = os.path.join(downloads_dir, "GUIA_ESTUDIO_Y_DEFENSA_DFD_EMMANUEL_GUERRA_UJGH.pdf")
pdf_docs = os.path.join(docs_dir, "GUIA_ESTUDIO_Y_DEFENSA_DFD_EMMANUEL_GUERRA_UJGH.pdf")

url_file = "file:///" + html_file.replace("\\", "/")

cmd = [
    brave_path,
    "--headless=new",
    "--disable-gpu",
    "--print-to-pdf=" + pdf_desktop,
    "--no-pdf-header-footer",
    url_file
]
subprocess.run(cmd, check=True)

import shutil
shutil.copy2(pdf_desktop, pdf_downloads)
shutil.copy2(pdf_desktop, pdf_docs)

print(f"PDF generado con exito en Desktop: {pdf_desktop} ({os.path.getsize(pdf_desktop)} bytes)")
print(f"PDF generado con exito en Downloads: {pdf_downloads} ({os.path.getsize(pdf_downloads)} bytes)")
