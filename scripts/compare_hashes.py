import hashlib

for name in ["inverted-row.gif", "inverted-row-bent-knees.gif", "lever-standing-calf-raise.gif", "incline-push-up.gif", "march-sit-wall.gif", "front-lever-reps.gif"]:
    path = f"scripts/{name}"
    try:
        data = open(path, "rb").read()
        print(f"{name}: len={len(data)}, md5={hashlib.md5(data).hexdigest()}")
    except Exception as e:
        print(f"{name}: {e}")
