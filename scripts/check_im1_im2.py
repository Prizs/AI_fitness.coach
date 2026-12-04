from PIL import Image

# Let's check the pixels of incline-push-up.gif.png and march-sit-wall.gif.png
im1 = Image.open("scripts/incline-push-up.gif.png")
im2 = Image.open("scripts/march-sit-wall.gif.png")

print("im1 size:", im1.size)
print("im2 size:", im2.size)

# Are they identical?
import hashlib
print("im1 md5:", hashlib.md5(im1.tobytes()).hexdigest())
print("im2 md5:", hashlib.md5(im2.tobytes()).hexdigest())
