import urllib.request
import os

urls = [
    ("inverted-row.gif", "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/upper-back/inverted-row.gif"),
    ("inverted-row-bent-knees.gif", "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/upper-back/inverted-row-bent-knees.gif"),
    ("incline-push-up.gif", "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/pectorals/incline-push-up.gif"),
    ("march-sit-wall.gif", "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/glutes/march-sit-wall.gif"),
]

for name, url in urls:
    dest = os.path.join(r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\scripts", name)
    try:
        urllib.request.urlretrieve(url, dest)
        size = os.path.getsize(dest)
        print(f"{name}: downloaded {size} bytes")
    except Exception as e:
        print(f"{name}: error {e}")
