import json
import subprocess
import os

DOCS_DIR = r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\docs"
NODE_EXE = r"C:\Users\fredd\.gemini\antigravity\scratch\nodejs22\node-v22.12.0-win-x64\node.exe"
ARCHIFY_MJS = r"C:\Users\fredd\AppData\Local\Programs\antigravity\.agents\skills\archify\bin\archify.mjs"

# 1. DFD NIVEL 0: CONTEXTO
dfd0_data = {
    "schema_version": 1,
    "diagram_type": "dataflow",
    "meta": {
        "title": "DFD Nivel 0 - Diagrama de Contexto",
        "subtitle": "Flujo de datos de entrada/salida entre actores, sistema central y servicios de IA (UJGH)",
        "output": "dfd_nivel_0_archify.html",
        "quality_profile": "showcase",
        "viewBox": [1080, 560]
    },
    "stages": [
        {"label": "1. Actores del Sistema"},
        {"label": "2. Interfaz y Seguridad"},
        {"label": "3. Sistema Central (0.0)"},
        {"label": "4. Persistencia y Nube"}
    ],
    "nodes": [
        {"id": "atleta", "type": "frontend", "label": "Atleta / Usuario", "sublabel": "Flutter Móvil (APK)", "stage": 0, "row": 0},
        {"id": "coach", "type": "frontend", "label": "Entrenador / Staff", "sublabel": "Panel Web Pro", "stage": 0, "row": 1},
        {"id": "admin", "type": "frontend", "label": "Administrador", "sublabel": "Consola de Gestión", "stage": 0, "row": 2},
        
        {"id": "gateway", "type": "security", "label": "Seguridad y RBAC", "sublabel": "JWT & Ficha Médica", "stage": 1, "row": 1, "tag": "shield"},
        
        {"id": "proceso0", "type": "backend", "label": "0.0 AI Fitness Coach", "sublabel": "FastAPI + Motor Biomecánico", "stage": 2, "row": 1, "tag": "hot"},
        
        {"id": "gemini", "type": "cloud", "label": "Google Gemini 1.5", "sublabel": "LLM Inferencia y Visión", "stage": 3, "row": 0},
        {"id": "database", "type": "database", "label": "PostgreSQL & Atlas", "sublabel": "D1-D5 Datos Clínicos y Gifs", "stage": 3, "row": 2}
    ],
    "flows": [
        {"from": "atleta", "to": "gateway", "label": "Petición, Alergias y Consultas", "variant": "emphasis"},
        {"from": "coach", "to": "gateway", "label": "Supervisión de Atletas", "variant": "default"},
        {"from": "admin", "to": "gateway", "label": "Mantenimiento y Logs", "variant": "dashed"},
        
        {"from": "gateway", "to": "proceso0", "label": "Payloads Validados", "variant": "emphasis"},
        
        {"from": "proceso0", "to": "gemini", "label": "Prompt Clínico y Biomecánico", "variant": "emphasis"},
        {"from": "gemini", "to": "proceso0", "label": "Tokens y JSON Estructurado", "variant": "emphasis"},
        
        {"from": "proceso0", "to": "database", "label": "Lectura y Registro de Planes", "variant": "default"},
        {"from": "database", "to": "proceso0", "label": "Historial y Catálogo Curado", "variant": "default"},
        
        {"from": "proceso0", "to": "atleta", "label": "Rutina 100% Aislada y Dieta Diaria", "variant": "emphasis"}
    ],
    "cards": [
        {
            "dot": "emerald",
            "title": "Regla Académica de Nivel 0 (Gane & Sarson)",
            "items": [
                "Un solo proceso central (0.0 AI Fitness Coach).",
                "Entidades externas en extremos sin interacción directa entre sí.",
                "Los flujos son estrictamente sustantivos de datos (no órdenes de control)."
            ]
        }
    ]
}

