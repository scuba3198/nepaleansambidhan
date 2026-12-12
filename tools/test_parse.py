"""A wrapped line that begins with a reference such as "(२) बमोजिम" is not a new clause.
Usage: python tools/test_parse.py     Exit 1 on failure."""
import json, re, sys
from sources import ROOT

FILES = ["data/constitution.json", "data/texts/base.json", "data/texts/consol1.json", "data/texts/consol2.json"]

def main():
    bad = []
    for f in FILES:
        d = json.load(open(ROOT / f, encoding="utf8"))
        for a in (a for p in d["parts"] for a in p["articles"]):
            prev = ""
            for ln in a["lines"]:
                if ln["clause"] is not None and re.search(r"(उपधारा|उपधारा\s*\([०-९]+\)\s*(र|वा|,))$", prev.rstrip()):
                    bad.append(f"{f}: Article {a['number']}: clause {ln['clause']} continues the sentence before it: {ln['text'][:40]}")
                prev = ln["text"]
            if f == FILES[0] and a["number"] in (140, 170, 273, 289):
                got = [ln["clause"] for ln in a["lines"] if ln["clause"] is not None]
                want = list(range(1, {140: 4, 170: 4, 273: 13, 289: 2}[a["number"]] + 1))
                if got != want: bad.append(f"Article {a['number']}: clauses {got}, expected {want}")
    for b in bad: print("FAIL  " + b)
    print(f"{len(bad)} wrong clause numbers")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
