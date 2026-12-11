"""Record a sheet's verdicts. python tools/verdict.py NN "default" "row:v:note" ...   v = g (glyph reading matches the page image), t (Tesseract matches, glyph wrong), b (both wrong), s (printed stray/odd form, glyph reading kept)"""
import json, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
n = sys.argv[1]; default = sys.argv[2]; ex = {}
for a in sys.argv[3:]:
    r, v, *note = a.split(":", 2); ex[int(r)] = [v, (note[0] if note else "")]
rows = [l.split("\t") for l in (ROOT / f"scratch/sheets/{n}.txt").read_text(encoding="utf8").split("\n") if l.strip()]
out = {}
for r in rows:
    k = int(r[0]); v = ex.get(k, [default, ""]); out[r[1]] = {"verdict": v[0], "note": v[1]}
(ROOT / f"data/verdicts/{n}.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf8")
print(n, len(out), "rows;", sum(1 for v in out.values() if v["verdict"] != default), "exceptions")
