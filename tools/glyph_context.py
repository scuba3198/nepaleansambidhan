"""Show where an unlabelled glyph is used: the decoded line around it (unlabelled glyphs print as the marker {gid}), first pages only.
Usage: python tools/glyph_context.py SRC FontName gid [gid ...]   (needs scratch/runs_SRC.json from tools/glyph_read.py --inventory)"""
import json, os, sys, pathlib
key = sys.argv[1]; os.environ["SRC"] = key
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import glyph_decode as D
from sources import ROOT
runs = json.load(open(ROOT / "scratch" / f"runs_{key}.json"))
name = sys.argv[2]; want = {int(g) for g in sys.argv[3:]}
for g in sorted(want):
    shown = 0
    for pn, rs in runs.items():
        for i, r in enumerate(rs):
            if r.get("name") == name and g in r["gids"] and shown < 3:
                D.COLLECT = {}
                line = []
                # decode the rows on this line (same y) with the target glyph marked
                same = [x for x in rs if abs(x["y"] - r["y"]) <= 4]
                for x in same:
                    x = dict(x); x["gids"] = list(x["gids"])
                    try: toks = D.tokens(x)
                    except D.DecodeError: continue
                    line += [(("{%d}" % g) if (x.get("name") == name and gid == g) else s, k) for (s, k), gid in zip(toks, x["gids"])]
                print(f"gid {g} p{pn} y{r['y']}: " + "".join(s for s, k in line)[:140]); shown += 1
