"""Puts the pictures of one strip (VBAuto_<Name>_01.png ... _08.png) side by side into one sheet, so that a move can
be read frame by frame at a glance.

    python Tools/Run/make_strip_sheet.py <folder with the pictures> <Name> <sheet.png> [columns] [crop: left top right bottom, 0..1]

The crop cuts every picture to the part of the frame the hero is in before the sheet is made (he is small in a
picture of the whole view). Each cell gets its number. Needs Pillow."""
import os
import sys

from PIL import Image, ImageDraw


def main():
    folder, name, out = sys.argv[1], sys.argv[2], sys.argv[3]
    columns = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    crop = [float(v) for v in sys.argv[5:9]] if len(sys.argv) > 8 else [0.0, 0.0, 1.0, 1.0]
    files = sorted(f for f in os.listdir(folder) if f.startswith(f"VBAuto_{name}_") and f.endswith(".png"))
    if not files:
        sys.exit(f"no pictures VBAuto_{name}_*.png in {folder}")
    cells = []
    for f in files:
        picture = Image.open(os.path.join(folder, f)).convert("RGB")
        w, h = picture.size
        cells.append(picture.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h))))
    w, h = cells[0].size
    rows = (len(cells) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * w, rows * h), (0, 0, 0))
    draw = ImageDraw.Draw(sheet)
    for i, cell in enumerate(cells):
        x, y = (i % columns) * w, (i // columns) * h
        sheet.paste(cell, (x, y))
        draw.rectangle((x, y, x + 26, y + 18), fill=(0, 0, 0))
        draw.text((x + 6, y + 3), str(i + 1), fill=(255, 255, 255))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    sheet.save(out)
    print(f"{out}: {len(cells)} pictures, {sheet.size[0]} x {sheet.size[1]}")


if __name__ == "__main__":
    main()
