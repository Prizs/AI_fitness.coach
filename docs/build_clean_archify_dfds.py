import json
import subprocess
import os

DOCS_DIR = r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\docs"
NODE_EXE = r"C:\Users\fredd\.gemini\antigravity\scratch\nodejs22\node-v22.12.0-win-x64\node.exe"
ARCHIFY_MJS = r"C:\Users\fredd\AppData\Local\Programs\antigravity\.agents\skills\archify\bin\archify.mjs"

# 1. DFD NIVEL 0: CONTEXTO LIMPIO (Izquierda a Derecha, sin términos de seguridad)
dfd0 = {
    "schema_version": 1,
    "diagram_type": "architecture",
    "meta": {
        "title": "DFD Nivel 0 - Diagrama de Contexto (AI Fitness Coach)",
        "output": "dfd_nivel_0_clean.html",
        "quality_profile": "standard"
    },
    "components": [
        {"id": "atleta", "type": "external", "label": "Atleta / Usuario", "sublabel": "Aplicación Móvil", "pos": [60, 160], "size": [150, 65]},
        {"id": "coach", "type": "external", "label": "Entrenador", "sublabel": "Panel Web", "pos": [60, 280], "size": [150, 65]},
        {"id": "admin", "type": "external", "label": "Administrador", "sublabel": "Gestión del Sistema", "pos": [60, 400], "size": [150, 65]},

        {"id": "sistema", "type": "backend", "label": "0.0 AI Fitness Coach", "sublabel": "Sistema Central Inteligente", "pos": [450, 275], "size": [190, 80], "tag": "Proceso Central"},

        {"id": "gemini", "type": "cloud", "label": "Google Gemini 3.5", "sublabel": "Motor de Inteligencia Artificial", "pos": [810, 180], "size": [170, 70]},
        {"id": "database", "type": "database", "label": "Base de Datos", "sublabel": "Almacenamiento PostgreSQL", "pos": [810, 370], "size": [170, 70]}
    ],
    "boundaries": [
        {"kind": "region", "label": "Entidades Externas (Usuarios)", "wraps": ["atleta", "coach", "admin"]},
        {"kind": "region", "label": "Núcleo del Sistema", "wraps": ["sistema"]},
        {"kind": "security-group", "label": "Servicios de Inteligencia y Datos", "wraps": ["gemini", "database"]}
    ],
    "connections": [
        {"id": "c1", "from": "atleta", "to": "sistema", "label": "Datos del Usuario y Solicitudes", "variant": "emphasis"},
        {"id": "c2", "from": "coach", "to": "sistema", "label": "Supervisión de Rutinas", "variant": "default"},
        {"id": "c3", "from": "admin", "to": "sistema", "label": "Ajustes del Sistema", "variant": "dashed"},
        {"id": "c4", "from": "sistema", "to": "gemini", "label": "Solicitud de Análisis", "variant": "emphasis", "fromSide": "right", "toSide": "left"},
        {"id": "c5", "from": "gemini", "to": "sistema", "label": "Respuesta Inteligente", "variant": "emphasis", "fromSide": "bottom", "toSide": "top"},
        {"id": "c6", "from": "sistema", "to": "database", "label": "Consulta y Guardado", "variant": "default", "fromSide": "right", "toSide": "left"},
        {"id": "c7", "from": "sistema", "to": "atleta", "label": "Rutina y Plan Nutricional", "variant": "emphasis", "fromSide": "top", "toSide": "top", "via": [[545, 110], [135, 110]]}
    ],
    "cards": [
        {"dot": "emerald", "title": "Lectura Visual (Izquierda a Derecha)", "items": [
            "A la izquierda: Los usuarios que interactúan con el sistema.",
            "En el centro: El Proceso 0.0 que coordina todas las funciones.",
            "A la derecha: La Inteligencia Artificial Gemini 3.5 y la Base de Datos."
        ]}
    ]
}

