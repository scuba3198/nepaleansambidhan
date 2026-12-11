"""Deliberately broken edits and texts must be rejected. Each case copies the edit history, breaks one thing, and expects VerifyError.
Usage: python tools/test_replay.py        exit 1 if any broken case is accepted"""
import copy, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sources import ROOT
from units import units
from replay import verify, VerifyError

DOC = json.load(open(ROOT / "data/edits.json", encoding="utf8"))
U = {k: units(k)[0] for k in ("base", "consol1", "consol2", "ne-2081")}

def first(doc, src, kind=None):
    for uid, v in doc["units"].items():
        for e in v["edits"]:
            if e["src"] == src and (kind is None or e["kind"] == kind): return uid, e
def broken(name, f):
    d = copy.deepcopy(DOC); f(d)
    try: verify(d, U)
    except VerifyError as e: print(f"rejected  {name}: {str(e)[:90]}"); return True
    print(f"ACCEPTED  {name}"); return False

def one_word(d): uid, e = first(d, "amd1", "replace_words"); e["new"] = e["new"].replace("भौगोलिक", "भोगोलिक")
def moved(d): uid, e = first(d, "amd1", "replace_clause"); e["pos"] += 1
def mid_char(d): uid, e = first(d, "amd1", "insert_after"); e["pos"] += 1
def cut_circle(d): uid, e = first(d, "print3", "print:nasal"); e["old"] = e["old"][:-1]
def wrong_day(d): uid, e = first(d, "amd2"); e["day"] = 20770318
def order(d): v = next(v for v in d["units"].values() if len({e["src"] for e in v["edits"]}) > 1); v["edits"].reverse()
def dropped(d): uid, e = first(d, "amd1", "replace_clause"); d["units"][uid]["edits"].remove(e)
def today(d): uid, e = first(d, "amd2"); d["units"][uid]["today"] = "0" * 64

def main():
    verify(DOC, U); print("accepted  the real history")
    def text_case():
        V = {k: dict(v) for k, v in U.items()}; V["consol1"]["art:84"] = V["consol1"]["art:84"].replace("जनसंख्या", "जनसङ्ख्या", 1)
        try: verify(DOC, V)
        except VerifyError as e: print(f"rejected  one word changed in the first consolidated copy: {str(e)[:70]}"); return True
        print("ACCEPTED  one word changed in the first consolidated copy"); return False
    ok = [broken("one letter wrong in an amendment's new words", one_word), broken("amendment edit moved one byte", moved),
          broken("cut inside a UTF-8 letter", mid_char), broken("old words shortened", cut_circle), broken("amendment 2 given the day printed on its own page", wrong_day),
          broken("edits out of order", order), broken("amendment edit dropped", dropped), broken("recorded final text wrong", today), text_case()]
    print(f"{sum(ok)} of {len(ok)} broken cases rejected"); sys.exit(0 if all(ok) else 1)

if __name__ == "__main__":
    main()
