"""The site's Devanagari font: Noto Sans Devanagari (SIL OFL 1.1), Regular and Bold, cut down to the characters the site can show, as woff2.
  python tools/subset_font.py            build site/fonts/*.woff2 from the full TTFs in tools-cache/noto (see data/MANIFEST.json, "fonts", for the address and sha256 of the release)
  python tools/subset_font.py --check    CI: the committed woff2 files match the hashes in the manifest, and cover every character of the site's text
Needs: pip install fonttools brotli. The subsetter keeps every layout feature, so conjuncts, half letters, matras and reph are formed as in the full font."""
import hashlib, io, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sources import ROOT
from build_site import build_data
from fontTools.ttLib import TTFont
from fontTools import subset

FACES = {"Regular": 400, "Bold": 700}
SRC = ROOT / "tools-cache/noto/NotoSansDevanagari/full/ttf"
OUT = ROOT / "site/fonts"
MAN = ROOT / "data/MANIFEST.json"
EXTRA = "".join(chr(c) for c in range(0x20, 0x7F)) + "‌‍ "   # ASCII, joiners, no-break space

def site_chars():
    """Every character the page can show from its own data and code. What a reader types that is not here falls back to the device's font."""
    index, text, hist = build_data()
    blob = json.dumps(index, ensure_ascii=False) + json.dumps(text, ensure_ascii=False) + json.dumps(hist, ensure_ascii=False)
    blob += (ROOT / "site/app.js").read_text(encoding="utf8") + (ROOT / "site/index.html").read_text(encoding="utf8") + EXTRA
    return {c for c in blob if ord(c) >= 0x20 and c not in "\x7f"}

def sha(b): return hashlib.sha256(b).hexdigest()

def build():
    chars = site_chars()
    text = "".join(sorted(chars))
    OUT.mkdir(parents=True, exist_ok=True)
    man = json.loads(MAN.read_text(encoding="utf8"))
    rec = man["fonts"]["noto-sans-devanagari"]
    for face in FACES:
        src = SRC / f"NotoSansDevanagari-{face}.ttf"
        raw = src.read_bytes()
        assert sha(raw) == rec["files"][f"NotoSansDevanagari-{face}.ttf"]["sha256"], f"{src.name} is not the recorded release file"
        o = subset.Options()
        o.layout_features = ["*"]; o.hinting = False; o.notdef_outline = True; o.glyph_names = False
        o.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]; o.flavor = "woff2"; o.drop_tables += ["DSIG"]
        f = TTFont(io.BytesIO(raw))
        full = f.getBestCmap()
        absent = sorted(c for c in chars if ord(c) not in full and c != "\u00a0")   # not in the font at all: the device's font shows them
        s = subset.Subsetter(o); s.populate(text=text); s.subset(f)
        buf = io.BytesIO(); f.flavor = "woff2"; f.save(buf)
        dst = OUT / f"NotoSansDevanagari-{face}.subset.woff2"
        dst.write_bytes(buf.getvalue())
        rec["subsets"][dst.name] = {"sha256": sha(buf.getvalue()), "bytes": len(buf.getvalue()), "characters": len(chars), "not_in_the_font": absent}
        print(dst.name, len(buf.getvalue()), "bytes,", len(chars), "characters")
    MAN.write_text(json.dumps(man, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")

def check():
    chars = site_chars()
    man = json.loads(MAN.read_text(encoding="utf8"))["fonts"]["noto-sans-devanagari"]
    bad = 0
    for face in FACES:
        p = OUT / f"NotoSansDevanagari-{face}.subset.woff2"
        data = p.read_bytes()
        want = man["subsets"][p.name]["sha256"]
        if sha(data) != want: print(f"FAIL {p.name}: hash {sha(data)[:12]} is not the recorded {want[:12]}"); bad += 1
        cmap = TTFont(io.BytesIO(data)).getBestCmap()
        allowed = set(man["subsets"][p.name]["not_in_the_font"]) | {"\u00a0"}
        missing = sorted(c for c in chars if ord(c) not in cmap and c not in allowed)
        if missing: print(f"FAIL {p.name}: no glyph for", " ".join(f"U+{ord(c):04X}" for c in missing[:20])); bad += 1
        else: print(f"ok   {p.name}: {len(data)} bytes, covers all {len(chars)} characters of the site")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    check() if "--check" in sys.argv else build()
