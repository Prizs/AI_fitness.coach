# -*- coding: utf-8 -*-
"""
Incrustar DFDs de alta resolucion en el documento enviado por el usuario
(media_1794425362445_4bda2e28.docx)
"""
import os
import docx
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

user_docx = r"C:\Users\fredd\.gemini\antigravity\brain\bdbbc4c7-22c4-437f-9f41-910bf2625d94\.user_uploaded\media_1794425362445_4bda2e28.docx"
docs_dir = r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\docs"
art_dir = r"C:\Users\fredd\.gemini\antigravity\brain\bdbbc4c7-22c4-437f-9f41-910bf2625d94"

out_docs = os.path.join(docs_dir, "TESIS_OFICIAL_EMMANUEL_GUERRA_CON_DFD_UJGH_2026.docx")
out_art = os.path.join(art_dir, "TESIS_OFICIAL_EMMANUEL_GUERRA_CON_DFD_UJGH_2026.docx")

fig1 = os.path.join(docs_dir, "figura1_dfd_nivel_0.png")
fig2 = os.path.join(docs_dir, "figura2_dfd_nivel_1.png")
fig3 = os.path.join(docs_dir, "figura3_dfd_nivel_2.png")

doc = Document(user_docx)

for i, p in enumerate(doc.paragraphs):
    t = p.text.strip()
    if "Espacio para la incorporación de la ilustración gráfica: Flujo general entre" in t or "Flujo general entre Usuario Alumno" in t:
        p.text = ""
        run = p.add_run()
        run.add_picture(fig1, width=Inches(6.3))
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        print(f"-> Incrustada Figura 1 (Nivel 0) en parrafo {i}")
    elif "Espacio para la incorporación de la ilustración gráfica: Procesos 1.0" in t or "Procesos 1.0 Autenticación" in t:
        p.text = ""
        run = p.add_run()
        run.add_picture(fig2, width=Inches(6.3))
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        print(f"-> Incrustada Figura 2 (Nivel 1) en parrafo {i}")
    elif "Espacio para la incorporación de la ilustración gráfica: Subprocesos de captura" in t or "Subprocesos de captura de prompts" in t:
        p.text = ""
        run = p.add_run()
        run.add_picture(fig3, width=Inches(6.3))
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        print(f"-> Incrustada Figura 3 (Nivel 2) en parrafo {i}")

doc.save(out_docs)
doc.save(out_art)

print(f"Guardado exitosamente en docs: {out_docs} ({os.path.getsize(out_docs)} bytes)")
print(f"Guardado exitosamente en artifacts: {out_art} ({os.path.getsize(out_art)} bytes)")
