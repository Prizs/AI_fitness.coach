from PIL import Image
import os

files = ["incline-push-up.gif", "inverted-row.gif", "inverted-row-bent-knees.gif", "march-sit-wall.gif"]
for f in files:
    path = os.path.join(r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\scripts", f)
    im = Image.open(path)
    im.seek(0)
    out_path = os.path.join(r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\scripts", f + ".png")
    im.convert("RGB").save(out_path)
    print(f, "saved to", out_path)
