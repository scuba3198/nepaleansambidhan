# Nepaleansambidhan

The Constitution of Nepal as Lean 4 code. Phase 1 reads the Nepali text out of the Law Commission PDF and parses it.
Built from [Leanvidhan](https://github.com/Kuberwastaken/leanvidhan) by Kuber Mehta (Apache 2.0). See NOTICE and CITATION.cff.

## Phase 1 result

- 35 Parts, 308 Articles in order, 9 Schedules in `data/constitution.json`. No orphan lines.
- Two readings of every page. The glyph reading takes glyph ids from the PDF content stream (the Kalimati font is Identity-H, so the ids are exact) and maps each id to a label made from its drawn shape. Tesseract 5.4 with `nep` (300 dpi, psm 6) is the second reading.
- 854 disagreements. All are settled against the page image and logged in `data/disagreements.json` with a crop hash. In 842 the glyph reading matches the page. In 12 the page itself prints an odd form, which stays as printed (`data/printed_forms.json`). None is open.
- The 64 glyphs used fewer than 20 times were checked on 258 line crops (`data/rare_glyph_review.json`). One wrong label was found and fixed in the decoder.
- Schedules 5 to 9 (pp 177 to 183) are small print that Tesseract cannot read. They were checked line by line against the page images.

## Rules

- No legal text is hand-edited to force a match. A typo in the PDF stays in the reading.
- Every source has its address and sha256 in `data/MANIFEST.json`.
- The Nepali text is the text proved in Lean. Nothing is called a legal error unless Lean proves it.

## Rebuild

```
python tools/glyph_read.py     # data/readings/glyph/
python tools/ocr.py 1 183      # scratch/ocr (needs Tesseract and tools-cache/tessdata/nep.traineddata, see MANIFEST)
python tools/compare.py && python tools/sheets.py
python tools/finalize.py       # fails while any disagreement is open
python tools/parse.py glyph    # data/constitution.json
```

Tool notes: `docs/reading-policy.md`.