# 2. DFD NIVEL 1: SUBSISTEMAS GENERALES
dfd1_data = {
    "schema_version": 1,
    "diagram_type": "dataflow",
    "meta": {
        "title": "DFD Nivel 1 - Subsistemas Funcionales",
        "subtitle": "Descomposición del sistema en 5 procesos modulares y almacenes de datos D1 a D5",
        "output": "dfd_nivel_1_archify.html",
        "quality_profile": "showcase",
        "viewBox": [1120, 620]
    },
    "stages": [
        {"label": "Entrada y Perfil"},
        {"label": "Motores de Prescripción"},
        {"label": "Seguridad Articular"},
        {"label": "Almacenes y Salida"}
    ],
    "nodes": [
        {"id": "p1", "type": "backend", "label": "1.0 Gestión de Perfil", "sublabel": "Ficha Biomédica y Alergias", "stage": 0, "row": 0},
        {"id": "p5", "type": "backend", "label": "5.0 Analítica de Progreso", "sublabel": "Evolución y Visión Antropométrica", "stage": 0, "row": 2},
        
        {"id": "p2", "type": "backend", "label": "2.0 Prescripción de Rutinas", "sublabel": "Aislamiento Muscular Estricto", "stage": 1, "row": 0, "tag": "hot"},
        {"id": "p3", "type": "backend", "label": "3.0 Nutrición Personalizada", "sublabel": "Variantes Diarias sin Alérgenos", "stage": 1, "row": 2},
        
        {"id": "p4", "type": "security", "label": "4.0 Control de Lesiones", "sublabel": "Reposo 24-48h y Protocolo Sentado", "stage": 2, "row": 1, "tag": "shield"},
        
        {"id": "d1_d3", "type": "database", "label": "D1 Perfiles · D2 Rutinas · D3 Dietas", "sublabel": "PostgreSQL Relacional", "stage": 3, "row": 0},
        {"id": "d4_d5", "type": "database", "label": "D4 Lesiones · D5 Historial y Citas", "sublabel": "Auditoría Clínica", "stage": 3, "row": 2}
    ],
    "flows": [
        {"from": "p1", "to": "p2", "label": "Nivel, Lesiones y Disponibilidad", "variant": "emphasis"},
        {"from": "p1", "to": "p3", "label": "Exclusiones (Camarones, Lactosa)", "variant": "emphasis"},
        {"from": "p1", "to": "d1_d3", "label": "Actualización Perfil", "variant": "default"},
        
        {"from": "p2", "to": "p4", "label": "Plan Tentativo para Validación", "variant": "emphasis"},
        {"from": "p4", "to": "p2", "label": "Aprobación o Restricción Axial", "variant": "emphasis"},
        
        {"from": "p2", "to": "d1_d3", "label": "Guardado Rutina Lu-Mi-Vi", "variant": "default"},
        {"from": "p3", "to": "d1_d3", "label": "Guardado Menú con Refresco", "variant": "default"},
        
        {"from": "p4", "to": "d4_d5", "label": "Registro Molestia y Tachado", "variant": "default"},
        {"from": "p5", "to": "d4_d5", "label": "Historial de Peso y Grasa", "variant": "default"}
    ],
    "cards": [
        {
            "dot": "indigo",
            "title": "Arquitectura Modular sin Spaghetti",
            "items": [
                "Desacoplamiento total entre Nutrición (3.0) y Entrenamiento (2.0).",
                "El subsistema 4.0 actúa como guardián biomecánico antes de publicar el plan.",
                "Estructura 100% limpia para proyección en diapositivas."
            ]
        }
    ]
}