# 2. DFD NIVEL 1: SUBSISTEMAS DEL SISTEMA (Limpio y Descriptivo)
dfd1 = {
    "schema_version": 1,
    "diagram_type": "architecture",
    "meta": {
        "title": "DFD Nivel 1 - Subsistemas del Sistema (AI Fitness Coach)",
        "output": "dfd_nivel_1_clean.html",
        "quality_profile": "standard"
    },
    "components": [
        {"id": "p1", "type": "backend", "label": "1.0 Gestión de Perfil", "sublabel": "Datos del Usuario y Alergias", "pos": [60, 160], "size": [170, 70]},
        {"id": "p5", "type": "backend", "label": "5.0 Control de Progreso", "sublabel": "Registro de Peso y Fotos", "pos": [60, 380], "size": [170, 70]},

        {"id": "p2", "type": "backend", "label": "2.0 Motor de Entrenamiento", "sublabel": "Prescripción de Ejercicios", "pos": [370, 160], "size": [180, 75], "tag": "Entrenamiento"},
        {"id": "p3", "type": "backend", "label": "3.0 Plan Nutricional", "sublabel": "Alimentación sin Alérgenos", "pos": [370, 380], "size": [180, 75], "tag": "Nutrición"},

        {"id": "p4", "type": "backend", "label": "4.0 Control de Descanso", "sublabel": "Recuperación y Molestias", "pos": [660, 270], "size": [170, 70], "tag": "Descanso"},

        {"id": "d1_d3", "type": "database", "label": "D1, D2, D3", "sublabel": "Perfiles, Rutinas y Dietas", "pos": [900, 160], "size": [150, 70]},
        {"id": "d4_d5", "type": "database", "label": "D4, D5", "sublabel": "Historial de Salud y Citas", "pos": [900, 380], "size": [150, 70]}
    ],
    "boundaries": [
        {"kind": "region", "label": "Entrada y Seguimiento", "wraps": ["p1", "p5"]},
        {"kind": "region", "label": "Módulos de Prescripción Inteligente", "wraps": ["p2", "p3", "p4"]},
        {"kind": "security-group", "label": "Almacenamiento de Información (D1 a D5)", "wraps": ["d1_d3", "d4_d5"]}
    ],
    "connections": [
        {"id": "f1", "from": "p1", "to": "p2", "label": "Datos Físicos", "variant": "emphasis"},
        {"id": "f2", "from": "p1", "to": "p3", "label": "Alergias", "variant": "emphasis"},
        {"id": "f3", "from": "p2", "to": "p4", "label": "Rutina", "variant": "emphasis"},
        {"id": "f4", "from": "p4", "to": "d4_d5", "label": "Registro Reposo", "variant": "default"},
        {"id": "f5", "from": "p2", "to": "d1_d3", "label": "Guardar Plan", "variant": "default"},
        {"id": "f6", "from": "p3", "to": "d4_d5", "label": "Guardar Menú", "variant": "default"},
        {"id": "f7", "from": "p5", "to": "p1", "label": "Avance de Peso", "variant": "default"}
    ],
    "cards": [
        {"dot": "emerald", "title": "Organización en 3 Columnas", "items": [
            "Columna 1: Entrada de datos del usuario y fotos de avance.",
            "Columna 2: Módulos de Entrenamiento (2.0), Nutrición (3.0) y Descanso (4.0).",
            "Columna 3: Almacenes de datos donde todo queda guardado."
        ]}
    ]
}

