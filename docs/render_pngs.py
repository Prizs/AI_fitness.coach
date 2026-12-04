import subprocess, os, shutil

brave = r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"
docs = r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\docs"
art = r"C:\Users\fredd\.gemini\antigravity\brain\bdbbc4c7-22c4-437f-9f41-910bf2625d94"

tasks = [
    ("figura1_dfd_nivel_0", 1200, 620),
    ("figura2_dfd_nivel_1", 1300, 680),
    ("figura3_dfd_nivel_2", 1300, 620),
]

for name, w, h in tasks:
    svg_path = f"file:///{docs.replace(os.sep, '/')}/{name}.svg"
    png_path = os.path.join(docs, f"{name}.png")
    cmd = [
        brave,
        "--headless=new",
        "--disable-gpu",
        f"--screenshot={png_path}",
        f"--window-size={w},{h}",
        svg_path
    ]
    subprocess.run(cmd, check=True)
    art_png = os.path.join(art, f"{name}.png")
    shutil.copy2(png_path, art_png)
    print(f"Generado con exito: {png_path} ({os.path.getsize(png_path)} bytes)")

print("Todos los PNGs han sido generados e indexados correctamente.")
