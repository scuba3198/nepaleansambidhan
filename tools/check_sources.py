"""Check the committed readings and derived data against the hashes recorded in data/MANIFEST.json. CI runs this on committed data only:
it never downloads from a government site, and the source PDFs (gitignored) are not needed. If a PDF is present locally its sha256 is checked too.
  python tools/check_sources.py            exit 1 on any mismatch
  python tools/check_sources.py --update   rewrite the hashes in the manifest (after a deliberate change to a reading or a derived file)"""
import glob, hashlib, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sources import ROOT, SRC, reading_dir

MAN = ROOT / "data/MANIFEST.json"
SET_OF = {"ne-2081": "ne-2081", "base": "moljpa-base-2072", "amd1": "moljpa-1st-amd", "consol1": "moljpa-consol-1st", "amd2": "moljpa-2nd-amd", "consol2": "moljpa-consol-2nd"}
FILES = ["data/constitution.json", "data/disagreements.json", "data/rare_glyph_review.json", "data/printed_forms.json", "data/known_limits.json",
         "data/amendments.json", "data/edits.json", "data/replay_report.json", "data/findings.json"]

def sha_files(paths):
    """sha256 of the files in order, line endings read as LF so Windows and Linux checkouts agree."""
    h = hashlib.sha256()
    for p in sorted(paths): h.update(pathlib.Path(p).read_bytes().replace(b"\r\n", b"\n"))   # git may check text out with CRLF on Windows
    return h.hexdigest()

def reading_hashes():
    out = {}
    for key, sid in SET_OF.items():
        g = glob.glob(str(reading_dir(key, "glyph") / "p*.txt")); t = glob.glob(str(reading_dir(key, "tesseract") / "p*.txt"))
        out[key] = {"source_id": sid, "pages": len(g), "glyph_sha256": sha_files(g), "tesseract_sha256": sha_files(t)}
    return out

def derived_hashes():
    out = {f: sha_files([ROOT / f]) for f in FILES}
    for p in sorted((ROOT / "data/texts").glob("*.json")): out[p.relative_to(ROOT).as_posix()] = sha_files([p])
    for p in sorted((ROOT / "data/readings").glob("*/disagreements.json")): out[p.relative_to(ROOT).as_posix()] = sha_files([p])
    for d in sorted((ROOT / "data/verdicts").glob("*")): out[d.relative_to(ROOT).as_posix() + "/"] = sha_files(d.glob("*.json"))
    return out

def main():
    man = json.loads(MAN.read_text(encoding="utf8")); rs, dv = reading_hashes(), derived_hashes()
    if "--update" in sys.argv:
        man["reading_sets"] = rs; man["derived_sha256"] = dv; man.pop("glyph_reading_set_sha256", None)
        MAN.write_text(json.dumps(man, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n"); print("manifest updated:", len(rs), "reading sets,", len(dv), "derived files"); return
    bad = []
    for k, v in rs.items():
        if man.get("reading_sets", {}).get(k) != v: bad.append(f"reading set {k} differs from the manifest")
    for f, h in dv.items():
        if man.get("derived_sha256", {}).get(f) != h: bad.append(f"{f} differs from the manifest")
    for f in man.get("derived_sha256", {}):
        if f not in dv: bad.append(f"{f} is in the manifest but missing")
    ids = {s["id"]: s for s in man["sources"]}
    for k, sid in SET_OF.items():
        if sid not in ids: bad.append(f"source {sid} missing from the manifest")
    pdfs = 0
    for k, sid in SET_OF.items():
        f = ROOT / ids[sid]["file"]
        if f.exists():
            pdfs += 1
            if hashlib.sha256(f.read_bytes()).hexdigest() != ids[sid]["sha256"]: bad.append(f"{f.name}: sha256 differs from the manifest")
    for b in bad: print("MISMATCH", b)
    print(("FAILED: " + str(len(bad)) + " mismatches") if bad else f"sources ok: {len(rs)} reading sets, {len(dv)} derived files; {pdfs} local PDFs checked")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
