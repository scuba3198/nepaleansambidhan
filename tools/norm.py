"""Normalisation applied to BOTH readings before they are compared (and nowhere else: the stored text is the raw reading).
Rules, each because the page itself cannot tell the two forms apart or typesetting only changes spacing:
  1. NFC.                                   2. Drop ZWJ/ZWNJ (invisible).
  3. ':' -> visarga U+0903 (the font draws them the same).
  4. Every dash (- U+2013 U+2014 U+2212 U+2010) -> '-', no spaces around it (spacing is typesetting).
  5. Whitespace runs -> one space.
  6. Footnote marker symbols are not compared (reviewed one by one in the rare-glyph review): U+25C8, U+1F56E, U+1F4C1, and (Ministry copies) U+2731 and U+2666.
  7. The dotted circle U+25CC (Kalimati glyph 668, a placeholder a lone vowel sign is drawn on) is deleted, not replaced by a space.
"""
import re, unicodedata
MARKERS = "◈\U0001F56E\U0001F4C1✱♦"
def norm(s):
    s = unicodedata.normalize("NFC", s)
    s = s.replace("‍", "").replace("‌", "")
    for m in MARKERS: s = s.replace(m, " ")
    s = s.replace("◌", "")
    s = s.replace(":", "ः")
    s = re.sub(r"\s*[-‐–—−]+\s*", "-", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()
