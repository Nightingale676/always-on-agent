"""Convert the landscape PNG into a 240x280 RGB565 firmware asset."""
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
source = Image.open(ROOT / "assets" / "landscape-original.png").convert("RGB")
image = ImageOps.fit(source, (240, 280), method=Image.Resampling.LANCZOS)
image.save(ROOT / "assets" / "landscape-240x280.png")
pixels = [((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
          for r, g, b in image.getdata()]
rows = ["  " + ", ".join(f"0x{v:04X}" for v in pixels[i:i + 16]) + ","
        for i in range(0, len(pixels), 16)]
(ROOT / "landscape.h").write_text(
    "#pragma once\n#include <Arduino.h>\n"
    "const uint16_t landscape[] PROGMEM = {\n" +
    "\n".join(rows) + "\n};\n", encoding="utf-8")
