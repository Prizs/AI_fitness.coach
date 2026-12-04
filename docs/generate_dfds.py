# -*- coding: utf-8 -*-
"""
Generador de Diagramas DFD Profesionales en Notación Gane & Sarson
Diseñado para Tesis UJGH (Guerra, 2026)
Estilo: Académico / Editorial, Alto Contraste, Cero traslapes, Tipografía nítida
"""

import os

DOCS_DIR = r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\docs"
ARTIFACT_DIR = r"C:\Users\fredd\.gemini\antigravity\brain\bdbbc4c7-22c4-437f-9f41-910bf2625d94"

# -------------------------------------------------------------
# FIGURA 1: DFD NIVEL 0 (Contexto General)
# Dimensiones: 1200 x 620 px
# -------------------------------------------------------------
svg_fig1 = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 620" width="1200" height="620">
  <defs>
    <style>
      .bg-canvas { fill: #ffffff; }
      .grid-line { stroke: #f1f5f9; stroke-width: 1; }
      .entidad-rect { fill: #f8fafc; stroke: #0284c7; stroke-width: 2.5; rx: 6px; }
      .entidad-header { fill: #0284c7; }
      .proceso-rect { fill: #f0fdf4; stroke: #059669; stroke-width: 3; rx: 16px; }
      .proceso-head { fill: #059669; }
      .almacen-rect { fill: #fffbeb; stroke: #d97706; stroke-width: 2.5; }
      .almacen-head { fill: #d97706; }
      .arrow { stroke: #334155; stroke-width: 2.2; fill: none; }
      .arrow-blue { stroke: #0284c7; stroke-width: 2.5; fill: none; }
      .arrow-green { stroke: #059669; stroke-width: 2.5; fill: none; }
      .badge-bg { fill: #ffffff; stroke: #cbd5e1; stroke-width: 1.2; rx: 5px; }
      .badge-bg-blue { fill: #f0f9ff; stroke: #7dd3fc; stroke-width: 1.2; rx: 5px; }
      .badge-bg-green { fill: #f0fdf4; stroke: #86efac; stroke-width: 1.2; rx: 5px; }
      .txt-h1 { font-family: 'Segoe UI', Arial, sans-serif; font-size: 15px; font-weight: 700; fill: #0f172a; text-anchor: middle; }
      .txt-h1-white { font-family: 'Segoe UI', Arial, sans-serif; font-size: 14px; font-weight: 700; fill: #ffffff; text-anchor: middle; }
      .txt-desc { font-family: 'Segoe UI', Arial, sans-serif; font-size: 12.5px; font-weight: 500; fill: #334155; text-anchor: middle; }
      .txt-badge { font-family: 'Segoe UI', Arial, sans-serif; font-size: 12px; font-weight: 600; fill: #0f172a; text-anchor: middle; }
      .txt-num { font-family: 'Segoe UI', Arial, sans-serif; font-size: 14px; font-weight: 800; fill: #ffffff; text-anchor: middle; }
    </style>
    
    <!-- Marcadores de Flechas -->
    <marker id="arr-slate" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#334155"/>
    </marker>
    <marker id="arr-blue" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#0284c7"/>
    </marker>
    <marker id="arr-green" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#059669"/>
    </marker>
    <filter id="shadow" x="-5%" y="-5%" width="110%" height="115%" filterUnits="userSpaceOnUse">
      <feDropShadow dx="1" dy="3" stdDeviation="3" flood-opacity="0.08"/>
    </filter>
  </defs>

  <!-- Fondo Blanco Impecable -->
  <rect width="1200" height="620" class="bg-canvas"/>
  <rect x="15" y="15" width="1170" height="590" fill="none" stroke="#e2e8f0" stroke-width="1.5" rx="10"/>

  <!-- Título Superior Académico -->
  <text x="600" y="48" class="txt-h1" font-size="18" fill="#0f172a">DIAGRAMA DE FLUJO DE DATOS (DFD) NIVEL 0 - CONTEXTO GENERAL</text>
  <text x="600" y="70" class="txt-desc" font-size="13" fill="#64748b">Sistema de Entrenamiento Adaptativo y Nutrición Inteligente (AI Fitness Coach)</text>

  <!-- ==================================================== -->
  <!-- 1. ENTIDAD EXTERNA: USUARIO ALUMNO (Izquierda)      -->
  <!-- ==================================================== -->
  <g filter="url(#shadow)">
    <rect x="50" y="210" width="220" height="170" class="entidad-rect"/>
    <path d="M 50 210 L 270 210 L 270 245 L 50 245 Z" class="entidad-header"/>
    <text x="160" y="233" class="txt-h1-white">USUARIO ALUMNO</text>
    
    <text x="160" y="275" class="txt-desc">• Datos Antropométricos</text>
    <text x="160" y="300" class="txt-desc">• Test Biopsicosocial FitCraft</text>
    <text x="160" y="325" class="txt-desc">• Registro de Fotos de Progreso</text>
    <text x="160" y="350" class="txt-desc">• Feedback de Fatiga y RPE</text>
  </g>

  <!-- ==================================================== -->
  <!-- 2. PROCESO CENTRAL 0.0: SISTEMA AI FITNESS COACH    -->
  <!-- ==================================================== -->
  <g filter="url(#shadow)">
    <rect x="440" y="150" width="320" height="290" class="proceso-rect"/>
    
    <!-- Encabezado del Proceso (Gane & Sarson) -->
    <path d="M 440 166 A 16 16 0 0 1 456 150 L 744 150 A 16 16 0 0 1 760 166 L 760 195 L 440 195 Z" class="proceso-head"/>
    <text x="600" y="180" class="txt-h1-white">0.0 SISTEMA AI FITNESS COACH</text>
    
    <!-- Contenido del Proceso -->
    <text x="600" y="230" class="txt-h1" font-size="16" fill="#047857">NÚCLEO INTEGRAL DE GESTIÓN</text>
    
    <circle cx="475" cy="270" r="4" fill="#059669"/>
    <text x="605" y="275" class="txt-desc" text-anchor="middle">Autenticación Segura y Control JWT</text>
    
    <circle cx="475" cy="305" r="4" fill="#059669"/>
    <text x="605" y="310" class="txt-desc" text-anchor="middle">Evaluación Física y Cálculo de Grasa</text>
    
    <circle cx="475" cy="340" r="4" fill="#059669"/>
    <text x="605" y="345" class="txt-desc" text-anchor="middle">Orquestador de Inferencia Adaptativa</text>
    
    <circle cx="475" cy="375" r="4" fill="#059669"/>
    <text x="605" y="380" class="txt-desc" text-anchor="middle">Planificación Semanal y Nutricional</text>

    <circle cx="475" cy="410" r="4" fill="#059669"/>
    <text x="605" y="415" class="txt-desc" text-anchor="middle">Bitácora, Visión IA y Auditoría</text>
  </g>

  <!-- ==================================================== -->
  <!-- 3. ENTIDAD EXTERNA: ENTRENADOR PERSONAL (Der. Sup.) -->
  <!-- ==================================================== -->
  <g filter="url(#shadow)">
    <rect x="910" y="120" width="230" height="140" class="entidad-rect"/>
    <path d="M 910 120 L 1140 120 L 1140 155 L 910 155 Z" class="entidad-header"/>
    <text x="1025" y="143" class="txt-h1-white">ENTRENADOR PERSONAL</text>
    
    <text x="1025" y="185" class="txt-desc">• Validación y Ajuste de Rutinas</text>
    <text x="1025" y="210" class="txt-desc">• Pautas de Sobrecarga Progresiva</text>
    <text x="1025" y="235" class="txt-desc">• Supervisión Clínica y Técnica</text>
  </g>

  <!-- ==================================================== -->
  <!-- 4. ENTIDAD EXTERNA: AGENTE IA GEMINI (Der. Inf.)    -->
  <!-- ==================================================== -->
  <g filter="url(#shadow)">
    <rect x="910" y="340" width="230" height="150" class="entidad-rect" stroke="#059669"/>
    <path d="M 910 340 L 1140 340 L 1140 375 L 910 375 Z" fill="#059669"/>
    <text x="1025" y="363" class="txt-h1-white">AGENTE INTELIGENTE IA</text>
    
    <text x="1025" y="405" class="txt-desc">• API Google Gemini LLM</text>
    <text x="1025" y="430" class="txt-desc">• Razonamiento Biomecánico</text>
    <text x="1025" y="455" class="txt-desc">• Comparativa de Visión Fisiológica</text>
  </g>

  <!-- ==================================================== -->
  <!-- LÍNEAS DE FLUJO - AMPLIAS, ORTOGONALES, SIN CRUCES   -->
  <!-- ==================================================== -->

  <!-- Flujo 1: Alumno -> Sistema (Entrada Superior) -->
  <path d="M 270 260 L 440 260" class="arrow-blue" marker-end="arr-blue"/>
  <rect x="285" y="238" width="140" height="26" class="badge-bg-blue"/>
  <text x="355" y="256" class="txt-badge" fill="#0369a1">1. Registro, Tests & Fotos</text>

  <!-- Flujo 2: Sistema -> Alumno (Salida Inferior) -->
  <path d="M 440 330 L 270 330" class="arrow-green" marker-end="arr-green"/>
  <rect x="282" y="338" width="146" height="26" class="badge-bg-green"/>
  <text x="355" y="356" class="txt-badge" fill="#047857">2. Rutinas, Dietas & Progreso</text>

  <!-- Flujo 3: Entrenador -> Sistema -->
  <path d="M 910 230 L 840 230 L 840 250 L 760 250" class="arrow" marker-end="arr-slate"/>
  <rect x="785" y="215" width="140" height="26" class="badge-bg"/>
  <text x="855" y="233" class="txt-badge">3. Pautas & Correcciones</text>

  <!-- Flujo 4: Sistema -> Entrenador -->
  <path d="M 760 200 L 850 200 L 850 170 L 910 170" class="arrow" marker-end="arr-slate"/>
  <rect x="785" y="165" width="145" height="26" class="badge-bg"/>
  <text x="857" y="183" class="txt-badge">4. Bitácoras & Alertas</text>

  <!-- Flujo 5: Sistema -> Agente IA -->
  <path d="M 760 370 L 840 370 L 840 400 L 910 400" class="arrow-green" marker-end="arr-green"/>
  <rect x="780" y="385" width="155" height="26" class="badge-bg-green"/>
  <text x="857" y="403" class="txt-badge" fill="#047857">5. Prompt Clínico + Perfil</text>

  <!-- Flujo 6: Agente IA -> Sistema -->
  <path d="M 910 450 L 830 450 L 830 420 L 760 420" class="arrow-green" marker-end="arr-green"/>
  <rect x="778" y="435" width="160" height="26" class="badge-bg-green"/>
  <text x="858" y="453" class="txt-badge" fill="#047857">6. Inferencia JSON & Diagnóstico</text>

  <!-- Leyenda Inferior -->
  <text x="600" y="580" class="txt-desc" font-size="12" fill="#94a3b8">
    Notación Estándar Gane &amp; Sarson / Kendall &amp; Kendall (2020) • Fuente: Guerra (2026)
  </text>
</svg>
"""

# -------------------------------------------------------------
# FIGURA 2: DFD NIVEL 1 (Desglose de Subsistemas)
# Dimensiones: 1300 x 680 px
# -------------------------------------------------------------
svg_fig2 = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1300 680" width="1300" height="680">
  <defs>
    <style>
      .bg-canvas { fill: #ffffff; }
      .proc-card { fill: #f0fdf4; stroke: #059669; stroke-width: 2.2; rx: 12px; }
      .proc-head { fill: #059669; }
      .store-card { fill: #fffbeb; stroke: #d97706; stroke-width: 2.2; rx: 4px; }
      .store-head { fill: #d97706; }
      .arr-pipe { stroke: #0284c7; stroke-width: 2.4; fill: none; }
      .arr-store { stroke: #d97706; stroke-width: 2.2; fill: none; }
      .arr-feed { stroke: #10b981; stroke-width: 2.2; stroke-dasharray: 5,4; fill: none; }
      .badge-pipe { fill: #f0f9ff; stroke: #7dd3fc; stroke-width: 1.2; rx: 5px; }
      .badge-store { fill: #fffbeb; stroke: #fcd34d; stroke-width: 1.2; rx: 5px; }
      .badge-feed { fill: #ecfdf5; stroke: #6ee7b7; stroke-width: 1.2; rx: 5px; }
      .txt-h1 { font-family: 'Segoe UI', Arial, sans-serif; font-size: 15px; font-weight: 700; fill: #0f172a; text-anchor: middle; }
      .txt-h1-white { font-family: 'Segoe UI', Arial, sans-serif; font-size: 13.5px; font-weight: 700; fill: #ffffff; text-anchor: middle; }
      .txt-desc { font-family: 'Segoe UI', Arial, sans-serif; font-size: 12px; font-weight: 500; fill: #334155; text-anchor: middle; }
      .txt-badge { font-family: 'Segoe UI', Arial, sans-serif; font-size: 11.5px; font-weight: 600; fill: #0f172a; text-anchor: middle; }
      .txt-store-id { font-family: 'Segoe UI', Arial, sans-serif; font-size: 13px; font-weight: 800; fill: #ffffff; text-anchor: middle; }
    </style>
    <marker id="arr-p-blue" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#0284c7"/>
    </marker>
    <marker id="arr-p-amber" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#d97706"/>
    </marker>
    <marker id="arr-p-green" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#10b981"/>
    </marker>
    <filter id="shadow2" x="-5%" y="-5%" width="110%" height="115%" filterUnits="userSpaceOnUse">
      <feDropShadow dx="1" dy="3" stdDeviation="3" flood-opacity="0.08"/>
    </filter>
  </defs>

  <rect width="1300" height="680" class="bg-canvas"/>
  <rect x="15" y="15" width="1270" height="650" fill="none" stroke="#e2e8f0" stroke-width="1.5" rx="10"/>

  <!-- Título Superior -->
  <text x="650" y="48" class="txt-h1" font-size="18" fill="#0f172a">DIAGRAMA DE FLUJO DE DATOS (DFD) NIVEL 1 - SUBSISTEMAS PRINCIPALES</text>
  <text x="650" y="70" class="txt-desc" font-size="13" fill="#64748b">Arquitectura Secuencial de Datos: Registro, Evaluación, Inferencia, Cronograma y Supervisión</text>

  <!-- ==================================================== -->
  <!-- FILA DE PROCESOS (1.0 AL 4.0 EN PIPELINE HORIZONTAL) -->
  <!-- ==================================================== -->

  <!-- PROCESO 1.0: Autenticación -->
  <g filter="url(#shadow2)">
    <rect x="40" y="120" width="200" height="115" class="proc-card"/>
    <path d="M 40 132 A 12 12 0 0 1 52 120 L 228 120 A 12 12 0 0 1 240 132 L 240 152 L 40 152 Z" class="proc-head"/>
    <text x="140" y="142" class="txt-h1-white">1.0 AUTENTICACIÓN</text>
    <text x="140" y="177" class="txt-desc" font-weight="bold">Control de Acceso</text>
    <text x="140" y="197" class="txt-desc">• Roles: Alumno/Coach</text>
    <text x="140" y="217" class="txt-desc">• Generación Token JWT</text>
  </g>

  <!-- ALMACEN D1 (Debajo de 1.0) -->
  <g filter="url(#shadow2)">
    <rect x="40" y="280" width="200" height="60" class="store-card"/>
    <rect x="40" y="280" width="45" height="60" class="store-head"/>
    <text x="62" y="316" class="txt-store-id">D1</text>
    <text x="142" y="307" class="txt-h1" font-size="13">Usuarios &amp; Perfiles</text>
    <text x="142" y="327" class="txt-desc" font-size="11">Credenciales, Roles &amp; Tokens</text>
  </g>
  <path d="M 140 235 L 140 280" class="arr-store" marker-end="arr-p-amber"/>

  <!-- PROCESO 2.0: Diagnóstico -->
  <g filter="url(#shadow2)">
    <rect x="350" y="120" width="210" height="115" class="proc-card"/>
    <path d="M 350 132 A 12 12 0 0 1 362 120 L 548 120 A 12 12 0 0 1 560 132 L 560 152 L 350 152 Z" class="proc-head"/>
    <text x="455" y="142" class="txt-h1-white">2.0 DIAGNÓSTICO</text>
    <text x="455" y="177" class="txt-desc" font-weight="bold">Evaluación Biopsicosocial</text>
    <text x="455" y="197" class="txt-desc">• Test FitCraft / Adherencia</text>
    <text x="455" y="217" class="txt-desc">• Antropometría: IMC &amp; % Grasa</text>
  </g>

  <!-- ALMACEN D2 (Debajo de 2.0) -->
  <g filter="url(#shadow2)">
    <rect x="350" y="280" width="210" height="60" class="store-card"/>
    <rect x="350" y="280" width="45" height="60" class="store-head"/>
    <text x="372" y="316" class="txt-store-id">D2</text>
    <text x="455" y="307" class="txt-h1" font-size="13">Evaluaciones Físicas</text>
    <text x="455" y="327" class="txt-desc" font-size="11">Historial Clínico &amp; Medidas</text>
  </g>
  <path d="M 455 235 L 455 280" class="arr-store" marker-end="arr-p-amber"/>

  <!-- Flujo 1.0 -> 2.0 -->
  <path d="M 240 175 L 350 175" class="arr-pipe" marker-end="arr-p-blue"/>
  <rect x="252" y="160" width="85" height="24" class="badge-pipe"/>
  <text x="294" y="176" class="txt-badge" fill="#0284c7">ID Usuario</text>

  <!-- PROCESO 3.0: Coach IA (Centro Destacado) -->
  <g filter="url(#shadow2)">
    <rect x="670" y="115" width="230" height="125" class="proc-card" stroke="#0284c7" stroke-width="3" fill="#f0f9ff"/>
    <path d="M 670 127 A 12 12 0 0 1 682 115 L 888 115 A 12 12 0 0 1 900 127 L 900 148 L 670 148 Z" fill="#0284c7"/>
    <text x="785" y="138" class="txt-h1-white">3.0 COACH IA (MOTOR)</text>
    <text x="785" y="172" class="txt-desc" font-weight="bold" fill="#0369a1">Inferencia Adaptativa</text>
    <text x="785" y="192" class="txt-desc">• Consulta API Gemini LLM</text>
    <text x="785" y="210" class="txt-desc">• Filtro Clínico de Lesiones</text>
    <text x="785" y="228" class="txt-desc" font-size="10.5" fill="#0284c7">(Ver detalle en Nivel 2)</text>
  </g>

  <!-- ALMACEN D3 (Arriba de 3.0) -->
  <g filter="url(#shadow2)">
    <rect x="670" y="370" width="230" height="60" class="store-card"/>
    <rect x="670" y="370" width="45" height="60" class="store-head"/>
    <text x="692" y="406" class="txt-store-id">D3</text>
    <text x="785" y="397" class="txt-h1" font-size="13">Catálogo de Ejercicios</text>
    <text x="785" y="417" class="txt-desc" font-size="11">Biomecánica, Músculos &amp; RIR</text>
  </g>
  <path d="M 785 370 L 785 240" class="arr-store" marker-end="arr-p-amber"/>
  <rect x="720" y="300" width="130" height="24" class="badge-store"/>
  <text x="785" y="316" class="txt-badge" fill="#b45309">Ejercicios Aptos</text>

  <!-- Flujo 2.0 -> 3.0 -->
  <path d="M 560 175 L 670 175" class="arr-pipe" marker-end="arr-p-blue"/>
  <rect x="575" y="160" width="80" height="24" class="badge-pipe"/>
  <text x="615" y="176" class="txt-badge" fill="#0284c7">Métricas</text>

  <!-- PROCESO 4.0: Cronograma & Nutrición -->
  <g filter="url(#shadow2)">
    <rect x="1010" y="120" width="240" height="115" class="proc-card"/>
    <path d="M 1010 132 A 12 12 0 0 1 1022 120 L 1238 120 A 12 12 0 0 1 1250 132 L 1250 152 L 1010 152 Z" class="proc-head"/>
    <text x="1130" y="142" class="txt-h1-white">4.0 CRONOGRAMA &amp; DIETA</text>
    <text x="1130" y="177" class="txt-desc" font-weight="bold">Periodización Semanal</text>
    <text x="1130" y="197" class="txt-desc">• Recuperación Muscular (48-72h)</text>
    <text x="1130" y="217" class="txt-desc">• Cálculo Calórico &amp; Macros</text>
  </g>

  <!-- ALMACEN D4 (Debajo de 4.0) -->
  <g filter="url(#shadow2)">
    <rect x="1010" y="280" width="240" height="60" class="store-card"/>
    <rect x="1010" y="280" width="45" height="60" class="store-head"/>
    <text x="1032" y="316" class="txt-store-id">D4</text>
    <text x="1130" y="307" class="txt-h1" font-size="13">Planes Semanales</text>
    <text x="1130" y="327" class="txt-desc" font-size="11">Rutinas JSON &amp; Menú Nutricional</text>
  </g>
  <path d="M 1130 235 L 1130 280" class="arr-store" marker-end="arr-p-amber"/>

  <!-- Flujo 3.0 -> 4.0 -->
  <path d="M 900 175 L 1010 175" class="arr-pipe" marker-end="arr-p-blue"/>
  <rect x="918" y="160" width="75" height="24" class="badge-pipe"/>
  <text x="955" y="176" class="txt-badge" fill="#0284c7">Plan JSON</text>

  <!-- ==================================================== -->
  <!-- SEGUNDA FILA: PROCESO 5.0 (SUPERVISIÓN & SEGUIMIENTO) -->
  <!-- ==================================================== -->

  <!-- PROCESO 5.0 -->
  <g filter="url(#shadow2)">
    <rect x="350" y="470" width="320" height="120" class="proc-card"/>
    <path d="M 350 482 A 12 12 0 0 1 362 470 L 658 470 A 12 12 0 0 1 670 482 L 670 502 L 350 502 Z" class="proc-head"/>
    <text x="510" y="492" class="txt-h1-white">5.0 SUPERVISIÓN, BITÁCORA &amp; REPORTES</text>
    <text x="510" y="528" class="txt-desc" font-weight="bold">Auditoría y Análisis de Recomposición</text>
    <text x="510" y="550" class="txt-desc">• Comparativa de Fotos (IA Vision 30 Días)</text>
    <text x="510" y="572" class="txt-desc">• Generación de Bitácora Oficial PDF</text>
  </g>

  <!-- ALMACEN D5 (A la derecha de 5.0) -->
  <g filter="url(#shadow2)">
    <rect x="770" y="500" width="240" height="60" class="store-card"/>
    <rect x="770" y="500" width="45" height="60" class="store-head"/>
    <text x="792" y="536" class="txt-store-id">D5</text>
    <text x="892" y="527" class="txt-h1" font-size="13">Bitácora &amp; Progreso</text>
    <text x="892" y="547" class="txt-desc" font-size="11">Historial Cargas, Fotos &amp; RPE</text>
  </g>
  <path d="M 670 530 L 770 530" class="arr-store" marker-end="arr-p-amber"/>
  <rect x="682" y="515" width="75" height="24" class="badge-store"/>
  <text x="720" y="531" class="txt-badge" fill="#b45309">Bitácora</text>

  <!-- LÍNEA DE RETROALIMENTACIÓN (5.0 -> 3.0) -->
  <path d="M 450 470 L 450 440 L 670 210" class="arr-feed" marker-end="arr-p-green"/>
  <rect x="445" y="420" width="165" height="24" class="badge-feed"/>
  <text x="527" y="436" class="txt-badge" fill="#047857">Feedback de Fatiga / Fotos</text>

  <text x="650" y="645" class="txt-desc" font-size="12" fill="#94a3b8">
    Notación Estándar Gane &amp; Sarson / Kendall &amp; Kendall (2020) • Fuente: Guerra (2026)
  </text>
</svg>
"""

# -------------------------------------------------------------
# FIGURA 3: DFD NIVEL 2 (Proceso de Inferencia Coach IA)
# Dimensiones: 1300 x 620 px
# -------------------------------------------------------------
svg_fig3 = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1300 620" width="1300" height="620">
  <defs>
    <style>
      .bg-canvas { fill: #ffffff; }
      .proc-card { fill: #f0fdf4; stroke: #059669; stroke-width: 2.2; rx: 12px; }
      .proc-head { fill: #059669; }
      .store-card { fill: #fffbeb; stroke: #d97706; stroke-width: 2.2; rx: 4px; }
      .store-head { fill: #d97706; }
      .arr-pipe { stroke: #0284c7; stroke-width: 2.5; fill: none; }
      .arr-store { stroke: #d97706; stroke-width: 2.2; fill: none; }
      .badge-pipe { fill: #f0f9ff; stroke: #7dd3fc; stroke-width: 1.2; rx: 5px; }
      .badge-store { fill: #fffbeb; stroke: #fcd34d; stroke-width: 1.2; rx: 5px; }
      .txt-h1 { font-family: 'Segoe UI', Arial, sans-serif; font-size: 15px; font-weight: 700; fill: #0f172a; text-anchor: middle; }
      .txt-h1-white { font-family: 'Segoe UI', Arial, sans-serif; font-size: 13.5px; font-weight: 700; fill: #ffffff; text-anchor: middle; }
      .txt-desc { font-family: 'Segoe UI', Arial, sans-serif; font-size: 12px; font-weight: 500; fill: #334155; text-anchor: middle; }
      .txt-badge { font-family: 'Segoe UI', Arial, sans-serif; font-size: 11.5px; font-weight: 600; fill: #0f172a; text-anchor: middle; }
      .txt-store-id { font-family: 'Segoe UI', Arial, sans-serif; font-size: 13px; font-weight: 800; fill: #ffffff; text-anchor: middle; }
    </style>
    <marker id="arr-p2-blue" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#0284c7"/>
    </marker>
    <marker id="arr-p2-amber" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#d97706"/>
    </marker>
    <filter id="shadow3" x="-5%" y="-5%" width="110%" height="115%" filterUnits="userSpaceOnUse">
      <feDropShadow dx="1" dy="3" stdDeviation="3" flood-opacity="0.08"/>
    </filter>
  </defs>

  <rect width="1300" height="620" class="bg-canvas"/>
  <rect x="15" y="15" width="1270" height="590" fill="none" stroke="#e2e8f0" stroke-width="1.5" rx="10"/>

  <!-- Título Superior -->
  <text x="650" y="48" class="txt-h1" font-size="18" fill="#0f172a">DIAGRAMA DE FLUJO DE DATOS (DFD) NIVEL 2 - MOTOR DE INFERENCIA COACH IA</text>
  <text x="650" y="70" class="txt-desc" font-size="13" fill="#64748b">Desglose del Proceso 3.0: Pipeline Algorítmico de Seguridad, Inferencia Gemini y Renderizado</text>

  <!-- ==================================================== -->
  <!-- PIPELINE 4 SUBPROCESOS (3.1 -> 3.2 -> 3.3 -> 3.4)    -->
  <!-- ==================================================== -->

  <!-- SUBPROCESO 3.1: Captura & Preprocesamiento -->
  <g filter="url(#shadow3)">
    <rect x="40" y="220" width="240" height="135" class="proc-card"/>
    <path d="M 40 232 A 12 12 0 0 1 52 220 L 268 220 A 12 12 0 0 1 280 232 L 280 252 L 40 252 Z" class="proc-head"/>
    <text x="160" y="242" class="txt-h1-white">3.1 CAPTURA &amp; NORMALIZACIÓN</text>
    <text x="160" y="278" class="txt-desc" font-weight="bold">Preprocesamiento de Entrada</text>
    <text x="160" y="300" class="txt-desc">• Transcripción de Audio / STT</text>
    <text x="160" y="322" class="txt-desc">• Extracción de Intención del Alumno</text>
    <text x="160" y="342" class="txt-desc">• Registro de Fatiga / Estado de Ánimo</text>
  </g>

  <!-- SUBPROCESO 3.2: Filtrado Clínico y Equipamiento -->
  <g filter="url(#shadow3)">
    <rect x="360" y="220" width="250" height="135" class="proc-card"/>
    <path d="M 360 232 A 12 12 0 0 1 372 220 L 598 220 A 12 12 0 0 1 610 232 L 610 252 L 360 252 Z" class="proc-head"/>
    <text x="485" y="242" class="txt-h1-white">3.2 FILTRADO CLÍNICO DE SEGURIDAD</text>
    <text x="485" y="278" class="txt-desc" font-weight="bold">Validación Biomecánica</text>
    <text x="485" y="300" class="txt-desc">• Descarte de Ejercicios por Lesiones</text>
    <text x="485" y="322" class="txt-desc">• Chequeo de Equipamiento (Casa vs Gym)</text>
    <text x="485" y="342" class="txt-desc">• Generación de Pool Seguro de Ejercicios</text>
  </g>

  <!-- ALMACENES ASOCIADOS A 3.2 (Arriba) -->
  <!-- D2: Historial Clínico -->
  <g filter="url(#shadow3)">
    <rect x="310" y="95" width="160" height="55" class="store-card"/>
    <rect x="310" y="95" width="40" height="55" class="store-head"/>
    <text x="330" y="130" class="txt-store-id">D2</text>
    <text x="410" y="120" class="txt-h1" font-size="12">Historial &amp; Lesiones</text>
    <text x="410" y="138" class="txt-desc" font-size="10.5">Patologías Activas</text>
  </g>
  <path d="M 390 150 L 390 220" class="arr-store" marker-end="arr-p2-amber"/>

  <!-- D3: Catálogo Biomecánico -->
  <g filter="url(#shadow3)">
    <rect x="495" y="95" width="160" height="55" class="store-card"/>
    <rect x="495" y="95" width="40" height="55" class="store-head"/>
    <text x="515" y="130" class="txt-store-id">D3</text>
    <text x="595" y="120" class="txt-h1" font-size="12">Catálogo Ejercicios</text>
    <text x="595" y="138" class="txt-desc" font-size="10.5">Contraindicaciones</text>
  </g>
  <path d="M 575 150 L 575 220" class="arr-store" marker-end="arr-p2-amber"/>

  <!-- Flujo 3.1 -> 3.2 -->
  <path d="M 280 287 L 360 287" class="arr-pipe" marker-end="arr-p2-blue"/>
  <rect x="290" y="272" width="60" height="24" class="badge-pipe"/>
  <text x="320" y="288" class="txt-badge" fill="#0284c7">Prompt</text>

  <!-- SUBPROCESO 3.3: Inferencia Gemini & Sobrecarga -->
  <g filter="url(#shadow3)">
    <rect x="690" y="220" width="250" height="135" class="proc-card" stroke="#0284c7" stroke-width="3" fill="#f0f9ff"/>
    <path d="M 690 232 A 12 12 0 0 1 702 220 L 928 220 A 12 12 0 0 1 940 232 L 940 252 L 690 252 Z" fill="#0284c7"/>
    <text x="815" y="242" class="txt-h1-white">3.3 MOTOR GEMINI &amp; RPE</text>
    <text x="815" y="278" class="txt-desc" font-weight="bold" fill="#0369a1">Sobrecarga Progresiva</text>
    <text x="815" y="300" class="txt-desc">• Consulta LLM con Contexto Seguro</text>
    <text x="815" y="322" class="txt-desc">• Cálculo de Series, Reps Efectivas &amp; RIR</text>
    <text x="815" y="342" class="txt-desc">• Asignación de Tiempos de Descanso</text>
  </g>

  <!-- ALMACEN D5 (Abajo de 3.3) -->
  <g filter="url(#shadow3)">
    <rect x="720" y="430" width="190" height="55" class="store-card"/>
    <rect x="720" y="430" width="40" height="55" class="store-head"/>
    <text x="740" y="465" class="txt-store-id">D5</text>
    <text x="825" y="455" class="txt-h1" font-size="12">Historial de Cargas</text>
    <text x="825" y="473" class="txt-desc" font-size="10.5">Récords &amp; RPE Previo</text>
  </g>
  <path d="M 815 430 L 815 355" class="arr-store" marker-end="arr-p2-amber"/>

  <!-- Flujo 3.2 -> 3.3 -->
  <path d="M 610 287 L 690 287" class="arr-pipe" marker-end="arr-p2-blue"/>
  <rect x="620" y="272" width="60" height="24" class="badge-pipe"/>
  <text x="650" y="288" class="txt-badge" fill="#0284c7">Pool Seguro</text>

  <!-- SUBPROCESO 3.4: Estructuración JSON y Renderizado UI -->
  <g filter="url(#shadow3)">
    <rect x="1020" y="220" width="240" height="135" class="proc-card"/>
    <path d="M 1020 232 A 12 12 0 0 1 1032 220 L 1248 220 A 12 12 0 0 1 1260 232 L 1260 252 L 1020 252 Z" class="proc-head"/>
    <text x="1140" y="242" class="txt-h1-white">3.4 ESTRUCTURACIÓN &amp; UI</text>
    <text x="1140" y="278" class="txt-desc" font-weight="bold">Persistencia y Visualización</text>
    <text x="1140" y="300" class="txt-desc">• Validación de Esquema JSON Estricto</text>
    <text x="1140" y="322" class="txt-desc">• Vinculación de Modelos Anatómicos 3D</text>
    <text x="1140" y="342" class="txt-desc">• Renderizado de Tarjetas Móviles</text>
  </g>

  <!-- ALMACEN D4 (Abajo de 3.4) -->
  <g filter="url(#shadow3)">
    <rect x="1045" y="430" width="190" height="55" class="store-card"/>
    <rect x="1045" y="430" width="40" height="55" class="store-head"/>
    <text x="1065" y="465" class="txt-store-id">D4</text>
    <text x="1150" y="455" class="txt-h1" font-size="12">Planes Semanales</text>
    <text x="1150" y="473" class="txt-desc" font-size="10.5">Rutina Persistida en BD</text>
  </g>
  <path d="M 1140 355 L 1140 430" class="arr-store" marker-end="arr-p2-amber"/>

  <!-- Flujo 3.3 -> 3.4 -->
  <path d="M 940 287 L 1020 287" class="arr-pipe" marker-end="arr-p2-blue"/>
  <rect x="948" y="272" width="65" height="24" class="badge-pipe"/>
  <text x="980" y="288" class="txt-badge" fill="#0284c7">JSON Base</text>

  <text x="650" y="580" class="txt-desc" font-size="12" fill="#94a3b8">
    Notación Estándar Gane &amp; Sarson / Kendall &amp; Kendall (2020) • Fuente: Guerra (2026)
  </text>
</svg>
"""

# Guardar en docs/ y artifact_dir
files = [
    ("figura1_dfd_nivel_0.svg", svg_fig1),
    ("figura2_dfd_nivel_1.svg", svg_fig2),
    ("figura3_dfd_nivel_2.svg", svg_fig3)
]

for fname, content in files:
    p_docs = os.path.join(DOCS_DIR, fname)
    p_art = os.path.join(ARTIFACT_DIR, fname)
    with open(p_docs, "w", encoding="utf-8") as f:
        f.write(content)
    with open(p_art, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Generado con exito: {fname}")

