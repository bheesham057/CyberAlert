"""Converts cyberalert.ico -> icon.png (Android needs PNG). Run once: python make_icon.py"""
from PIL import Image

im = Image.open("cyberalert.ico")
try:
    im.size = max(im.ico.sizes())      # pick the biggest frame inside the .ico
except Exception:
    pass
im = im.convert("RGBA")
if im.size[0] != im.size[1]:
    side = max(im.size)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(im, ((side - im.size[0]) // 2, (side - im.size[1]) // 2))
    im = canvas
im = im.resize((512, 512), Image.LANCZOS)
im.save("icon.png")
print("icon.png created", im.size)