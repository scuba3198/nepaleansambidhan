"""The PDFs this project reads, by short key. Addresses and sha256 are in data/MANIFEST.json (checked by tools/check_sources.py)."""
import pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = {
    "ne-2081": {"file": ROOT / "sources/constitution-ne-2081.pdf", "manifest": "ne-2081"},
    "base":    {"file": ROOT / "sources/moljpa/1-base-2072-06-03.pdf", "manifest": "moljpa-base-2072"},
    "amd1":    {"file": ROOT / "sources/moljpa/2-first-amendment-2072-11-16.pdf", "manifest": "moljpa-1st-amd"},
    "consol1": {"file": ROOT / "sources/moljpa/3-consolidated-with-first.pdf", "manifest": "moljpa-consol-1st"},
    "amd2":    {"file": ROOT / "sources/moljpa/4-second-amendment-2077-03-04.pdf", "manifest": "moljpa-2nd-amd"},
    "consol2": {"file": ROOT / "sources/moljpa/5-consolidated-with-second.pdf", "manifest": "moljpa-consol-2nd"},
}
def ocr_dir(key):  # ne-2081 keeps its phase 1 location
    return ROOT / "scratch/ocr" if key == "ne-2081" else ROOT / "scratch/ocr" / key
def img_dir(key):
    return ROOT / "scratch/img" if key == "ne-2081" else ROOT / "scratch/img" / key
def reading_dir(key, kind):
    return ROOT / "data/readings" / kind if key == "ne-2081" else ROOT / "data/readings" / key / kind
