"""Contact sheets of the located crops, for looking at: python tools/cls_sheets.py [per_sheet] [scale] -> scratch/cls/sheet-NN.png
Each row: id and unit, the consol2 line on top, the ne-2081 line below."""
import json, pathlib, sys
from PIL import Image, ImageDraw
ROOT = pathlib.Path(__file__).resolve().parent.parent; D = ROOT / "scratch/cls"
per = int(sys.argv[1]) if len(sys.argv) > 1 else 8; sc = float(sys.argv[2]) if len(sys.argv) > 2 else 0.6
items = json.load(open(D / "items.json", encoding="utf8"))
def is_num(i): return i["old"].strip().isdigit() and i["new"].strip() == i["old"].strip() + "."
order = [i for i in items if not is_num(i)] + [i for i in items if is_num(i)]
for f in D.glob("sheet-*.png"): f.unlink()
for s in range(0, len(order), per):
    rows = []
    for i in order[s:s + per]:
        ims = []
        for side in "ab":
            c = i[side]["crop"]
            if c:
                im = Image.open(D / c); ims.append(im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS))
            else: ims.append(Image.new("RGB", (400, 30), "#fcc"))
        rows.append((i, ims))
    W = max(im.width for _, ims in rows for im in ims) + 90; H = sum(sum(im.height for im in ims) + 14 for _, ims in rows)
    sheet = Image.new("RGB", (W, H), "white"); dr = ImageDraw.Draw(sheet); y = 0
    for i, ims in rows:
        dr.text((4, y + 4), i["id"], fill="red"); dr.text((4, y + 18), i["unit"], fill="blue")
        dr.text((4, y + 32), "A c2", fill="gray"); dr.text((4, y + ims[0].height + 4), "B 81", fill="gray")
        for im in ims: sheet.paste(im, (90, y)); y += im.height
        y += 14; dr.line((0, y - 7, W, y - 7), fill="#999")
    sheet.save(D / f"sheet-{s // per:02d}.png")
print(len(order), "items,", (len(order) + per - 1) // per, "sheets")
