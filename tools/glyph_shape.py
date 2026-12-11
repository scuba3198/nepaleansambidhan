"""Draw glyphs from an embedded font so they can be labelled from their shape.
Usage: python tools/glyph_shape.py SRC "FontName:Type:gid,gid,..." ["FontName:Type:gid,..."] -o out.png
Each glyph is drawn large with its gid under it. Font is read from the first object of that name and type in the PDF."""
import fitz, io, re, sys, pathlib
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sources import SRC

def font_bytes(d, name, ftype):
    for p in d:
        for x in p.get_fonts(full=True):
            if re.sub(r"^[A-Z]{6}\+", "", x[3]) == name and x[2] == ftype and d.extract_font(x[0])[3]:
                return d.extract_font(x[0])[3]
    raise SystemExit(f"no embedded font {name} {ftype}")

def sheet(d, specs, out, size=110):
    cells = []
    for spec in specs:
        name, ftype, gids = spec.split(":")
        tt = TTFont(io.BytesIO(font_bytes(d, name, ftype))); go = tt.getGlyphOrder()
        gids = [int(g) for g in gids.split(",")]
        cm = CmapSubtable.newSubtable(4); cm.platformID, cm.platEncID, cm.language = 3, 1, 0
        cm.cmap = {0xE000 + i: go[g] for i, g in enumerate(gids)}
        tt["cmap"].tables = [cm]
        buf = io.BytesIO(); tt.save(buf); buf.seek(0)
        f = ImageFont.truetype(buf, size)
        for i, g in enumerate(gids): cells.append((f, chr(0xE000 + i), f"{name[:8]} {ftype[:2]} {g}"))
    cols = 8; rows = (len(cells) + cols - 1) // cols; W, H = 150, 190
    im = Image.new("RGB", (cols * W, rows * H), "white"); dr = ImageDraw.Draw(im); lab = ImageFont.load_default()
    for k, (f, ch, label) in enumerate(cells):
        x, y = (k % cols) * W, (k // cols) * H
        dr.rectangle([x, y, x + W - 1, y + H - 1], outline="#bbb")
        dr.text((x + 20, y + 20), ch, font=f, fill="black"); dr.text((x + 6, y + H - 18), label, fill="#a00", font=lab)
    im.save(out)

if __name__ == "__main__":
    args = sys.argv[1:]; o = args.index("-o"); out = args[o + 1]; specs = args[1:o]
    sheet(fitz.open(str(SRC[args[0]]["file"])), specs, out); print("wrote", out)
