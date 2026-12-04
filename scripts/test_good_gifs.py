import urllib.request

urls = [
    ("push-up.gif", "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/pectorals/push-up.gif"),
    ("kneeling-push-up-male.gif", "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/pectorals/kneeling-push-up-male.gif"),
    ("decline-push-up.gif", "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/pectorals/decline-push-up.gif"),
    ("inverted-row-v-2.gif", "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/upper-back/inverted-row-v-2.gif"),
    ("bodyweight-standing-row.gif", "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/upper-back/bodyweight-standing-row.gif"),
    ("one-arm-towel-row.gif", "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/upper-back/one-arm-towel-row.gif"),
    ("band-straight-back-stiff-leg-deadlift.gif", "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/glutes/band-straight-back-stiff-leg-deadlift.gif"),
    ("bench-dip-knees-bent.gif", "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/triceps/bench-dip-knees-bent.gif"),
    ("bench-dip-on-floor.gif", "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/triceps/bench-dip-on-floor.gif"),
    ("triceps-dip.gif", "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/triceps/triceps-dip.gif"),
]

for name, url in urls:
    try:
        r = urllib.request.urlopen(url)
        print(f"{name}: HTTP {r.status}, size {len(r.read())}")
    except Exception as e:
        print(f"{name}: error {e}")
