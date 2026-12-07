"""Put stills side by side, two to a row, each labelled with its frame. Needs Pillow."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

out, *files = sys.argv[1:]
images = [Image.open(f).convert("RGB") for f in files]
w, h = images[0].size
rows = (len(images) + 1) // 2
sheet = Image.new("RGB", (w * 2 + 10, (h + 10) * rows), (60, 60, 66))
for i, (image, file) in enumerate(zip(images, files)):
    x, y = (i % 2) * (w + 10), (i // 2) * (h + 10)
    sheet.paste(image, (x, y))
    draw = ImageDraw.Draw(sheet)
    draw.rectangle([x, y, x + 56, y + 18], fill=(0, 0, 0))
    draw.text((x + 5, y + 3), Path(file).stem.split("-")[-1], fill=(255, 255, 255))
sheet.save(out)
print("sheet", out)
