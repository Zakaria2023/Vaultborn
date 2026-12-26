"""Puts some pictures of a numbered series (<prefix>0001.png, <prefix>0002.png, ...) side by side into one sheet,
so that a move can be read frame by frame at a glance.

    python Tools/Run/make_series_sheet.py <folder> <prefix> <first> <count> <step> <sheet.jpg> [columns] [cell width] [crop: left top right bottom, 0..1]

    <first> <count> <step>   picture numbers first, first + step, ... (count of them)
    [cell width]             each picture is scaled to this width in the sheet (default 480)
    [crop]                   cuts every picture to that part of the frame first (the hero is small in the whole view)

Every cell carries its picture number and, for a series taken at 30 pictures a second, its time in seconds from the
first picture. The pictures are what the game drew; nothing is retouched. Needs Pillow."""
import os
import sys

from PIL import Image, ImageDraw


def main():
    folder, prefix = sys.argv[1], sys.argv[2]
    first, count, step = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    out = sys.argv[6]
    columns = int(sys.argv[7]) if len(sys.argv) > 7 else 6
    cell_w = int(sys.argv[8]) if len(sys.argv) > 8 else 480
    crop = [float(v) for v in sys.argv[9:13]] if len(sys.argv) > 12 else [0.0, 0.0, 1.0, 1.0]
    cells = []
    for k in range(count):
        number = first + k * step
        path = os.path.join(folder, f"{prefix}{number:04d}.png")
        if not os.path.isfile(path):
            continue
        picture = Image.open(path).convert("RGB")
        w, h = picture.size
        picture = picture.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
        cell_h = round(picture.size[1] * cell_w / picture.size[0])
        cells.append((number, picture.resize((cell_w, cell_h), Image.LANCZOS)))
    if not cells:
        sys.exit(f"no pictures {prefix}{first:04d}.png ... in {folder}")
    w, h = cells[0][1].size
    rows = (len(cells) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * w, rows * h), (0, 0, 0))
    draw = ImageDraw.Draw(sheet)
    for i, (number, cell) in enumerate(cells):
        x, y = (i % columns) * w, (i // columns) * h
        sheet.paste(cell, (x, y))
        label = f"{number}  {(number - 1) / 30.0:.2f} s"
        draw.rectangle((x, y, x + 8 + 6 * len(label), y + 16), fill=(0, 0, 0))
        draw.text((x + 4, y + 2), label, fill=(255, 255, 255))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    sheet.save(out, quality=88)
    print(f"{out}: {len(cells)} pictures, {sheet.size[0]} x {sheet.size[1]}")


if __name__ == "__main__":
    main()
