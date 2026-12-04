# -*- coding: utf-8 -*-
"""
Incrustar diagramas DFD oficiales en el documento de Capitulo IV y preparar la version completa.
"""
import os
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

docs_dir = r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\docs"
src_docx = os.path.join(docs_dir, "CAPITULO_IV_PRODUCTO_EMMANUEL_GUERRA_UJGH.docx")
out_docx = os.path.join(docs_dir, "CAPITULO_IV_EMMANUEL_GUERRA_CON_DFD_OFICIALES.docx")

fig1_path = os.path.join(docs_dir, "figura1_dfd_nivel_0.png")
fig2_path = os.path.join(docs_dir, "figura2_dfd_nivel_1.png")
fig3_path = os.path.join(docs_dir, "figura3_dfd_nivel_2.png")

doc = Document(src_docx)

for i, p in enumerate(doc.paragraphs):
    text = p.text.strip()
    if "Espacio para la incorporación de la ilustración gráfica: Flujo general entre" in text or "Flujo general entre Usuario Alumno" in text:
        p.text = ""
        run = p.add_run()
        run.add_picture(fig1_path, width=Inches(6.2))
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        print(f"Reemplazado placeholder de Figura 1 en parrafo {i}")
    elif "Espacio para la incorporación de la ilustración gráfica: Procesos 1.0" in text or "Procesos 1.0 Autenticación" in text:
        p.text = ""
        run = p.add_run()
        run.add_picture(fig2_path, width=Inches(6.2))
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        print(f"Reemplazado placeholder de Figura 2 en parrafo {i}")
    elif "Espacio para la incorporación de la ilustración gráfica: Subprocesos de captura" in text or "Subprocesos de captura de prompts" in text:
        p.text = ""
        run = p.add_run()
        run.add_picture(fig3_path, width=Inches(6.2))
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        print(f"Reemplazado placeholder de Figura 3 en parrafo {i}")

doc.save(out_docx)
print(f"Guardado exitosamente: {out_docx} ({os.path.getsize(out_docx)} bytes)")
