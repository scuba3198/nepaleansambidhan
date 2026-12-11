"""Second reading: render each page at 300 dpi and run Tesseract 5 with the nep model.
Usage: python tools/ocr.py SRC [first last]     SRC is a key of tools/sources.py (ne-2081, base, amd1, amd2, consol1, consol2).
Writes scratch/ocr/<SRC>/pNNN.tsv (word boxes). For ne-2081 the old location scratch/ocr/pNNN.tsv is used.
Pages run in parallel (one Tesseract process each, one thread each)."""
import fitz, subprocess, sys, os, pathlib
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sources import SRC, ROOT, ocr_dir, img_dir
TESS = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

def render(key, pn):
    img = img_dir(key) / f"p{pn:03d}.png"
    if not img.exists():
        img.parent.mkdir(parents=True, exist_ok=True)
        d = fitz.open(str(SRC[key]["file"]))
        d[pn - 1].get_pixmap(dpi=300).save(str(img))
    return img

def run(key, pn):
    base = ocr_dir(key) / f"p{pn:03d}"
    if base.with_suffix(".tsv").exists(): return
    base.parent.mkdir(parents=True, exist_ok=True)
    img = render(key, pn)
    env = dict(os.environ, OMP_THREAD_LIMIT="1")
    subprocess.run([TESS, str(img), str(base), "-l", "nep", "--tessdata-dir", str(ROOT / "tools-cache" / "tessdata"),
                    "--psm", "6", "-c", "tessedit_create_tsv=1"], check=True, capture_output=True, env=env)

if __name__ == "__main__":
    key = sys.argv[1]
    n = len(fitz.open(str(SRC[key]["file"])))
    a, b = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (1, n)
    with ThreadPoolExecutor(max_workers=int(os.environ.get("OCR_JOBS", "7"))) as ex:
        list(ex.map(lambda pn: run(key, pn), range(a, b + 1)))
    print("done", key, a, b)
