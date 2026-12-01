import os
from PIL import Image

# Get the directory where makeicon.py is stored
script_dir = os.path.dirname(os.path.abspath(__file__))
ico_path = os.path.join(script_dir, "cyberalert.ico")
png_path = os.path.join(script_dir, "icon.png")

print(f"Looking for icon at: {ico_path}")

im = Image.open(ico_path)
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
im.save(png_path)
print("icon.png created successfully at:", png_path, im.size)