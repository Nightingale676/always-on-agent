"""Convert the approved bee artwork into a reusable RGB565 sprite and faces.

Run: python convert_bee.py
Requires Pillow: python -m pip install Pillow
"""
from pathlib import Path
from collections import deque
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
NAMES = ("idle", "blinking", "listening", "thinking", "happy", "sleeping")

def rgb565(pixel):
    r, g, b = pixel
    return ((int(r) >> 3) << 11) | ((int(g) >> 2) << 5) | (int(b) >> 3)

def emit(name, image):
    pixels = [rgb565(pixel) for pixel in image.convert("RGB").getdata()]
    lines = []
    for start in range(0, len(pixels), 16):
        lines.append("  " + ", ".join(f"0x{value:04X}" for value in pixels[start:start + 16]) + ",")
    return f"const uint16_t {name}[] PROGMEM = {{\n" + "\n".join(lines) + "\n};\n"

def background_mask(image):
    """Find the pale backdrop connected to the edges, keeping enclosed wings."""
    width, height = image.size
    pixels = image.load()
    transparent = set()
    pending = deque((x, y) for x in range(width) for y in (0, height - 1))
    pending.extend((x, y) for y in range(height) for x in (0, width - 1))
    while pending:
        x, y = pending.popleft()
        if x < 0 or y < 0 or x >= width or y >= height or (x, y) in transparent:
            continue
        r, g, b = pixels[x, y]
        if not (r >= 230 and g >= 210 and b >= 175 and max(r, g, b) - min(r, g, b) < 90):
            continue
        transparent.add((x, y))
        pending.extend(((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))
    mask = Image.new("1", image.size, 1)
    for position in transparent:
        mask.putpixel(position, 0)
    return mask

def emit_mask(mask):
    width, height = mask.size
    values = []
    for y in range(height):
        for x in range(0, width, 8):
            byte = 0
            for bit in range(8):
                if x + bit < width and mask.getpixel((x + bit, y)):
                    byte |= 0x80 >> bit
            values.append(byte)
    lines = ["  " + ", ".join(f"0x{v:02X}" for v in values[i:i + 16]) + ","
             for i in range(0, len(values), 16)]
    return "const uint8_t beeMask[] PROGMEM = {\n" + "\n".join(lines) + "\n};\n"

def main():
    sheet = Image.open(ASSETS / "approved-bee-sheet.png").convert("RGB")
    if sheet.size != (1536, 1024):
        raise ValueError(f"Unexpected source dimensions: {sheet.size}")
    ASSETS.mkdir(exist_ok=True)
    frames = []
    for index, name in enumerate(NAMES):
        x, y = (index % 3) * 512, (index // 3) * 512
        frame = sheet.crop((x + 85, y + 35, x + 475, y + 460)).resize((112, 112), Image.Resampling.LANCZOS)
        frames.append(frame)
    body = frames[0]
    mask = background_mask(body)
    body.save(ASSETS / "bee-idle.png")
    mask.save(ASSETS / "bee-mask.png")
    preview = Image.new("RGB", (240, 280), (255, 239, 214))
    draw = ImageDraw.Draw(preview)
    garden = Image.new("RGB", (140, 132), (255, 239, 214))
    garden_draw = ImageDraw.Draw(garden)
    garden_draw.rounded_rectangle((25, 119, 114, 126), radius=4, fill=(181, 206, 140))
    preview.paste(garden, (50, 52))
    preview.paste(body, (64, 62), mask.convert("L"))
    draw.text((14, 12), "POCKET", fill=(66, 64, 64))
    draw.text((197, 16), "DEMO", fill=(66, 64, 64))
    draw.text((48, 195), "Hello, human!", fill=(66, 64, 64))
    draw.text((36, 220), "Your ideas, close by.", fill=(66, 64, 64))
    preview.save(ASSETS / "home-preview.png")
    # These crops share the idle body's geometry and replace only the face.
    face_box = (30, 40, 86, 64)
    parts = ['#pragma once\n#include <Arduino.h>\n', emit("beeSprite", body), emit_mask(mask)]
    for name, frame in zip(NAMES[1:], frames[1:]):
        face = frame.crop(face_box)
        face.save(ASSETS / f"bee-face-{name}.png")
        parts.append(emit(f"bee_face_{name}", face))
    (ROOT / "bee_sprite.h").write_text("\n".join(parts), encoding="utf-8")
    assert rgb565((255, 238, 214)) == 0xFF7A

if __name__ == "__main__":
    main()
