"""First reading: decode every page from glyph ids. Writes one decoded line per row, raw, not normalised.
Usage: python tools/glyph_read.py SRC [--inventory]
  SRC is a key of tools/sources.py. Output: data/readings/glyph/pNNN.txt for ne-2081, data/readings/SRC/glyph/pNNN.txt otherwise.
  Stops with an error on any unlabelled glyph. With --inventory it instead lists every unlabelled glyph (font, gid, uses, first pages)
  and writes nothing; that list is what gets labelled from the page shapes."""
import json, os, pathlib, sys
key = sys.argv[1]
os.environ["SRC"] = key
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import glyph_runs, glyph_decode as D
from sources import ROOT, reading_dir
inventory = "--inventory" in sys.argv
if inventory: D.COLLECT = {}
out = reading_dir(key, "glyph"); where = {}
runs = {}
for pn in range(1, len(glyph_runs.d) + 1):
    runs[pn] = glyph_runs.page_runs(pn)
    if inventory:
        before = set(D.COLLECT)
        try: D.decode_page(pn, runs[pn])
        except D.DecodeError as e: print('NOTE', e)
        for k in set(D.COLLECT) - before: where.setdefault(k, []).append(pn)
        for k in D.COLLECT:
            if pn not in where.setdefault(k, []) and any(r.get("name") == k[0] and k[2] in r["gids"] for r in runs[pn]): where[k].append(pn)
cache = ROOT / "scratch" / f"runs_{key}.json"; cache.parent.mkdir(exist_ok=True)
json.dump({str(k): v for k, v in runs.items()}, open(cache, "w"))
if inventory:
    for k, n in sorted(D.COLLECT.items(), key=lambda kv: str(kv[0])): print(k, "uses", n, "pages", where.get(k, [])[:6])
    print("unlabelled glyph kinds:", len(D.COLLECT)); sys.exit(0)
out.mkdir(parents=True, exist_ok=True)
for pn, rs in runs.items():
    lines = [D.strip_marks(l).rstrip() for l in D.decode_page(pn, rs) if l.strip()]
    (out / f"p{pn:03d}.txt").write_text("\n".join(lines) + "\n", encoding="utf8", newline="\n")
print("pages", len(runs), "->", out)
