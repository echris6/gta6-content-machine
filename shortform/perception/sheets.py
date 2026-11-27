"""Timestamped tile sheets, same look as shortform/critic/evidence.py (black label box, yellow Helvetica text, dark sheet
background) but parameterised by tile size. This ffmpeg has no drawtext, so every label is drawn with PIL."""
from PIL import Image, ImageDraw, ImageFont

try:
    FONT = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)
    SMALL = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 15)
except OSError:
    FONT = SMALL = ImageFont.load_default()


def label(img, text, font=FONT, corner="tl", color=(255, 230, 60)):
    d = ImageDraw.Draw(img); x0, y0, x1, y1 = d.textbbox((0, 0), text, font=font)
    w, h = x1 - x0 + 10, y1 - y0 + 8
    ox = 0 if corner in ("tl", "bl") else img.width - w
    oy = 0 if corner in ("tl", "tr") else img.height - h
    d.rectangle([ox, oy, ox + w, oy + h], fill=(0, 0, 0)); d.text((ox + 5, oy + 3 - y0), text, fill=color, font=font)
    return img


def tile(arr, text, font=FONT, boxes=()):
    """arr: HxWx3 uint8 -> labelled PIL tile; boxes: [(x0, y0, x1, y1, rgb)] drawn as 1-2 px outlines (tile coords)."""
    im = Image.fromarray(arr)
    if boxes:
        d = ImageDraw.Draw(im)
        for x0, y0, x1, y1, c in boxes: d.rectangle([x0, y0, x1, y1], outline=c, width=2 if im.width >= 300 else 1)
    return label(im, text, font)


def sheet(tiles, cols, path, bg=(20, 20, 20), gap=0):
    if not tiles: return None
    TW, TH = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    S = Image.new("RGB", (cols * TW + (cols - 1) * gap, rows * TH + (rows - 1) * gap), bg)
    for k, t in enumerate(tiles): S.paste(t, ((k % cols) * (TW + gap), (k // cols) * (TH + gap)))
    S.save(path, optimize=True)
    return path
