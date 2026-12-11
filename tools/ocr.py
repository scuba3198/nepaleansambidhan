"""Second reading: render each page at 300 dpi and run Tesseract 5 with the nep model.
Writes scratch/ocr/pNNN.tsv (word boxes) and pNNN.txt. Usage: python tools/ocr.py [first last]"""
import fitz, subprocess, sys, os, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
PDF = ROOT / "sources" / "constitution-ne-2081.pdf"
TESS = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
def run(pn, doc):
    img = ROOT / "scratch" / "img" / f"p{pn:03d}.png"
    if not img.exists():
        doc[pn - 1].get_pixmap(dpi=300).save(str(img))
    base = ROOT / "scratch" / "ocr" / f"p{pn:03d}"
    if base.with_suffix(".tsv").exists(): return
    subprocess.run([TESS, str(img), str(base), "-l", "nep", "--tessdata-dir", str(ROOT / "tools-cache" / "tessdata"),
                    "--psm", "6", "-c", "tessedit_create_tsv=1"], check=True, capture_output=True)
if __name__ == "__main__":
    doc = fitz.open(str(PDF))
    a, b = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (1, len(doc))
    for pn in range(a, b + 1): run(pn, doc)
    print("done", a, b)
