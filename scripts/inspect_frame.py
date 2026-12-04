from PIL import Image

im = Image.open("scripts/test_kneeling_pushup_frame0.png")
# Check if man is doing kneeling push up
print("Size:", im.size)
# Count pixels
pixels = list(im.getdata())
print("Total pixels:", len(pixels))
