"""Contact sheets for glyphs used fewer than 20 times in the whole document.
For every occurrence: the page line cropped from the page image, and the decoded line with the glyph's text in [[ ]].
Writes scratch/rare/sheetNN.png and scratch/rare/index.txt. A human (or I) checks each crop against the label."""
import fitz, json, sys, pathlib
from collections import defaultdict
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import glyph_decode as D
ROOT = pathlib.Path(__file__).resolve().parent.parent
runs = json.load(open(ROOT / "scratch/runs_all.json"))
THRESH = 20
occ = defaultdict(int)
for rs in runs.values():
    for r in rs:
        for g in r["gids"]: occ[(r["font"], g)] += 1
rare = {k for k, n in occ.items() if n < THRESH}
doc = fitz.open(str(ROOT / "sources/constitution-ne-2081.pdf"))
H = doc[0].rect.height
items = []   # (key, page, y, decoded line)
for pn, rs in runs.items():
    pn = int(pn)
    # same line grouping as D.decode_page, but each token list remembers the glyphs it came from
    groups = []; cur = []; y = None
    for r in rs:
        if y is not None and abs(r["y"] - y) > 4: groups.append((y0, cur)); cur = []
        if not cur: y0 = r["y"]
        y = r["y"]; cur.append(r)
    groups.append((y0, cur))
    for y0, grp in groups:
        keys = {(r["font"], g) for r in grp for g in r["gids"]} & rare
        if not keys: continue
        toks = []
        for r in grp:
            t = D.tokens(r)
            for (s, k), g in zip(t, r["gids"]):
                if (r["font"], g) in rare: s = "[[" + s + "]]"
                toks.append((s, k))
        line = D.strip_marks(D.logical(toks))
        for key in keys: items.append((key, pn, y0, line))
items.sort(key=lambda t: (t[0], t[1], -t[2]))
out = ROOT / "scratch/rare"; out.mkdir(exist_ok=True)
idx = open(out / "index.txt", "w", encoding="utf8")
per = 8; sheet = []; n = 0
def flush():
    global sheet, n
    if not sheet: return
    w = max(i.width for i in sheet); h = sum(i.height + 6 for i in sheet)
    S = Image.new("RGB", (w, h), "white"); yy = 0
    for im in sheet: S.paste(im, (0, yy)); yy += im.height + 6
    S.save(out / f"sheet{n:02d}.png"); sheet = []; n += 1
for i, (key, pn, y0, line) in enumerate(items):
    top = max(0, H - y0 - 19); bot = min(H, H - y0 + 12)
    pix = doc[pn - 1].get_pixmap(dpi=170, clip=fitz.Rect(0, top, doc[pn - 1].rect.width, bot))
    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    sheet.append(im)
    idx.write(f"sheet{n:02d} row{len(sheet)} font{key[0]} gid{key[1]} (n={occ[key]}) p{pn}: {line}\n")
    if len(sheet) == per: flush()
flush(); print(len(items), "crops,", n, "sheets")
