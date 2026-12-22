"""A photograph for a seeded instrument.

Each catalog instrument gets one picture. Institutes reuse it for that instrument.
"""

from __future__ import annotations

import io


def instrument_png(title: str) -> bytes:
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (640, 400), "#E7F1FB")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((18, 18, 622, 382), radius=28, outline="#6E8AAB", width=3, fill="#EDF4FC")
    shift = sum(title.encode("utf-8")) % 80
    draw.rounded_rectangle((48, 88, 300 + shift, 300), radius=18, fill="#143661")
    draw.rounded_rectangle((70, 112, 210, 190), radius=8, fill="#E7F1FB")
    draw.ellipse((380, 120, 560, 300), outline="#FE7917", width=10)
    draw.rectangle((430, 292, 510, 330), fill="#04275C")
    font, small = _fonts()
    draw.text((40, 36), title[:42], fill="#04275C", font=font)
    draw.text((40, 340), "Instrument photograph", fill="#3D5C84", font=small)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _fonts():
    from PIL import ImageFont

    for path, size_title, size_small in (
        (r"C:\Windows\Fonts\segoeui.ttf", 28, 16),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 28, 16),
    ):
        try:
            return ImageFont.truetype(path, size_title), ImageFont.truetype(path, size_small)
        except OSError:
            continue
    default = ImageFont.load_default()
    return default, default
