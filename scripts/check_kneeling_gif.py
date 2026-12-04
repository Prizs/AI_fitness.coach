import urllib.request
from PIL import Image

url = "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/pectorals/kneeling-push-up-male.gif"
try:
    urllib.request.urlretrieve(url, "scripts/test_kneeling_pushup.gif")
    im = Image.open("scripts/test_kneeling_pushup.gif")
    print("Format:", im.format, "Size:", im.size, "Frames:", getattr(im, "n_frames", 1))
    im.seek(0)
    im.save("scripts/test_kneeling_pushup_frame0.png")
    print("Saved frame 0 successfully")
except Exception as e:
    print("Error:", e)