# 3. DFD NIVEL 2: MOTOR DE PRESCRIPCIÓN 2.0 (Gemini 3.5 y Secuencia Clara)
dfd2 = {
    "schema_version": 1,
    "diagram_type": "architecture",
    "meta": {
        "title": "DFD Nivel 2 - Descomposición del Proceso 2.0",
        "output": "dfd_nivel_2_clean.html",
        "quality_profile": "standard"
    },
    "components": [
        {"id": "sp1", "type": "backend", "label": "2.1 Extracción", "sublabel": "Normalización de Variables", "pos": [50, 240], "size": [170, 70]},
        {"id": "sp2", "type": "cloud", "label": "2.2 Inferencia Gemini", "sublabel": "Google Gemini 3.5 (LLM)", "pos": [310, 240], "size": [180, 70], "tag": "Inferencia"},
        {"id": "sp3", "type": "backend", "label": "2.3 Filtro Biomecánico", "sublabel": "Aislamiento 100% y GIFs", "pos": [580, 240], "size": [180, 70], "tag": "Curaduría"},
        {"id": "sp4", "type": "backend", "label": "2.4 Supercompensación", "sublabel": "Cadencia Lu-Mi-Vi (48-72h)", "pos": [840, 240], "size": [180, 70], "tag": "Recuperación"}
    ],
    "boundaries": [
        {"kind": "region", "label": "Pipeline de Prescripción Adaptativa 2.0 (Ingeniería de Software)", "wraps": ["sp1", "sp2", "sp3", "sp4"]}
    ],
    "connections": [
        {"id": "step1", "from": "sp1", "to": "sp2", "label": "Prompt Estructurado", "variant": "emphasis"},
        {"id": "step2", "from": "sp2", "to": "sp3", "label": "Candidatos JSON", "variant": "emphasis"},
        {"id": "step3", "from": "sp3", "to": "sp4", "label": "Ejercicios Curados", "variant": "emphasis"},
        {"id": "step4", "from": "sp4", "to": "sp1", "label": "Ajuste de Descanso", "variant": "dashed", "fromSide": "bottom", "toSide": "bottom", "via": [[930, 360], [135, 360]]}
    ],
    "cards": [
        {"dot": "emerald", "title": "Lógica Algorítmica de Calidad (Ingeniería UJGH)", "items": [
            "2.1 vectoriza la petición del atleta (foco muscular, nivel e implementos).",
            "2.2 realiza la inferencia adaptativa con Google Gemini 3.5.",
            "2.3 aplica el Filtro Biomecánico: purga grupos ajenos y valida el GIF 1:1.",
            "2.4 distribuye los 3 días de entrenamiento asegurando 48 a 72h de supercompensación."
        ]}
    ]
}

# Guardar archivos JSON
p0 = os.path.join(DOCS_DIR, "dfd_nivel_0_clean.architecture.json")
p1 = os.path.join(DOCS_DIR, "dfd_nivel_1_clean.architecture.json")
p2 = os.path.join(DOCS_DIR, "dfd_nivel_2_clean.architecture.json")

with open(p0, "w", encoding="utf-8") as f: json.dump(dfd0, f, indent=2, ensure_ascii=False)
with open(p1, "w", encoding="utf-8") as f: json.dump(dfd1, f, indent=2, ensure_ascii=False)
with open(p2, "w", encoding="utf-8") as f: json.dump(dfd2, f, indent=2, ensure_ascii=False)

print("Archivos JSON actualizados con Gemini 3.5 y sin términos de seguridad.")

# Renderizar HTML y exportar SVG
for name, json_path in [("dfd_nivel_0_clean", p0), ("dfd_nivel_1_clean", p1), ("dfd_nivel_2_clean", p2)]:
    out_html = os.path.join(DOCS_DIR, f"{name}.html")
    out_svg = os.path.join(DOCS_DIR, f"{name}.svg")
    
    cmd_h = [NODE_EXE, ARCHIFY_MJS, "render", "architecture", json_path, out_html]
    res_h = subprocess.run(cmd_h, capture_output=True, text=True, cwd=DOCS_DIR)
    print(f"Render {name} HTML:", res_h.returncode)
    
    cmd_s = [NODE_EXE, ARCHIFY_MJS, "export-svg", "architecture", json_path, out_svg, "--theme", "light"]
    res_s = subprocess.run(cmd_s, capture_output=True, text=True, cwd=DOCS_DIR)
    print(f"Export {name} SVG:", res_s.returncode)

print("Proceso finalizado con éxito.")
