"""Class of every `unexplained` edit (second Ministry consolidated copy -> 2081 Law Commission text), written to data/classification.json.
The classes come from looking at the page image of both copies for each edit (tools/locate.py cuts the crops, tools/cls_sheets.py lays them out).
  reading_error   the reading disagreed with the page; fixed in tools/glyph_decode.py and the edit is gone (listed in FIXED, none left in edits.json)
  print           the two pages print the same words; they differ in a printing detail (list number with a full stop, vowel length, a sign drawn twice,
                  a glyph the font draws oddly, the same row set in a different table layout). No change in words, numbers or punctuation of the text.
  spelling_letter the same word with a different letter (not only a vowel sign); not a change of meaning that we can show, listed for completeness
  words           a different word, a dropped or added word, a changed ending, a changed or dropped punctuation mark: could affect meaning
The table below is a record of a judgement made by eye. It decides nothing about which copy is legally right.
Usage: python tools/classify.py     (needs data/edits.json; checks every unexplained edit has a class)"""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sources import ROOT

# (unit prefix, old, new) -> (class, reason). A unit prefix of "" matches every unit.
RULES = [
    ("art:286", None, None, "words", "Article 286(5) and (6) are worded differently in the two copies: who fixes the areas (आयोगबाट / आयोगले), the basis for dividing them, and the minimum of one constituency per district."),
    ("art:42", "राज्यका", "राज्यको", "words", "One ending changes: राज्यका निकायमा / राज्यको निकायमा. The amendment's own page prints राज्यका."),
    ("art:42", "मधेशी,", "मधेसी,", "spelling_letter", "Name of a group written with श in one copy and स in the other."),
    ("art:84", "विशिष्टताका", "विशिष्टता", "words", "The word-ending का is absent from the 2081 text. The amendment's own page prints विशिष्टताका."),
    ("art:297", "अर्को", "अर्का", "words", "अर्को राष्ट्रपति / अर्का राष्ट्रपति: the form of the word changes."),
    ("sch:6", "प्रदेश", "प्रदेशको", "words", "Row 1 of Schedule 6: प्रदेश प्रहरी / प्रदेशको प्रहरी."),
    ("sch:6", "यातायात,", "यातायात", "words", "Row 20 of Schedule 6: a comma after यातायात is present in the Ministry copy and absent in the 2081 text."),
    ("sch:2", "सयौं", "सयौ", "spelling_letter", "National anthem: the sign ं is present in one copy and absent in the other."),
    ("art:76", "मन्त्रिपरिषद्", "मन्त्रिपरिषद", "print", "The 2081 page prints मन्त्रिपरिषद without the halant sign; same word."),
    ("sch:4", None, None, "print", "Row 'प्रदेश नं. ७' of the district table is set in another place because the table is laid out in columns in one copy and across a page break in the other. Same names."),
    ("preamble", "लैंगिक", "लैंङ्गिक", "print", "The same word spelled with a dot beside the vowel sign and ङ् in the 2081 text."),
    ("", "लैंगिक", "लैंङ्गिक", "print", "The same word spelled with a dot beside the vowel sign and ङ् in the 2081 text."),
    ("", "कार्यमा", "कार्र्यमा", "print", "The 2081 page draws the sign for र twice in the word; same word."),
    ("", "जनजाती,", "जनजाति,", "print", "Vowel length only."),
    ("", "थारु,", "थारू,", "print", "Vowel length only."),
    ("", "रुपले", "रूपले", "print", "Vowel length only."),
    ("", "पुनस्र्थापना", "पुनर्स्थापना", "print", "The same word; the Ministry copy draws the reph after स."),
    ("", "आफै", "आफं◌ै", "print", "The 2081 page draws a vowel sign on a dotted circle after a nasal dot; same word."),
    ("", "(ख)", "९ख)", "print", "The 2081 page draws the opening bracket as a glyph that looks like ९; same clause label."),
    ("", "(८)", "८)", "print", "The 2081 page has no opening bracket on this clause label."),
    ("art:242", "तर", "र", "words", "A proviso in Article 242 opens with तर (but) in the Ministry copy and with र (and) in the 2081 text. Both pages were read at full size."),
    ("sch:5", "ट्रेडमार्क", "टे«डमार्क", "print", "The 2081 page prints the word with a legacy-font sign in place of ्र."),
    ("sch:1", None, None, "print", "व्यासार्द्ध / व्यासाद्र्ध: the same word; the 2081 page draws the signs in another order."),
    ("", "विषयहरू", "विषयहरु", "print", "Vowel length only."),
]
# Reading errors found while classifying, fixed in the decoder. They no longer appear in data/edits.json.
FIXED = [{"source": "consol2", "page": 47, "was": "मन्त्रिपरिषद्गठन", "page_shows": "मन्त्रिपरिषद् गठन",
          "fix": "tools/glyph_decode.py: a space glyph after a half-form is part of a conjunct only for the pairs in CONJ; otherwise it is a word gap. All six sources re-decoded: only this page changed."}]
NUM = re.compile(r"^[०-९]+$")

def classify(unit, old, new):
    if NUM.match(old.strip()) and new.strip() == old.strip() + ".":
        return "print", "List number printed with a full stop in the 2081 text, without one in the Ministry copy."
    for pre, o, n, cls, why in RULES:
        if unit.startswith(pre) and (o is None or o == old.strip() or o == old) and (n is None or n == new.strip() or n == new):
            return cls, why
    return None, None

def main():
    ed = json.load(open(ROOT / "data/edits.json", encoding="utf8"))["units"]
    out, missing, counts = [], [], {}
    for uid, v in ed.items():
        for k, e in enumerate(v["edits"]):
            if e["kind"] != "unexplained": continue
            cls, why = classify(uid, e["old"], e["new"])
            if cls is None: missing.append((uid, e["old"], e["new"])); continue
            counts[cls] = counts.get(cls, 0) + 1
            out.append({"unit": uid, "edit_index": k, "old": e["old"], "new": e["new"], "class": cls, "reason": why})
    if missing:
        for m in missing: print("no class:", m)
        sys.exit(1)
    (ROOT / "data/classification.json").write_text(json.dumps({"counts": counts, "fixed_reading_errors": FIXED, "edits": out}, ensure_ascii=False, indent=1), encoding="utf8")
    print(len(out), counts)

if __name__ == "__main__":
    main()