# 3. DFD NIVEL 2: MOTOR DE PRESCRIPCIÓN 2.0
dfd2_data = {
    "schema_version": 1,
    "diagram_type": "dataflow",
    "meta": {
        "title": "DFD Nivel 2 - Descomposición del Proceso 2.0",
        "subtitle": "Algoritmo de Prescripción Inteligente y Aislamiento Biomecánico Estricto",
        "output": "dfd_nivel_2_archify.html",
        "quality_profile": "showcase",
        "viewBox": [1140, 580]
    },
    "stages": [
        {"label": "Fase 1: Extracción"},
        {"label": "Fase 2: Razonamiento IA"},
        {"label": "Fase 3: Curaduría"},
        {"label": "Fase 4: Entrega"}
    ],
    "nodes": [
        {"id": "sp1", "type": "backend", "label": "2.1 Extracción de Parámetros", "sublabel": "Zona Objetivo, Nivel e Implementos", "stage": 0, "row": 1},
        
        {"id": "sp2", "type": "cloud", "label": "2.2 Inferencia Gemini 1.5", "sublabel": "Generación de Candidatos con Contexto", "stage": 1, "row": 1, "tag": "hot"},
        
        {"id": "sp3", "type": "security", "label": "2.3 Filtro de Aislamiento 100%", "sublabel": "Mapeo de GIFs y Veto Anatómico", "stage": 2, "row": 0, "tag": "shield"},
        {"id": "sp4", "type": "backend", "label": "2.4 Cadencia y Descanso", "sublabel": "Distribución Lu-Mi-Vi (48-72h)", "stage": 2, "row": 2},
        
        {"id": "entrega", "type": "frontend", "label": "Cronograma Final y GIFs", "sublabel": "Rutina Visual Lista en la App", "stage": 3, "row": 1}
    ],
    "flows": [
        {"from": "sp1", "to": "sp2", "label": "Contexto Clínico y Solicitud", "variant": "emphasis"},
        {"from": "sp2", "to": "sp3", "label": "Ejercicios Propuestos", "variant": "emphasis"},
        {"from": "sp3", "to": "sp4", "label": "Ejercicios 100% Validados", "variant": "emphasis"},
        {"from": "sp4", "to": "entrega", "label": "Días Activos e Intermedios Libres", "variant": "emphasis"}
    ],
    "cards": [
        {
            "dot": "emerald",
            "title": "Garantía de Cero Errores",
            "items": [
                "2.3 elimina físicamente cualquier ejercicio ajeno al foco pedido.",
                "2.4 garantiza que una zona única descanse 48-72h entre sesiones.",
                "El flujo es lineal, claro y fácil de defender en 60 segundos."
            ]
        }
    ]
}

# Guardar archivos JSON
p0 = os.path.join(DOCS_DIR, "dfd_nivel_0.dataflow.json")
p1 = os.path.join(DOCS_DIR, "dfd_nivel_1.dataflow.json")
p2 = os.path.join(DOCS_DIR, "dfd_nivel_2.dataflow.json")

with open(p0, "w", encoding="utf-8") as f: json.dump(dfd0_data, f, indent=2, ensure_ascii=False)
with open(p1, "w", encoding="utf-8") as f: json.dump(dfd1_data, f, indent=2, ensure_ascii=False)
with open(p2, "w", encoding="utf-8") as f: json.dump(dfd2_data, f, indent=2, ensure_ascii=False)

print("Archivos JSON de DFD generados.")

# Renderizar con Archify a HTML y exportar a SVG
for name, json_path in [("dfd_nivel_0", p0), ("dfd_nivel_1", p1), ("dfd_nivel_2", p2)]:
    out_html = os.path.join(DOCS_DIR, f"{name}_archify.html")
    out_svg = os.path.join(DOCS_DIR, f"{name}_archify.svg")
    
    # Render HTML
    cmd_html = [NODE_EXE, ARCHIFY_MJS, "render", "dataflow", json_path, out_html]
    res_h = subprocess.run(cmd_html, capture_output=True, text=True, cwd=DOCS_DIR)
    print(f"Render {name} HTML:", res_h.returncode, res_h.stdout.strip() or res_h.stderr.strip())
    
    # Export SVG
    cmd_svg = [NODE_EXE, ARCHIFY_MJS, "export-svg", "dataflow", json_path, out_svg, "--theme", "light"]
    res_s = subprocess.run(cmd_svg, capture_output=True, text=True, cwd=DOCS_DIR)
    print(f"Export {name} SVG:", res_s.returncode, res_s.stdout.strip() or res_s.stderr.strip())

print("Proceso completado.")
