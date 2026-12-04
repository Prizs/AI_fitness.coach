# -*- coding: utf-8 -*-
"""
Script generador del HTML y PDF de la Guía Maestra de Estudio y Defensa de Tesis y DFD
Autor: Emmanuel José Guerra Soto (C.I. 30.557.639)
Tutora: Ing. Jenny Quiñonez
Institución: Universidad Dr. José Gregorio Hernández (UJGH, 2026)
"""

import os, subprocess, base64, shutil

docs_dir = r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\docs"
desktop_dir = r"C:\Users\fredd\Desktop"
downloads_dir = r"C:\Users\fredd\Downloads"
brain_dir = r"C:\Users\fredd\.gemini\antigravity\brain\bdbbc4c7-22c4-437f-9f41-910bf2625d94"
brave_path = r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"

def get_b64(path):
    if os.path.exists(path):
        with open(path, "rb") as f:
            ext = os.path.splitext(path)[1].lower().replace(".", "")
            mime = "image/png" if ext == "png" else "image/jpeg"
            return f"data:{mime};base64," + base64.b64encode(f.read()).decode("utf-8")
    return ""

ext_media = os.path.join(brain_dir, r"scratch\extracted_media")
img_logo_ujgh = get_b64(os.path.join(ext_media, "image1.png"))
img_fig1 = get_b64(os.path.join(docs_dir, "figura1_dfd_nivel_0.png"))
img_fig2 = get_b64(os.path.join(docs_dir, "figura2_dfd_nivel_1.png"))
img_fig3 = get_b64(os.path.join(docs_dir, "figura3_dfd_nivel_2.png"))

img_pie1 = get_b64(os.path.join(docs_dir, "grafico_1_torta.png"))
img_pie2 = get_b64(os.path.join(docs_dir, "grafico_2_torta.png"))
img_pie3 = get_b64(os.path.join(docs_dir, "grafico_3_torta.png"))
img_pie4 = get_b64(os.path.join(docs_dir, "grafico_4_torta.png"))
img_pie5 = get_b64(os.path.join(docs_dir, "grafico_5_torta.png"))

img_screen_visor3d = get_b64(os.path.join(ext_media, "image14.png"))
img_screen_coachia = get_b64(os.path.join(ext_media, "image10.png"))
img_screen_consola = get_b64(os.path.join(ext_media, "image19.png"))

print("Todas las imagenes base64 preparadas.")

