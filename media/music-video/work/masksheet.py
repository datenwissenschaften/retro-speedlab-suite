import subprocess
import sys
from pathlib import Path

import numpy as np
from edl import MASKS, duration_of, source
from PIL import Image, ImageDraw


def grab(path: Path, t: float) -> Image.Image:
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            f"{t:.3f}",
            "-i",
            str(path),
            "-vf",
            "crop=512:480:0:0,scale=256:240:flags=area",
            "-frames:v",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    return Image.fromarray(np.frombuffer(raw, np.uint8).reshape(240, 256, 3))


slugs = sys.argv[2:]
fraction = float(sys.argv[1])
sheet = Image.new("RGB", (len(slugs) * 520, 500), "black")
for k, slug in enumerate(slugs):
    img = grab(source(slug), duration_of(source(slug)) * fraction)
    draw = ImageDraw.Draw(img)
    for x, y, w, h in MASKS.get(slug, []):
        draw.rectangle((x, y, x + w - 1, y + h - 1), outline=(255, 0, 0))
    sheet.paste(img.resize((512, 480), Image.NEAREST), (k * 520, 0))
    ImageDraw.Draw(sheet).text((k * 520 + 4, 484), slug, fill="white")
sheet.save(f"sheet_{fraction}.png")
