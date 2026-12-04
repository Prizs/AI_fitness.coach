import urllib.request
import os

urls = [
    ("front-lever-reps.gif", "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/upper-back/front-lever-reps.gif"),
    ("standing-calf-raise.gif", "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/calves/standing-calf-raise.gif"),
    ("lever-standing-calf-raise.gif", "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/calves/lever-standing-calf-raise.gif"),
]

for name, url in urls:
    dest = os.path.join(r"C:\AI_FITNESS_COACH_PROYECTO_COMPLETO\scripts", name)
    try:
        urllib.request.urlretrieve(url, dest)
        size = os.path.getsize(dest)
        print(f"{name}: downloaded {size} bytes")
    except Exception as e:
        print(f"{name}: error {e}")
