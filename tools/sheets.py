"""Contact sheets for every disagreement: the crop of the page image where Tesseract found the words, 32 per sheet, two columns.
Writes scratch/sheets/NN.png and NN.txt (id | glyph reading | Tesseract reading). Crops go to scratch/crops/<id>.png.
Usage: python tools/sheets.py [hunks.json] [out dir]"""
import json, pathlib, sys, hashlib
from PIL import Image, ImageDraw
ROOT = pathlib.Path(__file__).resolve().parent.parent
src = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "scratch/hunks.json"
out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "scratch/sheets"
out.mkdir(parents=True, exist_ok=True); (ROOT / "scratch/crops").mkdir(exist_ok=True)
H = json.load(open(src, encoding="utf8"))
def hid(h, k): return f"{h['page']:03d}-{k:02d}"
cnt = {}
for h in H:
    cnt[h["page"]] = cnt.get(h["page"], 0) + 1; h["id"] = hid(h, cnt[h["page"]])
cache = {}
def page_img(pn):
    if pn not in cache: cache.clear(); cache[pn] = Image.open(ROOT / f"scratch/img/p{pn:03d}.png").convert("RGB")
    return cache[pn]
crops = []
for h in H:
    im = page_img(h["page"]); W, Hh = im.size
    bx = h["boxes"]
    if not bx: continue
    x0 = min(b[0] for b in bx); y0 = min(b[1] for b in bx); x1 = max(b[0] + b[2] for b in bx); y1 = max(b[1] + b[3] for b in bx)
    x0 = max(0, x0 - 150); x1 = min(W, x1 + 150); y0 = max(0, y0 - 18); y1 = min(Hh, y1 + 18)
    c = im.crop((x0, y0, x1, y1))
    if c.width > 760: c = c.resize((760, max(1, round(c.height * 760 / c.width))))
    p = ROOT / f"scratch/crops/{h['id']}.png"; c.save(p)
    h["crop_sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
    crops.append((h, c))
json.dump(H, open(src, "w"), ensure_ascii=False)
PER = 32; n = 0
for i in range(0, len(crops), PER):
    chunk = crops[i:i + PER]; rows = (len(chunk) + 1) // 2
    cell_h = [max(chunk[r * 2][1].height, chunk[r * 2 + 1][1].height if r * 2 + 1 < len(chunk) else 0) + 6 for r in range(rows)]
    S = Image.new("RGB", (2 * 800, sum(cell_h)), "white"); d = ImageDraw.Draw(S); y = 0
    for r in range(rows):
        for col in range(2):
            j = r * 2 + col
            if j >= len(chunk): break
            h, c = chunk[j]; S.paste(c, (col * 800 + 36, y)); d.text((col * 800 + 2, y + 4), f"{j+1}", fill=(200, 0, 0))
        y += cell_h[r]
    S.save(out / f"{n:02d}.png")
    with open(out / f"{n:02d}.txt", "w", encoding="utf8") as f:
        for j, (h, c) in enumerate(chunk): f.write(f"{j+1}\t{h['id']}\tG: {' '.join(h['g'])}\tT: {' '.join(h['t'])}\n")
    n += 1
print(len(crops), "crops", n, "sheets;", len(H) - len(crops), "hunks without a box")