html_head = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <title>Guía Maestra de Estudio y Defensa de Tesis y DFD - Emmanuel Guerra (UJGH)</title>
  <style>
    @page {{
      size: letter;
      margin: 1.6cm 1.4cm 1.6cm 1.4cm;
      @bottom-right {{
        content: counter(page);
      }}
    }}
    body {{
      font-family: 'Segoe UI', Arial, Helvetica, sans-serif;
      color: #1e293b;
      line-height: 1.45;
      font-size: 10pt;
      margin: 0;
      padding: 0;
    }}
    .page-break {{
      page-break-before: always;
    }}
    .no-break {{
      page-break-inside: avoid;
    }}
    h1.doc-title {{
      font-size: 18pt;
      color: #0f172a;
      text-align: center;
      margin-bottom: 4px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: -0.5px;
    }}
    h2.doc-sub {{
      font-size: 11.5pt;
      color: #0d9488;
      text-align: center;
      margin-top: 0;
      margin-bottom: 16px;
      font-weight: 600;
    }}
    h2.section-title {{
      font-size: 13pt;
      color: #0f4c81;
      border-bottom: 2.5px solid #0f4c81;
      padding-bottom: 4px;
      margin-top: 22px;
      margin-bottom: 10px;
      font-weight: 700;
      text-transform: uppercase;
    }}
    h3.sub-title {{
      font-size: 11pt;
      color: #0369a1;
      margin-top: 14px;
      margin-bottom: 6px;
      font-weight: 700;
    }}
    h4.lamina-header {{
      background: #0f4c81;
      color: #ffffff;
      padding: 6px 12px;
      border-radius: 4px;
      font-size: 10pt;
      font-weight: 700;
      margin-top: 14px;
      margin-bottom: 8px;
      text-transform: uppercase;
    }}
    p {{
      margin-top: 0;
      margin-bottom: 8px;
      text-align: justify;
    }}
    .banner-box {{
      background: #f8fafc;
      border: 1.5px solid #cbd5e1;
      border-radius: 6px;
      padding: 12px 14px;
      margin-bottom: 14px;
    }}
    .script-box {{
      background-color: #f0fdf4;
      border-left: 4.5px solid #10b981;
      padding: 10px 14px;
      margin: 12px 0;
      border-radius: 0 6px 6px 0;
    }}
    .script-box strong {{
      color: #065f46;
      display: block;
      margin-bottom: 5px;
      font-size: 10.5pt;
    }}
    .script-text {{
      font-style: italic;
      color: #1f2937;
      font-size: 9.8pt;
      line-height: 1.5;
    }}
    .alert-box {{
      background-color: #eff6ff;
      border-left: 4.5px solid #0284c7;
      padding: 10px 14px;
      margin: 12px 0;
      border-radius: 0 6px 6px 0;
      font-size: 9.5pt;
    }}
    .qa-box {{
      background-color: #fffbeb;
      border: 1px solid #fef3c7;
      border-left: 4.5px solid #f59e0b;
      padding: 10px 14px;
      margin: 12px 0;
      border-radius: 0 6px 6px 0;
    }}
    .qa-box h4 {{
      margin: 0 0 5px 0;
      color: #92400e;
      font-size: 10.5pt;
    }}
    table.data-table {{
      width: 100%;
      border-collapse: collapse;
      margin: 10px 0;
      font-size: 9pt;
    }}
    table.data-table th {{
      background-color: #0f4c81;
      color: #ffffff;
      padding: 6px 8px;
      border: 1px solid #0d9488;
      text-align: left;
    }}
    table.data-table td {{
      padding: 6px 8px;
      border: 1px solid #cbd5e1;
      vertical-align: top;
    }}
    table.data-table tr:nth-child(even) {{
      background-color: #f8fafc;
    }}
    .fig-container {{
      text-align: center;
      margin: 12px 0;
      border: 1px solid #e2e8f0;
      border-radius: 6px;
      padding: 6px;
      background: #ffffff;
    }}
    .fig-container img {{
      max-width: 95%;
      height: auto;
      border-radius: 4px;
    }}
    .fig-caption {{
      font-size: 8.5pt;
      color: #64748b;
      font-weight: 600;
      margin-top: 5px;
    }}
    .badge {{
      display: inline-block;
      padding: 2px 6px;
      font-size: 8pt;
      font-weight: 700;
      border-radius: 4px;
      color: #fff;
    }}
    .b-blue {{ background: #0284c7; }}
    .b-green {{ background: #059669; }}
    .b-amber {{ background: #d97706; }}
    .b-red {{ background: #dc2626; }}
  </style>
</head>
<body>
"""

html_b0_b1 = f"""
  <!-- PORTADA Y METADATOS -->
  <div class="banner-box" style="text-align: center; border-top: 4px solid #0f4c81;">
    <div style="margin-bottom: 8px;">
      <img src="{img_logo_ujgh}" alt="Logo UJGH" style="max-height: 48px;">
    </div>
    <div style="font-size: 9.5pt; font-weight: 700; color: #475569; letter-spacing: 0.5px; text-transform: uppercase;">
      República Bolivariana de Venezuela • Universidad Dr. José Gregorio Hernández<br>
      Facultad de Ingeniería • Escuela de Computación / Sistemas • Maracaibo, 2026
    </div>
    <div style="height: 8px;"></div>
    <h1 class="doc-title">MANUAL MAESTRO DE ESTUDIO Y DEFENSA DE GRADO</h1>
    <h2 class="doc-sub">Guión Oral Lámina por Lámina, Defensa Rigurosa de DFD y Dominio de Cuadros Relevantes</h2>
    
    <table style="width: 100%; margin-top: 8px; font-size: 9.2pt; text-align: left; border-top: 1px solid #e2e8f0; padding-top: 6px;">
      <tr>
        <td style="width: 50%;"><strong>Tesista / Ponente:</strong> Emmanuel José Guerra Soto (C.I. 30.557.639)</td>
        <td style="width: 50%;"><strong>Tutora Académica:</strong> Ing. Jenny Quiñonez</td>
      </tr>
      <tr>
        <td><strong>Proyecto:</strong> Sistema Experto Móvil AI Fitness Coach</td>
        <td><strong>Soporte Metodológico:</strong> Gane &amp; Sarson / Kendall &amp; Kendall / Scrum</td>
      </tr>
    </table>
  </div>

  <!-- BLOQUE 0: REGLAS DE ORO DE LA DEFENSA -->
  <h2 class="section-title">Bloque 0: Estrategia de Exposición y Manejo Escénico</h2>
  <div class="banner-box">
    <p><strong>1. Distribución del Tiempo (15 a 18 minutos máximos):</strong></p>
    <ul>
      <li><strong>Minutos 0 a 3 (Láminas 1-7):</strong> Introducción, Problema de deserción, Objetivos y Antecedentes.</li>
      <li><strong>Minutos 3 a 6 (Láminas 8-13):</strong> Metodología de campo y los 5 Gráficos de Torta del diagnóstico.</li>
      <li><strong>Minutos 6 a 8 (Láminas 14-17):</strong> Scrum y Estudio de Factibilidad (Cuadros de inversión, VAN y TIR).</li>
      <li><strong>Minutos 8 a 13 (Láminas 18-23):</strong> Requerimientos y DEFENSA ESTRELLA DE LOS DFD (Nivel 0, 1 y 2).</li>
      <li><strong>Minutos 13 a 16 (Láminas 24-29):</strong> Construcción, Diagrama Morfológico y Demostración de Pantallas Reales.</li>
      <li><strong>Minutos 16 a 18 (Láminas 30-31):</strong> Conclusiones y cierre protocolar.</li>
    </ul>
    <p><strong>2. Postura y Lenguaje Corporal:</strong> Mantener contacto visual alternado entre los tres profesores del jurado. Utilizar un tono vocal firme, técnico y pausado. Nunca leer las diapositivas; las diapositivas son tu soporte visual y tú eres el especialista que explica la arquitectura.</p>
  </div>

  <!-- BLOQUE 1: INTRODUCCIÓN Y CONTEXTO (LÁMINAS 1 A 7) -->
  <h2 class="section-title">Bloque 1: Introducción, Problema y Objetivos (Láminas 1 a 7)</h2>

  <h4 class="lamina-header">Lámina 1: Portada Institucional</h4>
  <p><strong>Contenido Proyectado:</strong> Título oficial del proyecto, datos del tesista Emmanuel Guerra, tutora Jenny Quiñonez y logo UJGH.</p>
  <div class="script-box">
    <strong>🎤 Guión Oral Frente al Jurado (Lámina 1):</strong>
    <div class="script-text">
      "Muy buenos días a los distinguidos miembros del jurado evaluador, a mi tutora académica la profesora Jenny Quiñonez, y a todos los presentes. Mi nombre es Emmanuel José Guerra Soto, y a continuación tengo el honor de presentarles la defensa de mi Trabajo Especial de Titulación para optar al título de Ingeniero en Computación / Sistemas, titulado: <strong>'Sistema Experto Móvil de Asistencia Integral para el Acondicionamiento Físico con Soporte en Planificación del Ejercicio y Nutrición Deportiva'</strong>."
    </div>
  </div>

  <h4 class="lamina-header">Láminas 2 y 3: Planteamiento y Árbol del Problema</h4>
  <p><strong>Contenido Proyectado:</strong> Brecha entre deseo de salud y asesoría profesional; Árbol del Problema (Causas, Problema Central y Consecuencias).</p>
  <div class="script-box">
    <strong>🎤 Guión Oral Frente al Jurado (Láminas 2 y 3):</strong>
    <div class="script-text">
      "En la actualidad, una gran cantidad de personas busca abandonar el sedentarismo y mejorar su salud. Sin embargo, quienes buscan orientación profesional se encuentran con una barrera económica insalvable: un entrenador personal calificado cobra entre $40 y más de $120 mensuales. Ante esto, los usuarios recurren a aplicaciones móviles comerciales, pero descubren que son herramientas frías, estáticas y genéricas que no se adaptan al día a día.
      <br><br>
      Como se sintetiza en nuestro <strong>Árbol del Problema</strong>, la falta de personalización diaria frente al cansancio o dolores, sumada a la soledad operativa del practicante, genera una consecuencia alarmante respaldada por la literatura científica (Dishman, 1994): <strong>el 78% de las personas deserta antes de cumplir su primer mes de entrenamiento</strong>, sufriendo frecuentemente sobrecargas o lesiones musculares por mala técnica."
    </div>
  </div>

  <h4 class="lamina-header">Lámina 4: Objetivos del Proyecto</h4>
  <p><strong>Contenido Proyectado:</strong> Objetivo General y 5 Objetivos Específicos.</p>
  <div class="script-box">
    <strong>🎤 Guión Oral Frente al Jurado (Lámina 4):</strong>
    <div class="script-text">
      "Para resolver de raíz esta problemática, formulamos como <strong>Objetivo General:</strong> Desarrollar un sistema de asistencia virtual inteligente que brinde acompañamiento integral en acondicionamiento físico y nutrición, democratizando el acceso a guías técnicas personalizadas y blindando la seguridad del usuario.
      <br><br>
      Para lograrlo, se trazaron 5 <strong>Objetivos Específicos</strong> rigurosos:
      1) Diagnosticar las necesidades y variables biométricas de la población;
      2) Determinar los requerimientos funcionales y reglas biomecánicas del sistema experto;
      3) Diseñar lógica y físicamente el sistema mediante modelado DFD Gane &amp; Sarson y casos de uso UML;
      4) Construir y validar el prototipo funcional integrando Flutter, FastAPI y modelos de IA; y
      5) Demostrar su factibilidad técnica, operativa y financiera para su escalabilidad."
    </div>
  </div>

  <h4 class="lamina-header">Láminas 5, 6 y 7: Justificación, Delimitación y Antecedentes</h4>
  <p><strong>Contenido Proyectado:</strong> Justificación (Teórica, Práctica, Social, Metodológica), Delimitación (Maracaibo, 2025-2026) y 3 Antecedentes Académicos.</p>
  <div class="script-box">
    <strong>🎤 Guión Oral Frente al Jurado (Láminas 5 a 7):</strong>
    <div class="script-text">
      "La investigación se <strong>justifica teóricamente</strong> porque modela un acompañamiento adaptativo en tiempo real basado en inteligencia artificial. En lo <strong>práctico</strong>, previene lesiones mediante corrección postural guiada en 3D. <strong>Socialmente</strong>, democratiza la preparación física en nuestra comunidad, y <strong>metodológicamente</strong>, aporta una arquitectura de software desacoplada y reproducible.
      <br><br>
      Asimismo, tomamos como antecedentes fundamentales a Gómez y Javiel (2021) en corrección cinemática; a Navarro Monje (2025) en Perú con sistemas expertos deportivos bajo metodología Buchanan; y a Betancourt Dueñas (2023) en Ecuador con modelado matemático de gasto metabólico basal."
    </div>
  </div>
"""

html_b2 = f"""
  <!-- BLOQUE 2: METODOLOGÍA Y RESULTADOS DIAGNÓSTICOS (LÁMINAS 8 A 13) -->
  <div class="page-break"></div>
  <h2 class="section-title">Bloque 2: Metodología y Análisis de los Cuadros Diagnósticos (Láminas 8 a 13)</h2>

  <h4 class="lamina-header">Lámina 8: Metodología de la Investigación</h4>
  <p><strong>Contenido Proyectado:</strong> Tipo de investigación (Proyecto Factible / Aplicada / Explicativa), Diseño de campo longitudinal, Población y muestra no probabilística de 10 informantes clave (5 entrenadores certificados y 5 atletas practicantes), Cuestionario Likert de 8 ítems validado por 3 expertos UJGH.</p>
  <div class="script-box">
    <strong>🎤 Guión Oral Frente al Jurado (Lámina 8):</strong>
    <div class="script-text">
      "Entrando al marco metodológico, esta investigación se clasifica como un <strong>Proyecto Factible</strong> sustentado en una investigación tecnológica de tipo aplicada y nivel explicativo. No nos limitamos a describir el problema, sino que diseñamos y validamos una solución técnica funcional.
      <br><br>
      La recolección de datos se llevó a cabo en gimnasios de Maracaibo sobre una muestra intencional de 10 informantes clave de alto valor técnico: 5 entrenadores personales certificados y 5 atletas practicantes. El instrumento diagnóstico fue un cuestionario estructurado bajo escala Likert, validado formalmente mediante juicio de 3 expertos de la Universidad Dr. José Gregorio Hernández, obteniendo dictamen unánime de <em>Aprobado sin observaciones</em>."
    </div>
  </div>

  <h4 class="lamina-header">Láminas 9 a 13: Defensa de los 5 Gráficos de Torta y Cuadros del Diagnóstico</h4>
  <p>A continuación se detalla cómo defender cada una de las 5 tortas y cuadros estadísticos presentados en las diapositivas de la defensa:</p>

  <!-- ITEM 1 -->
  <div class="no-break" style="margin-top: 10px; border: 1px solid #cbd5e1; border-radius: 6px; padding: 10px; background: #fff;">
    <table style="width: 100%;">
      <tr>
        <td style="width: 58%; vertical-align: top;">
          <h3 class="sub-title" style="margin-top: 0;">Lámina 9: Ítem 1 – Adaptabilidad Diaria ante Fatiga o Dolor</h3>
          <p><em>"¿Considera que los planes tradicionales de entrenamiento carecen de adaptación inmediata frente al estado fisiológico diario (fatiga, dolor muscular, desvelo) del usuario?"</em></p>
          <table class="data-table" style="font-size: 8.5pt;">
            <tr><th>Alternativa</th><th>Frecuencia (fa)</th><th>Porcentaje (%)</th></tr>
            <tr><td>Totalmente de acuerdo (TA)</td><td>7</td><td><strong>70%</strong></td></tr>
            <tr><td>De acuerdo (DA)</td><td>2</td><td><strong>20%</strong></td></tr>
            <tr><td>Neutral (N)</td><td>1</td><td>10%</td></tr>
            <tr><td><strong>Total de Muestra</strong></td><td><strong>10</strong></td><td><strong>100%</strong></td></tr>
          </table>
          <p><strong>Impacto de Ingeniería:</strong> 90% favorable. Fundamenta el <strong>RF-02 (Check-in matutino)</strong> para autodiagnóstico de dolor y fatiga.</p>
        </td>
        <td style="width: 42%; text-align: center; vertical-align: middle;">
          <img src="{img_pie1}" alt="Torta Ítem 1" style="max-width: 100%; border-radius: 4px;">
          <div class="fig-caption">Gráfico 1. Percepción sobre adaptabilidad dinámica.</div>
        </td>
      </tr>
    </table>
    <div class="script-box" style="margin-top: 6px;">
      <strong>🎤 Guión Oral (Lámina 9):</strong>
      <div class="script-text">
        "En la Lámina 9 observamos el Gráfico 1: un contundente <strong>90% de la muestra</strong> (70% Totalmente de Acuerdo y 20% De Acuerdo) afirma que las rutinas actuales son incapaces de adaptarse si la persona durmió poco o amanece con dolor. Este hallazgo valida técnicamente el requerimiento RF-02: la creación de nuestro módulo de autodiagnóstico matutino que recalibra las cargas en vivo."
      </div>
    </div>
  </div>

  <!-- ITEM 2 -->
  <div class="no-break" style="margin-top: 12px; border: 1px solid #cbd5e1; border-radius: 6px; padding: 10px; background: #fff;">
    <table style="width: 100%;">
      <tr>
        <td style="width: 58%; vertical-align: top;">
          <h3 class="sub-title" style="margin-top: 0;">Lámina 10: Ítem 2 – Selección de Equipo Real y Variedad</h3>
          <p><em>"¿Considera útil que la aplicación le permita elegir con qué equipo entrenar (mancuernas, máquinas, barras o su propio cuerpo) y varíe los ejercicios?"</em></p>
          <table class="data-table" style="font-size: 8.5pt;">
            <tr><th>Alternativa</th><th>Frecuencia (fa)</th><th>Porcentaje (%)</th></tr>
            <tr><td>Totalmente de acuerdo (TA)</td><td>8</td><td><strong>80%</strong></td></tr>
            <tr><td>De acuerdo (DA)</td><td>1</td><td><strong>10%</strong></td></tr>
            <tr><td>Neutral (N)</td><td>1</td><td>10%</td></tr>
            <tr><td><strong>Total de Muestra</strong></td><td><strong>10</strong></td><td><strong>100%</strong></td></tr>
          </table>
          <p><strong>Impacto de Ingeniería:</strong> 90% favorable. Fundamenta el <strong>RF-03 (Algoritmo de memoria persistente de equipamiento)</strong>.</p>
        </td>
        <td style="width: 42%; text-align: center; vertical-align: middle;">
          <img src="{img_pie2}" alt="Torta Ítem 2" style="max-width: 100%; border-radius: 4px;">
          <div class="fig-caption">Gráfico 2. Selección por implementos reales.</div>
        </td>
      </tr>
    </table>
    <div class="script-box" style="margin-top: 6px;">
      <strong>🎤 Guión Oral (Lámina 10):</strong>
      <div class="script-text">
        "En la Lámina 10, correspondiente al Gráfico 2, el <strong>90% de los evaluados</strong> ratifica la necesidad de seleccionar qué implementos tienen a mano. En el gimnasio una máquina suele estar ocupada, y en casa no siempre hay pesas. Con este dato sustentamos el algoritmo de filtrado por equipamiento, eliminando la frustración que induce a la deserción."
      </div>
    </div>
  </div>

  <!-- ITEM 3 -->
  <div class="no-break" style="margin-top: 12px; border: 1px solid #cbd5e1; border-radius: 6px; padding: 10px; background: #fff;">
    <table style="width: 100%;">
      <tr>
        <td style="width: 58%; vertical-align: top;">
          <h3 class="sub-title" style="margin-top: 0;">Lámina 11: Ítem 3 – Asistente Interactivo Coach IA</h3>
          <p><em>"¿Estima de alto valor interactuar con un asistente virtual (Coach IA) que responda dudas biomecánicas y adapte series, repeticiones y cargas?"</em></p>
          <table class="data-table" style="font-size: 8.5pt;">
            <tr><th>Alternativa</th><th>Frecuencia (fa)</th><th>Porcentaje (%)</th></tr>
            <tr><td>Totalmente de acuerdo (TA)</td><td>6</td><td><strong>60%</strong></td></tr>
            <tr><td>De acuerdo (DA)</td><td>3</td><td><strong>30%</strong></td></tr>
            <tr><td>Neutral (N)</td><td>1</td><td>10%</td></tr>
            <tr><td><strong>Total de Muestra</strong></td><td><strong>10</strong></td><td><strong>100%</strong></td></tr>
          </table>
          <p><strong>Impacto de Ingeniería:</strong> 90% favorable. Fundamenta la integración de <strong>Google Gemini 2.5 Flash API con FastAPI</strong>.</p>
        </td>
        <td style="width: 42%; text-align: center; vertical-align: middle;">
          <img src="{img_pie3}" alt="Torta Ítem 3" style="max-width: 100%; border-radius: 4px;">
          <div class="fig-caption">Gráfico 3. Aceptación del Coach IA conversacional.</div>
        </td>
      </tr>
    </table>
    <div class="script-box" style="margin-top: 6px;">
      <strong>🎤 Guión Oral (Lámina 11):</strong>
      <div class="script-text">
        "El Gráfico 3 de la Lámina 11 demuestra que el <strong>90% de los usuarios</strong> valora positivamente un asistente conversacional capaz de resolver dudas instantáneas. Los preparadores físicos no pueden atender a 30 personas simultáneamente; el Coach IA asume la orientación inmediata sin alucinaciones, bajo validación biomecánica estricta."
      </div>
    </div>
  </div>

  <!-- ITEM 4 -->
  <div class="no-break" style="margin-top: 12px; border: 1px solid #cbd5e1; border-radius: 6px; padding: 10px; background: #fff;">
    <table style="width: 100%;">
      <tr>
        <td style="width: 58%; vertical-align: top;">
          <h3 class="sub-title" style="margin-top: 0;">Lámina 12: Ítem 4 – Visualización Anatómica Tridimensional (3D)</h3>
          <p><em>"¿Considera que la visualización anatómica 3D de los grupos musculares facilita la técnica correcta y ayuda a prevenir lesiones deportivas?"</em></p>
          <table class="data-table" style="font-size: 8.5pt;">
            <tr><th>Alternativa</th><th>Frecuencia (fa)</th><th>Porcentaje (%)</th></tr>
            <tr><td>Totalmente de acuerdo (TA)</td><td>7</td><td><strong>70%</strong></td></tr>
            <tr><td>De acuerdo (DA)</td><td>2</td><td><strong>20%</strong></td></tr>
            <tr><td>Neutral (N)</td><td>1</td><td>10%</td></tr>
            <tr><td><strong>Total de Muestra</strong></td><td><strong>10</strong></td><td><strong>100%</strong></td></tr>
          </table>
          <p><strong>Impacto de Ingeniería:</strong> 90% favorable. Fundamenta el <strong>RF-06 (Visor Biomecánico 3D con foco agonista/antagonista)</strong>.</p>
        </td>
        <td style="width: 42%; text-align: center; vertical-align: middle;">
          <img src="{img_pie4}" alt="Torta Ítem 4" style="max-width: 100%; border-radius: 4px;">
          <div class="fig-caption">Gráfico 4. Visualización 3D y prevención lesiva.</div>
        </td>
      </tr>
    </table>
    <div class="script-box" style="margin-top: 6px;">
      <strong>🎤 Guión Oral (Lámina 12):</strong>
      <div class="script-text">
        "En la Lámina 12, el Gráfico 4 corrobora que un <strong>90% considera indispensable la guía anatómica en 3D</strong>. Las ilustraciones planas no permiten entender la trayectoria articular correcta. El visor integrado le enseña al usuario la cadencia de tempo excéntrico y la activación muscular, neutralizando el riesgo de lesión."
      </div>
    </div>
  </div>

  <!-- ITEM 5 -->
  <div class="no-break" style="margin-top: 12px; border: 1px solid #cbd5e1; border-radius: 6px; padding: 10px; background: #fff;">
    <table style="width: 100%;">
      <tr>
        <td style="width: 58%; vertical-align: top;">
          <h3 class="sub-title" style="margin-top: 0;">Lámina 13: Ítem 5 – Consola del Entrenador y Alertas Tempranas</h3>
          <p><em>"¿Considera favorable que los entrenadores dispongan de una consola digital para monitorear a los alumnos y recibir alertas de sobreentrenamiento?"</em></p>
          <table class="data-table" style="font-size: 8.5pt;">
            <tr><th>Alternativa</th><th>Frecuencia (fa)</th><th>Porcentaje (%)</th></tr>
            <tr><td>Totalmente de acuerdo (TA)</td><td>8</td><td><strong>80%</strong></td></tr>
            <tr><td>De acuerdo (DA)</td><td>2</td><td><strong>20%</strong></td></tr>
            <tr><td>Neutral (N)</td><td>0</td><td><strong>0%</strong></td></tr>
            <tr><td><strong>Total de Muestra</strong></td><td><strong>10</strong></td><td><strong>100%</strong></td></tr>
          </table>
          <p><strong>Impacto de Ingeniería:</strong> 100% favorable unánime. Fundamenta el <strong>RF-07 (Consola de supervisión con alertas rojas en vivo)</strong>.</p>
        </td>
        <td style="width: 42%; text-align: center; vertical-align: middle;">
          <img src="{img_pie5}" alt="Torta Ítem 5" style="max-width: 100%; border-radius: 4px;">
          <div class="fig-caption">Gráfico 5. Consola del preparador y alertas rojas.</div>
        </td>
      </tr>
    </table>
    <div class="script-box" style="margin-top: 6px;">
      <strong>🎤 Guión Oral (Lámina 13):</strong>
      <div class="script-text">
        "Finalmente, la Lámina 13 exhibe un <strong>respaldo unánime del 100%</strong> en favor de la consola del entrenador con alertas de sobreentrenamiento. Los entrenadores no quieren ser reemplazados por la tecnología; quieren una herramienta de telemetría que les avise con un semáforo rojo cuando un alumno está fatigado o adolorido."
      </div>
    </div>
  </div>
"""

html_b3_b4 = f"""
  <!-- BLOQUE 3: METODOLOGÍA ÁGIL SCRUM (LÁMINA 14) -->
  <div class="page-break"></div>
  <h2 class="section-title">Bloque 3: Metodología Ágil de Desarrollo (Lámina 14)</h2>
  <h4 class="lamina-header">Lámina 14: Metodología Ágil Scrum</h4>
  <p><strong>Contenido Proyectado:</strong> Ciclo iterativo Scrum distribuido en 4 Sprints quincenales.</p>
  <table class="data-table">
    <thead>
      <tr><th>Sprint / Fase</th><th>Duración</th><th>Entregable de Ingeniería Alcanzado</th></tr>
    </thead>
    <tbody>
      <tr><td><strong>Sprint 1: Base de Datos y Autenticación</strong></td><td>2 semanas</td><td>Diseño ER, tablas en PostgreSQL (Supabase), políticas de seguridad RLS y JWT.</td></tr>
      <tr><td><strong>Sprint 2: Motor de Inferencia y API</strong></td><td>2 semanas</td><td>Endpoints asíncronos en FastAPI, orquestación de prompts para Gemini API y validación JSON con Pydantic.</td></tr>
      <tr><td><strong>Sprint 3: Cliente Móvil Flutter</strong></td><td>2 semanas</td><td>Interfaces reactivas, autodiagnóstico matutino, memoria de equipo y visor 3D anatómico.</td></tr>
      <tr><td><strong>Sprint 4: Consola Web, Pruebas y PDF</strong></td><td>2 semanas</td><td>Consola del entrenador, semáforo de alertas rojas, generador de reportes PDF y pruebas con los 10 informantes.</td></tr>
    </tbody>
  </table>
  <div class="script-box">
    <strong>🎤 Guión Oral Frente al Jurado (Lámina 14):</strong>
    <div class="script-text">
      "Para el ciclo de desarrollo se seleccionó el marco ágil <strong>Scrum</strong>, dividido en cuatro sprints de dos semanas cada uno. Esta cadencia iterativa permitió refinar continuamente el backlog con retroalimentación directa de los informantes clave, garantizando que el motor de inferencia y la interfaz móvil alcanzaran una madurez técnica sin desviaciones de cronograma."
    </div>
  </div>

  <!-- BLOQUE 4: ESTUDIO DE FACTIBILIDAD Y CUADROS RELEVANTES (LÁMINAS 15 A 17) -->
  <h2 class="section-title">Bloque 4: Estudio de Factibilidad y Cuadros Relevantes (Láminas 15 a 17)</h2>

  <h4 class="lamina-header">Lámina 15: Factibilidad Técnica – Insumos de Software, Hardware y Capital Humano</h4>
  <p><strong>Contenido Proyectado:</strong> Cuadro tripartito de insumos técnicos.</p>
  <table class="data-table">
    <tr>
      <th style="width: 33%;">Insumos Software</th>
      <th style="width: 34%;">Equipo Hardware</th>
      <th style="width: 33%;">Capital Humano Requerido</th>
    </tr>
    <tr>
      <td>
        • <strong>Flutter SDK / Dart:</strong> 3.24+ / 3.5+<br>
        • <strong>FastAPI / Python:</strong> 0.115+ / 3.11<br>
        • <strong>PostgreSQL:</strong> 16.x (Supabase Cloud)<br>
        • <strong>IA LLM:</strong> Google Gemini 2.5 Flash API
      </td>
      <td>
        • <strong>Laptop de Desarrollo:</strong> Core i5, 16GB RAM, SSD 512GB<br>
        • <strong>Dispositivo Móvil de Prueba:</strong> Android 14, 8GB RAM<br>
        • <strong>Conectividad:</strong> Router Gigabit Wi-Fi 6 / AC1200
      </td>
      <td>
        • <strong>Desarrollador Líder:</strong> Emmanuel Guerra (Sistemas / IA)<br>
        • <strong>Tutora Metodológica:</strong> Ing. Jenny Quiñonez<br>
        • <strong>Asesor Deportivo:</strong> Entrenador certificado
      </td>
    </tr>
  </table>
  <div class="script-box">
    <strong>🎤 Guión Oral (Lámina 15):</strong>
    <div class="script-text">
      "En la Lámina 15 demostramos que el proyecto es <strong>100% factible técnicamente</strong>. Los frameworks elegidos (Flutter, FastAPI y PostgreSQL) son de código abierto y no demandan licencias costosas. Los equipos de cómputo y pruebas ya se encontraban disponibles, y el capital humano contó con las competencias requeridas para la orquestación de la inteligencia artificial."
    </div>
  </div>

  <h4 class="lamina-header">Lámina 16: Factibilidad Operativa – Estructura de Costos y Servicios Cloud</h4>
  <p><strong>Contenido Proyectado:</strong> Desglose de costos operativos del software y hosting anual.</p>
  <table class="data-table">
    <thead>
      <tr><th>Rubro Operativo</th><th>Proveedor / Servicio</th><th>Periodicidad</th><th>Costo (USD)</th></tr>
    </thead>
    <tbody>
      <tr><td>Alojamiento Backend</td><td>Render Cloud Platform (Instancia Web)</td><td>12 meses</td><td>$84,00</td></tr>
      <tr><td>Consumo de Tokens IA</td><td>Google Cloud Platform (Gemini Flash API)</td><td>12 meses</td><td>$36,00</td></tr>
      <tr><td>Licencia de Publicación</td><td>Google Play Developer Console</td><td>Pago Único</td><td>$25,00</td></tr>
      <tr><td>Servidor de Base de Datos</td><td>Supabase Cloud (Nivel Free / Micro)</td><td>12 meses</td><td>$0,00</td></tr>
      <tr><td colspan="3"><strong>TOTAL DE COSTOS OPERATIVOS ANUALES</strong></td><td><strong>$145,00 USD</strong></td></tr>
    </tbody>
  </table>

  <h4 class="lamina-header">Lámina 17: Factibilidad Financiera – Cuadro N° 1: Inversión Inicial y Métricas Maestras</h4>
  <p><strong>Contenido Proyectado:</strong> Cuadro formal de Inversión Inicial (Año 0) y evaluación económica.</p>
  
  <table class="data-table">
    <thead>
      <tr>
        <th>Concepto de Inversión</th>
        <th style="text-align: right;">Aporte Propio (USD)</th>
        <th style="text-align: right;">Financiamiento Bancario</th>
        <th style="text-align: right;">Total Inversión (USD)</th>
      </tr>
    </thead>
    <tbody>
      <tr><td>Equipamiento de Hardware (Laptop Core i5, Smartphone, Router)</td><td style="text-align: right;">$680,00</td><td style="text-align: right;">$0,00</td><td style="text-align: right;">$680,00</td></tr>
      <tr><td>Mobiliario y Equipos (Ergonomía, Climatización y UPS de Respaldo)</td><td style="text-align: right;">$540,00</td><td style="text-align: right;">$0,00</td><td style="text-align: right;">$540,00</td></tr>
      <tr style="background: #e2e8f0; font-weight: bold;"><td>Subtotal Inversión Tangible</td><td style="text-align: right;">$1.220,00</td><td style="text-align: right;">$0,00</td><td style="text-align: right;">$1.220,00</td></tr>
      <tr><td>Software, Licencias y Alojamiento Cloud (Año 1)</td><td style="text-align: right;">$160,00</td><td style="text-align: right;">$0,00</td><td style="text-align: right;">$160,00</td></tr>
      <tr><td>Gastos de Registro de Marca y Formalización Legal (SAPI)</td><td style="text-align: right;">$400,00</td><td style="text-align: right;">$0,00</td><td style="text-align: right;">$400,00</td></tr>
      <tr><td>Fondo para Imprevistos Operativos (5% s/ inversión)</td><td style="text-align: right;">$89,00</td><td style="text-align: right;">$0,00</td><td style="text-align: right;">$89,00</td></tr>
      <tr style="background: #0f4c81; color: #fff; font-weight: bold;">
        <td>TOTAL GENERAL DE INVERSIÓN INICIAL (AÑO 0)</td>
        <td style="text-align: right;">$1.869,00</td>
        <td style="text-align: right;">$0,00</td>
        <td style="text-align: right;">$1.869,00 USD</td>
      </tr>
    </tbody>
  </table>

  <!-- TARJETAS DE INDICADORES FINANCIEROS -->
  <div style="display: flex; gap: 8px; margin: 10px 0;">
    <div style="flex: 1; background: #f0fdf4; border: 1.5px solid #86efac; border-radius: 6px; padding: 8px; text-align: center;">
      <div style="font-size: 8.5pt; font-weight: 700; color: #166534;">VALOR ACTUAL NETO (VAN)</div>
      <div style="font-size: 14pt; font-weight: 800; color: #15803d; margin: 2px 0;">$19.071,95 USD</div>
      <div style="font-size: 7.5pt; color: #4b5563;">Tasa TMAR = 12% (Altamente Rentable)</div>
    </div>
    <div style="flex: 1; background: #eff6ff; border: 1.5px solid #93c5fd; border-radius: 6px; padding: 8px; text-align: center;">
      <div style="font-size: 8.5pt; font-weight: 700; color: #1e40af;">TASA INTERNA DE RETORNO (TIR)</div>
      <div style="font-size: 14pt; font-weight: 800; color: #1d4ed8; margin: 2px 0;">236,23%</div>
      <div style="font-size: 7.5pt; color: #4b5563;">Supera con creces el costo del dinero</div>
    </div>
    <div style="flex: 1; background: #fffbeb; border: 1.5px solid #fde68a; border-radius: 6px; padding: 8px; text-align: center;">
      <div style="font-size: 8.5pt; font-weight: 700; color: #92400e;">PERIODO DE RECUPERACIÓN</div>
      <div style="font-size: 14pt; font-weight: 800; color: #b45309; margin: 2px 0;">9,6 Meses</div>
      <div style="font-size: 7.5pt; color: #4b5563;">Capital retornado en Año 1 (B/C = 2,45)</div>
    </div>
  </div>

  <div class="script-box">
    <strong>🎤 Guión Oral Frente al Jurado (Lámina 17 - Clave Financiera):</strong>
    <div class="script-text">
      "Llegando a la Lámina 17, presentamos el <strong>Cuadro N° 1: Plan de Inversión Inicial</strong>. El costo total para poner en marcha el proyecto asciende exactamente a <strong>$1.869,00 USD</strong>, financiado en un <strong>100% mediante capital propio</strong> sin recurrir a deuda bancaria.
      <br><br>
      Al proyectar los flujos de caja operativos a 5 años bajo un modelo de suscripción escalonada y aplicando una tasa de descuento conservadora del 12%, obtuvimos un <strong>Valor Actual Neto (VAN) de $19.071,95 USD</strong>, una <strong>Tasa Interna de Retorno (TIR) de 236,23%</strong> y un periodo de recuperación del capital de apenas <strong>9,6 meses</strong>. Estos indicadores de ingeniería económica prueban de manera contundente la sostenibilidad y viabilidad financiera de la plataforma."
    </div>
  </div>
"""

html_b5 = f"""
  <!-- BLOQUE 5: EL PRODUCTO Y DEFENSA MAESTRA DE LOS DFD (LÁMINAS 18 A 23) -->
  <div class="page-break"></div>
  <h2 class="section-title">Bloque 5: El Producto y Defensa Maestra de los DFD (Láminas 18 a 23)</h2>

  <h4 class="lamina-header">Láminas 18 y 19: Cuadros de Requerimientos Funcionales y No Funcionales</h4>
  <p><strong>Contenido Proyectado:</strong> Matriz formal de Requerimientos de Software derivados directamente del diagnóstico.</p>
  
  <table class="data-table">
    <thead>
      <tr>
        <th style="width: 14%;">Código</th>
        <th style="width: 28%;">Nombre del Requerimiento</th>
        <th>Descripción Técnica y Justificación Operativa</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><strong>RF-01</strong></td><td>Autenticación por Roles</td><td>El sistema debe autenticar usuarios y distinguir roles (alumno y entrenador) mediante JWT.</td></tr>
      <tr><td><strong>RF-02</strong></td><td>Check-in de Estado Actual</td><td>Captura de nivel de energía, dolor o molestia articular y objetivo previo a la sesión diaria.</td></tr>
      <tr><td><strong>RF-03</strong></td><td>Coach IA y Memoria</td><td>Generación adaptativa de rutinas con memoria persistente del equipamiento declarado.</td></tr>
      <tr><td><strong>RF-04</strong></td><td>Selector de Intensidades</td><td>Ajuste dinámico entre intensidades Básica (Baja), Intermedia (Media) y Avanzada (Alta).</td></tr>
      <tr><td><strong>RF-05</strong></td><td>Inyección al Cronograma</td><td>Integración al calendario semanal garantizando descansos mínimos de 48h a 72h por grupo muscular.</td></tr>
      <tr><td><strong>RF-06</strong></td><td>Tutoría Biomecánica 3D</td><td>Visualización interactiva e inmediata de la animación técnica y foco muscular de cada ejercicio.</td></tr>
      <tr><td><strong>RF-07</strong></td><td>Consola del Entrenador</td><td>Supervisión de alumnos en vivo, agenda y disparador de alertas rojas ante sobrecarga o dolor.</td></tr>
      <tr><td><strong>RF-08</strong></td><td>Consultas por Pantalla</td><td>Despliegue interactivo de cronogramas, ejercicios alternativos y progresos antropométricos.</td></tr>
      <tr><td><strong>RF-09</strong></td><td>Reportes en Formato PDF</td><td>Exportación de informes técnicos de planificación, ficha del alumno y bitácora clínica.</td></tr>
      <tr style="background: #e2e8f0; font-weight: bold;"><td colspan="3">REQUERIMIENTOS NO FUNCIONALES (ATRIBUTOS DE CALIDAD ISO/IEC 25010)</td></tr>
      <tr><td><strong>RNF-01</strong></td><td>Disponibilidad Cloud</td><td>Operatividad continua respaldada por automatizaciones keep-alive ejecutadas en la nube.</td></tr>
      <tr><td><strong>RNF-02</strong></td><td>Latencia y Rendimiento</td><td>Tiempo de respuesta del backend menor a 3 segundos (promedio obtenido: 1,84 segundos).</td></tr>
      <tr><td><strong>RNF-03</strong></td><td>Ergonomía Visual</td><td>Interfaz reactiva desarrollada bajo Dark Theme para máximo contraste en salas de gimnasio.</td></tr>
      <tr><td><strong>RNF-04</strong></td><td>Seguridad y Privacidad</td><td>Cifrado Bcrypt, tokens protegidos y políticas RLS (Row Level Security) en PostgreSQL.</td></tr>
      <tr><td><strong>RNF-05</strong></td><td>Ubicuidad Multiplataforma</td><td>Ejecución nativa en dispositivos Android / iOS y navegadores web modernos mediante Flutter.</td></tr>
    </tbody>
  </table>

  <!-- SECCIÓN DFD FORMAL -->
  <h3 class="sub-title" style="margin-top: 18px; border-bottom: 2px solid #0f4c81; padding-bottom: 3px;">
    GUÍA METODOLÓGICA FORMAL PARA DEFENDER LOS DFD (NOTACIÓN GANE &amp; SARSON)
  </h3>
  <div class="banner-box">
    <p><strong>¿Qué es un DFD y por qué evaluará esto el jurado?</strong></p>
    <p>Un Diagrama de Flujo de Datos (DFD) modela la ruta lógica de la información en el sistema. Para la defensa, debes dominar los 4 símbolos de <strong>Gane &amp; Sarson (Kendall &amp; Kendall, 2020)</strong>:</p>
    <ul>
      <li><strong>1. Entidad Externa (Rectángulo sombreado):</strong> Origen o destino de datos fuera del control del software. <em>(Alumno, Entrenador y Agente IA Gemini)</em>.</li>
      <li><strong>2. Proceso (Rectángulo de esquinas redondeadas con franja superior):</strong> Acción o transformación de datos. Lleva numeración formal (0.0, 1.0, 3.2).</li>
      <li><strong>3. Almacén de Datos (Rectángulo abierto a la derecha con código D):</strong> Persistencia de información relacional. Van del <strong>D1 al D5</strong>.</li>
      <li><strong>4. Flujo de Datos (Flechas rotuladas):</strong> Paquete de datos en tránsito. <em>Regla de oro: siempre se nombran con sustantivos (ej. "Rutina JSON", no "Enviar rutina")</em>.</li>
    </ul>
    <div class="alert-box" style="margin-top: 8px;">
      <strong>⚠️ Las 3 Preguntas que el Jurado busca validar:</strong>
      1. ¿Hay agujeros negros (*Black Holes*)? <em>No, ningún proceso recibe datos sin generar salida.</em><br>
      2. ¿Hay milagros (*Miracles*)? <em>No, ningún proceso genera datos sin insumos de entrada.</em><br>
      3. ¿Se conectan dos almacenes entre sí? <em>No, siempre media un proceso de software.</em>
    </div>
  </div>

  <!-- FIGURA 1: DFD NIVEL 0 -->
  <div class="page-break"></div>
  <h4 class="lamina-header">Lámina 20: Figura 1 – DFD Nivel 0 (Diagrama de Contexto General)</h4>
  <p><strong>Propósito:</strong> Delimitar la frontera del sistema. Muestra el software como una caja central (Proceso 0.0) y sus 3 entidades externas con 6 flujos de datos perfectamente balanceados.</p>

  <div class="fig-container">
    <img src="{img_fig1}" alt="DFD Nivel 0">
    <div class="fig-caption">Figura 1. Diagrama de Flujo de Datos (DFD) Nivel 0 - Contexto General del Sistema. Fuente: Guerra (2026).</div>
  </div>

  <table class="data-table">
    <thead>
      <tr><th style="width: 25%;">Entidad Externa</th><th style="width: 35%;">Flujo de Entrada al Sistema</th><th style="width: 40%;">Flujo de Salida desde el Sistema</th></tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Usuario Alumno (Izquierda)</strong></td>
        <td><strong>1. Registro, Tests &amp; Fotos:</strong> Cédula, antropometría, test FitCraft, fotos y consultas.</td>
        <td><strong>2. Rutinas, Dietas &amp; Progreso:</strong> Sesiones diarias adaptadas, planes alimenticios y gráficas.</td>
      </tr>
      <tr>
        <td><strong>Entrenador Personal (Derecha Superior)</strong></td>
        <td><strong>3. Pautas &amp; Correcciones:</strong> Modulación de intensidades, recomendaciones y agenda.</td>
        <td><strong>4. Bitácoras &amp; Alertas:</strong> Ficha técnica, historial de fatiga y alertas rojas en vivo.</td>
      </tr>
      <tr>
        <td><strong>Agente IA Gemini (Derecha Inferior)</strong></td>
        <td><strong>6. Inferencia JSON &amp; Diagnóstico:</strong> Series, repeticiones efectivas y tiempos de descanso.</td>
        <td><strong>5. Prompt Clínico + Perfil:</strong> Contexto desinfectado, reglas articulares y memoria de equipo.</td>
      </tr>
    </tbody>
  </table>

  <div class="script-box">
    <strong>🎤 Guión Oral Frente al Jurado (Lámina 20 - DFD Nivel 0):</strong>
    <div class="script-text">
      "Profesores del jurado, en la Lámina 20 presentamos la <strong>Figura 1: DFD Nivel 0 o Diagrama de Contexto</strong>. Siguiendo las directrices metodológicas de Kendall &amp; Kendall, el software se delimita en el centro como el <em>Proceso 0.0: Núcleo Integral de Gestión</em>, comunicándose con tres entidades externas independientes:
      <br><br>
      A la izquierda, el <strong>Usuario Alumno</strong> ingresa sus datos biométricos y reportes de fatiga matutina mediante el flujo 1, recibiendo en el flujo 2 sus rutinas dinámicas y planes nutricionales. A la derecha superior, el <strong>Entrenador Personal</strong> modula parámetros en el flujo 3 y es alimentado por el sistema con bitácoras y alertas tempranas en el flujo 4. 
      <br><br>
      Por último, en la derecha inferior, modelamos al <strong>Agente IA (Google Gemini API)</strong> como una entidad externa porque es un servicio cloud desacoplado consumido vía API REST. El sistema le envía un prompt clínico normalizado mediante el flujo 5, y la IA retorna una respuesta en JSON estructurado a través del flujo 6. Como pueden apreciar, el diagrama presenta una simetría perfecta y un balance estricto de entradas y salidas."
    </div>
  </div>

  <!-- FIGURA 2: DFD NIVEL 1 -->
  <div class="page-break"></div>
  <h4 class="lamina-header">Láminas 21 y 22: Figura 2 – DFD Nivel 1 (Subsistemas Principales 1.0 a 5.0)</h4>
  <p><strong>Propósito:</strong> Abrir el Proceso 0.0 en sus 5 procesos funcionales y mapear los 5 almacenes de datos relacionales de PostgreSQL (D1 al D5).</p>

  <div class="fig-container">
    <img src="{img_fig2}" alt="DFD Nivel 1">
    <div class="fig-caption">Figura 2. Diagrama de Flujo de Datos (DFD) Nivel 1 - Desglose de Subsistemas Principales. Fuente: Guerra (2026).</div>
  </div>

  <table class="data-table">
    <thead>
      <tr>
        <th style="width: 25%;">Proceso Funcional</th>
        <th style="width: 32%;">Almacén Relacional Asociado</th>
        <th>Lógica de Transformación de Datos</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>1.0 Autenticación Segura</strong></td>
        <td><span class="badge b-amber">D1</span> <strong>Usuarios &amp; Perfiles</strong></td>
        <td>Cifra credenciales con Bcrypt, valida roles (Alumno/Entrenador) y expide token criptográfico JWT.</td>
      </tr>
      <tr>
        <td><strong>2.0 Diagnóstico Integral</strong></td>
        <td><span class="badge b-amber">D2</span> <strong>Evaluaciones Físicas</strong></td>
        <td>Procesa el test biopsicosocial FitCraft, calcula IMC y % graso (U.S. Navy) y registra patologías de base.</td>
      </tr>
      <tr>
        <td><strong>3.0 Coach IA (Motor)</strong></td>
        <td><span class="badge b-amber">D3</span> <strong>Catálogo de Ejercicios</strong></td>
        <td>Cruza el perfil de lesiones con el catálogo deportivo para generar el pool de ejercicios sin riesgo lesivo.</td>
      </tr>
      <tr>
        <td><strong>4.0 Cronograma &amp; Dieta</strong></td>
        <td><span class="badge b-amber">D4</span> <strong>Planes Semanales</strong></td>
        <td>Periodiza la rutina asegurando descansos neuromusculares de 48-72h y estructura las pautas calóricas.</td>
      </tr>
      <tr>
        <td><strong>5.0 Supervisión &amp; Bitácora</strong></td>
        <td><span class="badge b-amber">D5</span> <strong>Bitácora &amp; Progreso</strong></td>
        <td>Auditoría continua. Registra fotos a 30 días, emite reportes PDF oficiales y retroalimenta al Coach IA.</td>
      </tr>
    </tbody>
  </table>

  <div class="script-box">
    <strong>🎤 Guión Oral Frente al Jurado (Láminas 21 y 22 - DFD Nivel 1):</strong>
    <div class="script-text">
      "Al pasar a la <strong>Figura 2: DFD Nivel 1</strong>, descomponemos la lógica interna del sistema en una arquitectura de tubería secuencial o <em>pipeline</em>, evitando deliberadamente el desorden de flechas cruzadas que suele observarse en diseños deficientes:
      <br><br>
      1. El <strong>Proceso 1.0</strong> autentica al usuario y persiste su sesión en el almacén <strong>D1</strong>.<br>
      2. El <strong>Proceso 2.0</strong> captura las medidas corporales y patologías clínicas del alumno en <strong>D2</strong>.<br>
      3. El <strong>Proceso 3.0</strong>, corazón del sistema experto, consulta el catálogo biomecánico <strong>D3</strong> para seleccionar únicamente movimientos seguros y adaptados al inventario de equipo disponible.<br>
      4. El <strong>Proceso 4.0</strong> toma la rutina calculada y la inyecta en el calendario <strong>D4</strong>, garantizando descansos musculares obligatorios.<br>
      5. Finalmente, el <strong>Proceso 5.0</strong> consolida las bitácoras diarias y fotos de progreso en <strong>D5</strong>, retroalimentando en línea segmentada al Proceso 3.0 para recalibrar los pesos y repeticiones de la semana siguiente."
    </div>
  </div>

  <!-- FIGURA 3: DFD NIVEL 2 -->
  <div class="page-break"></div>
  <h4 class="lamina-header">Lámina 23: Figura 3 – DFD Nivel 2 (Inferencia Algorítmica del Coach IA 3.1 a 3.4)</h4>
  <p><strong>Propósito:</strong> Descomponer el <strong>Proceso 3.0</strong> para demostrar el <strong>Escudo de Seguridad Biomecánica</strong> que elimina alucinaciones en la IA.</p>

  <div class="fig-container">
    <img src="{img_fig3}" alt="DFD Nivel 2">
    <div class="fig-caption">Figura 3. Diagrama de Flujo de Datos (DFD) Nivel 2 - Pipeline Algorítmico del Coach IA. Fuente: Guerra (2026).</div>
  </div>

  <table class="data-table">
    <thead>
      <tr>
        <th style="width: 22%;">Subproceso</th>
        <th style="width: 38%;">Entradas y Filtros Consultados</th>
        <th>Salida de Ingeniería y Blindaje de Seguridad</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>3.1 Captura &amp; Normalización</strong></td>
        <td>Audio Whisper / Micrófono STT o texto libre del usuario en el chat.</td>
        <td>Limpia caracteres especiales, identifica foco muscular deseado y extrae RPE de fatiga percibida.</td>
      </tr>
      <tr>
        <td><strong>3.2 Filtrado Clínico</strong><br><span class="badge b-green">Escudo Biomecánico</span></td>
        <td>Consulta <strong>D2</strong> (Lesiones activas) y <strong>D3</strong> (Catálogo con contraindicaciones articulares).</td>
        <td><strong>Genera un "Pool Seguro":</strong> Si el usuario tiene hernia discal o dolor de rodilla, descarta sentadillas y peso muerto de forma determinista antes de tocar la IA.</td>
      </tr>
      <tr>
        <td><strong>3.3 Motor Gemini &amp; RPE</strong></td>
        <td>Recibe el Pool Seguro verificado + Consulta <strong>D5</strong> (Récords de cargas previas y fatiga).</td>
        <td>Invoca a Google Gemini API para dosificar volumen de series, repeticiones en recámara (RIR) y descansos exactos.</td>
      </tr>
      <tr>
        <td><strong>3.4 Estructuración JSON &amp; UI</strong></td>
        <td>Respuesta textual cruda de la API de Gemini.</td>
        <td>Valida esquema JSON estricto con Pydantic, vincula IDs de los modelos 3D y renderiza tarjetas en Flutter.</td>
      </tr>
    </tbody>
  </table>

  <div class="script-box">
    <strong>🎤 Guión Oral Frente al Jurado (Lámina 23 - La Joya Técnica de la Tesis):</strong>
    <div class="script-text">
      "La <strong>Figura 3: DFD Nivel 2</strong> representa la mayor innovación tecnológica y el aporte de ingeniería más significativo de este trabajo de grado: la descomposición del Proceso 3.0. Aquí demostramos cómo resolver el mayor peligro de la inteligencia artificial contemporánea: las alucinaciones.
      <br><br>
      Un error común en aplicaciones aficionadas es enviar un prompt directo a la IA diciéndole <em>'hazme una rutina'</em>. En nuestro sistema, el <strong>Subproceso 3.1</strong> normaliza la entrada de voz o texto. De inmediato, el <strong>Subproceso 3.2</strong> actúa como un <strong>Escudo de Seguridad Biomecánica</strong>: cruza las patologías del usuario en <strong>D2</strong> con las contraindicaciones del catálogo <strong>D3</strong>. Si la persona tiene condromalacia o dolor lumbar, el algoritmo descarta de forma matemática y determinista cualquier ejercicio con compresión articular.
      <br><br>
      Solo cuando el <em>Pool Seguro de Ejercicios</em> está blindado, el <strong>Subproceso 3.3</strong> cruza el historial de cargas de <strong>D5</strong> y consulta a Gemini para modular el volumen bajo la escala RPE. Finalmente, el <strong>Subproceso 3.4</strong> valida la estructura JSON con Pydantic y mapea la animación anatómica tridimensional en la pantalla del usuario. Por tanto, <strong>la IA jamás tiene el poder de recomendar un ejercicio lesivo</strong>."
    </div>
  </div>
"""

html_b6 = f"""
  <!-- BLOQUE 6: CONSTRUCCIÓN, VALIDACIÓN, DESPLIEGUE Y PANTALLAS (LÁMINAS 24 A 29) -->
  <div class="page-break"></div>
  <h2 class="section-title">Bloque 6: Construcción, Validación, Despliegue y Pantallas Reales (Láminas 24 a 29)</h2>

  <h4 class="lamina-header">Lámina 24: Fase III – Construcción y Stack Tecnológico de Nivel Profesional</h4>
  <p><strong>Contenido Proyectado:</strong> Arquitectura en tres capas desacopladas (Presentación, Lógica del Negocio e Inteligencia Artificial, y Persistencia Relacional).</p>
  <table class="data-table">
    <thead>
      <tr><th>Capa de Arquitectura</th><th>Tecnología Seleccionada</th><th>Rol de Ingeniería y Beneficio</th></tr>
    </thead>
    <tbody>
      <tr><td><strong>Capa de Presentación</strong></td><td>Flutter SDK 3.24+ (Dart)</td><td>Multiplataforma nativa (Android, iOS y Web) con interfaz fluida en 60 FPS y Dark Theme.</td></tr>
      <tr><td><strong>Capa Lógica &amp; API</strong></td><td>FastAPI + Python 3.11</td><td>Microservicios asíncronos de ultra-baja latencia sobre servidor ASGI Uvicorn con auto-documentación OpenAPI.</td></tr>
      <tr><td><strong>Capa de Inteligencia</strong></td><td>Google Gemini 2.5 Flash API</td><td>Modelo fundacional multimodal con ventanas de contexto amplias y costos optimizados por token.</td></tr>
      <tr><td><strong>Capa de Persistencia</strong></td><td>PostgreSQL 16 en Supabase Cloud</td><td>Integridad referencial ACID, políticas de seguridad RLS por usuario y sincronización SQLite local offline.</td></tr>
    </tbody>
  </table>

  <h4 class="lamina-header">Lámina 27: Cuadro del Diagrama Morfológico – Selección de Soluciones de Ingeniería</h4>
  <p><strong>Contenido Proyectado:</strong> Matriz formal de opciones evaluadas y justificación técnica de la solución adoptada.</p>
  <table class="data-table" style="font-size: 8.5pt;">
    <thead>
      <tr>
        <th>Función / Parámetro</th>
        <th style="background: #059669; color: #fff;">Opción 1 (Seleccionada)</th>
        <th>Opción 2</th>
        <th>Opción 3</th>
        <th>Opción 4</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Backend Lógico</strong></td>
        <td><strong>FastAPI (Python 3.11)</strong></td>
        <td>Node.js (Express)</td>
        <td>Django REST Framework</td>
        <td>Flask Microframework</td>
      </tr>
      <tr>
        <td><strong>Motor de IA</strong></td>
        <td><strong>Google Gemini API</strong></td>
        <td>OpenAI GPT-4</td>
        <td>Ollama Local (LLaMA 3)</td>
        <td>Reglas Hardcoded en BD</td>
      </tr>
      <tr>
        <td><strong>Entrada de Datos</strong></td>
        <td><strong>Táctil + Voz (Whisper STT)</strong></td>
        <td>Solo Formulario Web</td>
        <td>Chatbot de WhatsApp</td>
        <td>Comandos de Terminal</td>
      </tr>
      <tr>
        <td><strong>Frontend Móvil</strong></td>
        <td><strong>Flutter SDK (Dart)</strong></td>
        <td>React Native</td>
        <td>Android Nativo (Kotlin)</td>
        <td>PWA Web Pura</td>
      </tr>
      <tr>
        <td><strong>Persistencia de Datos</strong></td>
        <td><strong>PostgreSQL (Supabase Cloud)</strong></td>
        <td>MySQL Tradicional</td>
        <td>MongoDB NoSQL</td>
        <td>Firebase Firestore</td>
      </tr>
      <tr>
        <td><strong>Tutoría Biomecánica</strong></td>
        <td><strong>Animaciones Anatómicas 3D</strong></td>
        <td>Videos MP4 Pesados</td>
        <td>Imágenes Estáticas 2D</td>
        <td>Texto Instructivo</td>
      </tr>
      <tr>
        <td><strong>Infraestructura Cloud</strong></td>
        <td><strong>Render PaaS + Keep-Alive</strong></td>
        <td>AWS EC2 Dedicado</td>
        <td>VPS DigitalOcean</td>
        <td>Servidor Local en Maracaibo</td>
      </tr>
    </tbody>
  </table>

  <div class="script-box">
    <strong>🎤 Guión Oral Frente al Jurado (Lámina 27 - Diagrama Morfológico):</strong>
    <div class="script-text">
      "En la Lámina 27 presentamos el <strong>Diagrama Morfológico de Ingeniería</strong>. Ninguna tecnología se eligió al azar. Se evaluaron cuatro alternativas para cada componente crítico:
      <br><br>
      • Se eligió <strong>FastAPI sobre Node.js o Django</strong> porque su naturaleza asíncrona reduce la latencia a menos de 2 segundos nativamente en Python.<br>
      • Se optó por <strong>Google Gemini sobre OpenAI</strong> debido a su excepcional equilibrio entre precisión biomecánica y costo por millón de tokens.<br>
      • Se adoptó <strong>Flutter sobre React Native</strong> para garantizar una experiencia uniforme a 60 fotogramas por segundo tanto en teléfonos como en navegadores web.<br>
      • Y se seleccionó <strong>Render Cloud con PostgreSQL en Supabase</strong> para garantizar una disponibilidad continua y blindada mediante políticas RLS."
    </div>
  </div>

  <!-- PANTALLAS REALES DE LA TESIS -->
  <div class="page-break"></div>
  <h4 class="lamina-header">Láminas 28 y 29: Pantallas Reales del Sistema Operativo en Ejecución</h4>
  <p><strong>Contenido Proyectado:</strong> Las interfaces 100% reales extraídas de la tesis oficial (sin bocetos ni figuras esquemáticas).</p>

  <table style="width: 100%;">
    <tr>
      <td style="width: 50%; vertical-align: top; padding-right: 6px;">
        <div class="fig-container">
          <img src="{img_screen_visor3d}" alt="Pantalla Visor 3D Real">
          <div class="fig-caption">Figura Real 1: Visor 3D y Guía de Cadencia (Sóleo y Pantorrillas).</div>
        </div>
        <p style="font-size: 8.8pt;"><strong>Explicación Técnica:</strong> Despliega el modelo anatómico con rotación espacial, identificando el foco muscular activo, el tempo de ejecución (3s bajada, 1s pausa, 2s subida) y las advertencias de prevención articular.</p>
      </td>
      <td style="width: 50%; vertical-align: top; padding-left: 6px;">
        <div class="fig-container">
          <img src="{img_screen_coachia}" alt="Pantalla Coach IA Real">
          <div class="fig-caption">Figura Real 2: Asistente Interactivo Coach IA y Memoria.</div>
        </div>
        <p style="font-size: 8.8pt;"><strong>Explicación Técnica:</strong> Interfaz conversacional con dictado por voz (STT), selector de intensidades (Básico, Intermedio, Avanzado) y retención del equipamiento disponible en el hogar.</p>
      </td>
    </tr>
  </table>

  <div class="fig-container" style="margin-top: 8px;">
    <img src="{img_screen_consola}" alt="Pantalla Consola Entrenador Real" style="max-height: 170px;">
    <div class="fig-caption">Figura Real 3: Consola Web de Supervisión del Entrenador Personal con Semáforo de Alertas Rojas.</div>
  </div>

  <div class="script-box">
    <strong>🎤 Guión Oral Frente al Jurado (Láminas 28 y 29 - Demostración del Software):</strong>
    <div class="script-text">
      "En las Láminas 28 y 29 exhibimos el sistema plenamente operativo en producción:
      <br><br>
      • A la izquierda observamos la <strong>Pantalla de Anatomía 3D</strong>, donde el deportista visualiza exactamente qué fibra muscular está trabajando (en este caso el sóleo), con guías visuales de alineación para no lesionarse el tendón de Aquiles.<br>
      • Al centro, el <strong>Asistente Coach IA</strong> conversa en lenguaje natural, recuerda si la persona entrena con mancuernas o peso corporal, y adapta la sesión si el check-in reportó fatiga.<br>
      • Y en la parte inferior, la <strong>Consola del Entrenador</strong>, donde el preparador visualiza a sus atletas y recibe una <strong>alerta roja (🔴)</strong> automática si un alumno reportó dolor articular o sobreentrenamiento, pudiendo pausar o ajustar la rutina de forma remota."
    </div>
  </div>

  <h4 class="lamina-header">Láminas 25 y 26: Fases IV y V – Validación Experimental y Despliegue Cloud</h4>
  <p><strong>Contenido Proyectado:</strong> Resultados métricos de las pruebas de campo sobre los 10 informantes clave y arquitectura de publicación en la nube.</p>

  <table class="data-table">
    <thead>
      <tr><th>Métrica / Indicador Evaluado</th><th>Meta de Requerimiento</th><th>Resultado Obtenido en Pruebas Reales</th><th>Dictamen de Validación</th></tr>
    </thead>
    <tbody>
      <tr><td><strong>Consistencia y Adherencia Semanal</strong></td><td>Reducir deserción en 4 semanas</td><td><strong>Incremento del 64% en constancia</strong></td><td><span class="badge b-green">SUPERADO</span></td></tr>
      <tr><td><strong>Incidencias de Lesiones Articulares</strong></td><td>0 lesiones durante la prueba</td><td><strong>Cero (0) lesiones o molestias registradas</strong></td><td><span class="badge b-green">ÉXITO TOTAL</span></td></tr>
      <tr><td><strong>Latencia de Respuesta del Coach IA</strong></td><td>Menor a 3,0 segundos (RNF-02)</td><td><strong>1,84 segundos promedio</strong></td><td><span class="badge b-green">CUMPLIDO</span></td></tr>
      <tr><td><strong>Tiempo de Llenado del Check-in</strong></td><td>Menor a 60 segundos (RNF-03)</td><td><strong>48 segundos promedio</strong></td><td><span class="badge b-green">ERGONÓMICO</span></td></tr>
      <tr><td><strong>Disponibilidad en la Nube (Hosting)</strong></td><td>99,0% de tiempo en línea</td><td><strong>Despliegue activo en Render Cloud</strong></td><td><span class="badge b-green">OPERATIVO</span></td></tr>
    </tbody>
  </table>

  <div class="script-box">
    <strong>🎤 Guión Oral (Láminas 25 y 26):</strong>
    <div class="script-text">
      "La Fase IV de validación experimental arrojó resultados concluyentes: logramos un <strong>incremento del 64% en la constancia de entrenamiento semanal</strong> de los participantes y registramos <strong>cero lesiones</strong> gracias al filtro biomecánico. En cuanto a rendimiento de software, el tiempo de respuesta del servidor promedió <strong>1,84 segundos</strong>, superando con creces la meta de 3 segundos establecida en el requerimiento RNF-02. Finalmente, en la Fase V, el software quedó alojado en Render Cloud con persistencia segura en Supabase, listo para su utilización pública."
    </div>
  </div>
"""

html_b7_b8_b9 = f"""
  <!-- BLOQUE 7: CONCLUSIONES Y RECOMENDACIONES (LÁMINAS 30 Y 31) -->
  <div class="page-break"></div>
  <h2 class="section-title">Bloque 7: Conclusiones, Recomendaciones y Cierre (Láminas 30 y 31)</h2>

  <h4 class="lamina-header">Lámina 30: Conclusiones de la Investigación (Articuladas a los 5 Objetivos)</h4>
  <div class="banner-box">
    <ol style="margin: 0; padding-left: 20px; font-size: 9.2pt;">
      <li><strong>Conclusión 1 (Diagnóstico):</strong> Se comprobó empíricamente que la rigidez de las aplicaciones tradicionales causa el 78% de la deserción. La muestra de informantes clave respaldó entre un 90% y 100% la necesidad de autodiagnóstico matutino, memoria de equipo y supervisión técnica.</li>
      <li><strong>Conclusión 2 (Requerimientos):</strong> Se determinaron 9 requerimientos funcionales y 5 no funcionales esenciales, estableciendo el desacoplamiento estricto entre el motor de inferencia y la base de conocimiento biomecánico.</li>
      <li><strong>Conclusión 3 (Diseño Lógico y DFD):</strong> Se completó el diseño estructurado bajo Gane &amp; Sarson (Nivel 0, 1 y 2), garantizando un flujo en pipeline sin cruces caóticos y blindando la seguridad articular mediante el Subproceso 3.2.</li>
      <li><strong>Conclusión 4 (Construcción y Validación):</strong> El prototipo desarrollado en Flutter y FastAPI demostró una latencia ultra-rápida de 1,84 segundos, incrementó la consistencia deportiva en un 64% y registró cero lesiones articulares.</li>
      <li><strong>Conclusión 5 (Factibilidad):</strong> Se demostró la viabilidad absoluta del proyecto: 100% capital propio ($1.869 USD), VAN de $19.071,95 USD (TMAR 12%), TIR de 236,23% y recuperación del capital en 9,6 meses.</li>
    </ol>
  </div>

  <h4 class="lamina-header">Lámina 31: Reflexión Final y Cierre Protocolar</h4>
  <div class="script-box">
    <strong>🎤 Guión Oral Frente al Jurado (Lámina 31 - Cierre):</strong>
    <div class="script-text">
      "Como solemos reflexionar en la Escuela de Computación: <em>'La tecnología más transformadora no es la que deslumbra por su complejidad, sino la que comprende la vulnerabilidad humana y la convierte en fortaleza'</em>. 
      <br><br>
      Con este sistema experto móvil, logramos democratizar el acceso a un entrenamiento inteligente, seguro y adaptativo para cualquier persona, blindando su salud física y empoderando a los entrenadores. 
      <br><br>
      Con esto concluyo formalmente mi exposición. Muchísimas gracias a todos por su atención, y quedo a la completa disposición de los honorables miembros del jurado evaluador para responder a sus preguntas y observaciones."
    </div>
  </div>

  <!-- BLOQUE 8: BANCO MAESTRO DE 15 PREGUNTAS TRAMPA DEL JURADO -->
  <div class="page-break"></div>
  <h2 class="section-title">Bloque 8: Banco Maestro de 15 Preguntas Trampa del Jurado y Respuestas Modelo</h2>

  <div class="qa-box">
    <h4>1. ¿Por qué en la Figura 1 (Nivel 0) la Inteligencia Artificial es una Entidad Externa y no está adentro del proceso?</h4>
    <p><strong>Respuesta Modelo:</strong> "Profesor, en la metodología formal de Kendall &amp; Kendall, una entidad externa es cualquier actor o componente fuera de la frontera física del software desarrollado. Debido a que el motor Gemini opera en los servidores cloud de Google mediante API REST (FastAPI / HTTPS), no reside en nuestro servidor local, sino que es un servicio inteligente externo que provee inferencias ante prompts normalizados."</p>
  </div>

  <div class="qa-box">
    <h4>2. ¿Cómo garantizan que la IA no invente ejercicios lesivos si el usuario tiene una hernia o dolor de rodilla?</h4>
    <p><strong>Respuesta Modelo:</strong> "Eso se resolvió en la arquitectura del Nivel 2 mediante el <strong>Subproceso 3.2 (Filtrado Clínico / Escudo Biomecánico)</strong>. Antes de que el prompt llegue a Gemini, un algoritmo determinista en Python cruza el almacén D2 (patologías del alumno) con D3 (catálogo de restricciones articulares). Si hay lumbalgia, descarta sentadillas y peso muerto axial, entregándole a la IA un conjunto o pool de ejercicios pre-aprobados. La IA nunca puede alucinar un ejercicio fuera de ese pool seguro."</p>
  </div>

  <div class="qa-box">
    <h4>3. ¿Qué diferencia técnica existe entre el Almacén D2 y el Almacén D5 en el Nivel 1?</h4>
    <p><strong>Respuesta Modelo:</strong> "El Almacén <strong>D2 (Evaluaciones Físicas)</strong> guarda la línea base o perfil estático de partida del alumno: estatura, biotipo, test biopsicosocial FitCraft y lesiones declaradas. Por el contrario, el Almacén <strong>D5 (Bitácora &amp; Progreso)</strong> es un repositorio transaccional y dinámico que acumula sesión tras sesión: pesos levantados, fatiga RPE del día y fotos a 30 días, permitiendo retroalimentar al Coach IA y emitir la bitácora PDF."</p>
  </div>

  <div class="qa-box">
    <h4>4. ¿Por qué seleccionó la notación Gane &amp; Sarson en lugar de Yourdon &amp; DeMarco?</h4>
    <p><strong>Respuesta Modelo:</strong> "Porque Gane &amp; Sarson es el estándar por excelencia para sistemas de información y bases de datos relacionales. A diferencia de Yourdon (que usa círculos simples), Gane &amp; Sarson emplea rectángulos redondeados con barra superior de identificación para los paquetes de software, y almacenes abiertos con código (D1 a D5), lo que garantiza una trazabilidad directa hacia las tablas relacionales de PostgreSQL."</p>
  </div>

  <div class="qa-box">
    <h4>5. ¿Por qué sus diagramas DFD no tienen líneas cruzadas en diagonal?</h4>
    <p><strong>Respuesta Modelo:</strong> "Porque aplicamos el principio de arquitectura limpia y estructuración en tubería (pipeline). En ingeniería de software, un DFD con cruces caóticos evidencia un mal desacoplamiento de responsabilidades. Al ordenar los procesos en el ciclo de vida natural (Autenticación &rarr; Diagnóstico &rarr; Inferencia &rarr; Cronograma &rarr; Supervisión), los flujos se desplazan de manera ortogonal y ordenada."</p>
  </div>

  <div class="qa-box">
    <h4>6. ¿Una TIR de 236,23% no es sospechosamente alta para un proyecto de inversión?</h4>
    <p><strong>Respuesta Modelo:</strong> "No, profesor, en el sector de software y productos digitales es un comportamiento completamente estándar. A diferencia de industrias manufactureras o constructoras que requieren fábricas, inventario físico e hipotecas millonarias, nuestra inversión inicial fue de apenas <strong>$1.869 USD</strong> (100% capital propio). Al tener costos operativos de servidor marginales ($145/año) y proyectar ingresos por suscripciones escalables, la rentabilidad porcentual sobre el capital inicial invertido es sumamente alta, tal como refleja la TIR."</p>
  </div>

  <div class="qa-box">
    <h4>7. ¿Por qué la muestra fue de solo 10 informantes clave y no una muestra probabilística de 100 personas?</h4>
    <p><strong>Respuesta Modelo:</strong> "Porque en la fase diagnóstica y de pruebas piloto de sistemas expertos tecnológicos, la literatura metodológica (Hernández, Fernández y Baptista) recomienda un muestreo no probabilístico por conveniencia o informantes calificados. Requeríamos la rigurosidad técnica de 5 entrenadores personales certificados y 5 atletas experimentados con criterio cinemático para validar las reglas de inferencia, no respuestas al azar de personas sin experiencia en salas de musculación."</p>
  </div>

  <div class="qa-box">
    <h4>8. ¿Por qué utilizar FastAPI en lugar de un framework tradicional como Django o PHP?</h4>
    <p><strong>Respuesta Modelo:</strong> "Por tres razones de ingeniería: 1) Rendimiento: FastAPI está construido sobre ASGI Starlette y Pydantic, procesando miles de solicitudes asíncronas concurrentes por segundo; 2) Validación automática de tipos de datos en la entrada del prompt; y 3) Integración nativa con Python 3.11, que es el ecosistema estándar para manipulación de modelos de inteligencia artificial y librerías biométricas."</p>
  </div>

  <div class="qa-box">
    <h4>9. ¿Qué ventaja tiene Flutter frente a React Native para esta aplicación?</h4>
    <p><strong>Respuesta Modelo:</strong> "Flutter compila directamente a código binario de máquina (ARM nativo) a través de su propio motor de renderizado Skia/Impeller, sin necesidad del puente JavaScript (bridge) que ralentiza a React Native. Esto fue crítico para lograr 60 fotogramas por segundo fluidos en la animación 3D de los músculos y mantener la interfaz ligera en dispositivos de gama media."</p>
  </div>

  <div class="qa-box">
    <h4>10. ¿Qué ocurre si el usuario entrena en un gimnasio subterráneo de Maracaibo sin señal de internet?</h4>
    <p><strong>Respuesta Modelo:</strong> "El sistema cuenta con persistencia híbrida. Aunque la base de datos principal reside en Supabase Cloud con PostgreSQL, la aplicación móvil sincroniza localmente en SQLite la rutina diaria calculada. El usuario puede registrar sus repeticiones, ver los modelos 3D y completar su entrenamiento 100% offline; en cuanto el dispositivo recupera señal Wi-Fi o datos móviles, la bitácora se sincroniza automáticamente con el servidor."</p>
  </div>

  <div class="qa-box">
    <h4>11. ¿Por qué no utilizar simplemente ChatGPT o WhatsApp con un bot?</h4>
    <p><strong>Respuesta Modelo:</strong> "Porque un chatbot conversacional plano carece de arquitectura de software, no posee un modelo relacional ACID, no puede enlazar modelos anatómicos 3D, no audita cargas con RIR ni permite al entrenador recibir alertas de seguridad en tiempo real. Además, un chatbot genérico es propenso a alucinaciones médicas, mientras que nuestro sistema experto implementa un motor de inferencia determinista previo."</p>
  </div>

  <div class="qa-box">
    <h4>12. ¿Cómo se calculó la tasa de descuento (TMAR) del 12% en el estudio financiero?</h4>
    <p><strong>Respuesta Modelo:</strong> "Se utilizó la tasa de costo de oportunidad de capital recomendada para proyectos tecnológicos en moneda dura (USD), considerando una tasa libre de riesgo de bonos del Tesoro de EE.UU. (aprox. 4,5%) más una prima de riesgo tecnológico y de mercado del 7,5%, totalizando una tasa mínima atractiva de retorno del 12% anual."</p>
  </div>

  <div class="qa-box">
    <h4>13. ¿Qué representa la Relación Beneficio / Costo de 2,45?</h4>
    <p><strong>Respuesta Modelo:</strong> "Indica que a valor presente, por cada dólar ($1,00 USD) invertido en la construcción, despliegue y mantenimiento del software a lo largo del horizonte de evaluación, el sistema genera $2,45 USD en beneficios netos, ratificando una excelente rentabilidad social y económica."</p>
  </div>

  <div class="qa-box">
    <h4>14. ¿Cómo se protegen los datos médicos y biométricos de los usuarios?</h4>
    <p><strong>Respuesta Modelo:</strong> "Mediante el requerimiento RNF-04: las contraseñas se almacenan bajo algoritmo de hashing Bcrypt, la comunicación viaja cifrada con TLS/HTTPS y la base de datos en Supabase aplica políticas RLS (Row Level Security), de modo que ningún alumno puede acceder a los datos de otro usuario ni el entrenador puede ver clientes ajenos a su lista asignada."</p>
  </div>

  <div class="qa-box">
    <h4>15. ¿Cuál es el siguiente paso para escalar este sistema en el futuro?</h4>
    <p><strong>Respuesta Modelo:</strong> "Como se plasmó en las recomendaciones del Capítulo V: 1) Incorporar visión computacional en vivo mediante MediaPipe para conteo automático de repeticiones con la cámara frontal; 2) Desarrollar la aplicación compañera para relojes inteligentes (WearOS / Apple Watch) para captura directa de pulso cardíaco; y 3) Integrar pasarelas de pago automatizadas para suscripciones de gimnasios comerciales."</p>
  </div>

  <!-- BLOQUE 9: CHECKLIST DE BOLSILLO (60 SEGUNDOS ANTES DE ENTRAR) -->
  <div class="page-break"></div>
  <h2 class="section-title">Bloque 9: Checklist de Bolsillo (Últimos 60 Segundos)</h2>
  
  <div class="banner-box" style="border-left: 5px solid #0f4c81;">
    <h3 style="margin-top: 0; color: #0f4c81;">Checklist Mental Rápido de 1 Minuto:</h3>
    <ul style="margin: 0; padding-left: 20px; font-size: 9.5pt; line-height: 1.6;">
      <li><strong>Problema:</strong> 78% de deserción por planes rígidos y falta de guía económica.</li>
      <li><strong>Muestra:</strong> 10 informantes clave (5 entrenadores, 5 atletas) validados por 3 expertos UJGH.</li>
      <li><strong>Aceptación:</strong> 90% a 100% en los 5 ítems del cuestionario diagnóstico (¡Gráficos de torta del 1 al 5!).</li>
      <li><strong>Inversión:</strong> $1.869 USD (100% capital propio). VAN: $19.071,95 USD (12%). TIR: 236,23%. Payback: 9,6 meses.</li>
      <li><strong>DFD Nivel 0 (Fig. 1):</strong> Proceso 0.0 + 3 Entidades (Alumno, Entrenador, Gemini API) + 6 flujos simétricos.</li>
      <li><strong>DFD Nivel 1 (Fig. 2):</strong> 5 Procesos en tubería (1.0 a 5.0) + 5 Almacenes (D1 Usuarios, D2 Diagnóstico, D3 Catálogo, D4 Planes, D5 Bitácora).</li>
      <li><strong>DFD Nivel 2 (Fig. 3):</strong> Subprocesos 3.1 Entrada &rarr; <strong>3.2 Filtrado Clínico Determinista (Escudo Biomecánico)</strong> &rarr; 3.3 Motor Gemini &rarr; 3.4 Renderizado UI.</li>
      <li><strong>Resultados de Campo:</strong> +64% adherencia semanal, 0 lesiones articulares, latencia de 1,84 segundos.</li>
      <li><strong>Tu Frase de Cierre:</strong> <em>"La tecnología más transformadora es la que comprende la vulnerabilidad humana y la convierte en fortaleza"</em>.</li>
    </ul>
  </div>

</body>
</html>
"""

# Guardar HTML completo
full_html = html_head + html_b0_b1 + html_b2 + html_b3_b4 + html_b5 + html_b6 + html_b7_b8_b9
html_file = os.path.join(docs_dir, "GUIA_MAESTRA_DEFENSA_TESIS_Y_DFD_EMMANUEL_GUERRA_UJGH.html")
with open(html_file, "w", encoding="utf-8") as f:
    f.write(full_html)
print(f"HTML generado exitosamente: {html_file}")

# Rutas de salida para el PDF
pdf_desktop = os.path.join(desktop_dir, "GUIA_ESTUDIO_DEFENSA_TESIS_Y_DFD_EMMANUEL_GUERRA_UJGH.pdf")
pdf_downloads = os.path.join(downloads_dir, "GUIA_ESTUDIO_DEFENSA_TESIS_Y_DFD_EMMANUEL_GUERRA_UJGH.pdf")
pdf_docs = os.path.join(docs_dir, "GUIA_ESTUDIO_DEFENSA_TESIS_Y_DFD_EMMANUEL_GUERRA_UJGH.pdf")
pdf_brain = os.path.join(brain_dir, "GUIA_ESTUDIO_DEFENSA_TESIS_Y_DFD_EMMANUEL_GUERRA_UJGH.pdf")

url_file = "file:///" + html_file.replace("\\", "/")

cmd = [
    brave_path,
    "--headless=new",
    "--disable-gpu",
    "--print-to-pdf=" + pdf_desktop,
    "--no-pdf-header-footer",
    url_file
]
print("Compilando PDF con motor Brave Headless...")
subprocess.run(cmd, check=True)

shutil.copy2(pdf_desktop, pdf_downloads)
shutil.copy2(pdf_desktop, pdf_docs)
shutil.copy2(pdf_desktop, pdf_brain)

print(f"PDF generado exitosamente en Desktop: {pdf_desktop} ({os.path.getsize(pdf_desktop)} bytes)")
print(f"PDF copiado exitosamente a Downloads: {pdf_downloads}")
print(f"PDF copiado exitosamente a Brain: {pdf_brain}")
