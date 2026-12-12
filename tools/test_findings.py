"""Every sub-article an explanation names must really differ between the two printings it compares.
Usage: python tools/test_findings.py     Exit 1 on failure."""
import json, re, sys
from sources import ROOT

NUM = str.maketrans("0123456789", "०१२३४५६७८९")
def texts(key):
    return json.load(open(ROOT / "data/texts" / f"{key}.canon.json", encoding="utf8"))["articles"]

def clause(body, n):
    """Sub-article (n): a new one starts at the beginning or after a finished sentence."""
    parts = re.split(r"(?:^|(?<=। ))(?=\([०-९]+\) )", body)
    want = f"({str(n).translate(NUM)}) "
    return next((p.strip() for p in parts if p.startswith(want)), None)

def main():
    f = json.load(open(ROOT / "data/findings.json", encoding="utf8"))
    ministry, law = texts("consol2"), texts("ne-2081")
    bad, checked = [], 0
    for x in f["findings"]:
        for a, cited in re.findall(r"Article (\d+)((?:\(\d+\)(?:\s*(?:and|-)\s*)?)+)", x["why"] + " " + f["note"]):
            if f"art:{a}" != x["unit"]: continue
            for n in re.findall(r"\((\d+)\)", cited):
                checked += 1
                old, new = clause(ministry[a]["text"], n), clause(law[a]["text"], n)
                if old is None or new is None: bad.append(f"{x['id']}: Article {a}({n}) was not found in both texts")
                elif old == new: bad.append(f"{x['id']}: says Article {a}({n}) differs, but it is the same in both")
    if not checked: bad.append("no explanation names a sub-article: the check did nothing")
    for b in sorted(set(bad)): print("FAIL  " + b)
    print(f"{checked} named sub-articles checked")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
