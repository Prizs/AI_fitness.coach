from PIL import Image

im = Image.open("scripts/incline-push-up.gif.png")
# Find red or reddish pixels
red_pixels = []
w, h = im.size
for x in range(w):
    for y in range(h):
        r, g, b = im.getpixel((x, y))[:3]
        if r > 150 and g < 80 and b < 80:
            red_pixels.append((x, y))

print("Total red pixels:", len(red_pixels))
if red_pixels:
    ys = [p[1] for p in red_pixels]
    xs = [p[0] for p in red_pixels]
    print(f"Y range of red: {min(ys)} to {max(ys)} (out of height {h})")
    print(f"X range of red: {min(xs)} to {max(xs)} (out of width {w})")
