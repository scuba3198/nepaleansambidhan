"""Crop one disagreement at 300 dpi, tight, and enlarge it: python tools/zoom.py 008-03 [scale] -> scratch/zoom/ID.png"""
import json, pathlib, sys
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
H = {h["id"]: h for h in json.load(open(ROOT / "scratch/hunks.json", encoding="utf8"))}
(ROOT / "scratch/zoom").mkdir(exist_ok=True)
for hid in sys.argv[1].split(","):
    h = H[hid]; sc = float(sys.argv[2]) if len(sys.argv) > 2 else 2
    im = Image.open(ROOT / f"scratch/img/p{h['page']:03d}.png").convert("RGB"); bx = h["boxes"]
    x0 = min(b[0] for b in bx) - 40; y0 = min(b[1] for b in bx) - 25; x1 = max(b[0] + b[2] for b in bx) + 40; y1 = max(b[1] + b[3] for b in bx) + 25
    c = im.crop((max(0, x0), max(0, y0), x1, y1)); c = c.resize((int(c.width * sc), int(c.height * sc)), Image.LANCZOS)
    c.save(ROOT / f"scratch/zoom/{hid}.png")
