from PIL import Image

for name in ["inverted-row.gif.png", "inverted-row-bent-knees.gif.png", "front-lever-reps.gif.png"]:
    try:
        im = Image.open(f"scripts/{name}")
        red_pixels = []
        w, h = im.size
        for x in range(w):
            for y in range(h):
                r, g, b = im.getpixel((x, y))[:3]
                if r > 150 and g < 80 and b < 80:
                    red_pixels.append((x, y))
        print(name, "red pixels:", len(red_pixels))
        if red_pixels:
            ys = [p[1] for p in red_pixels]
            xs = [p[0] for p in red_pixels]
            print(f"  Y range: {min(ys)} to {max(ys)} / {h}, X range: {min(xs)} to {max(xs)} / {w}")
    except Exception as e:
        print(name, e)
