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

## Phase 3: writing a bill

A bill is Lean code written against the 2081 Law Commission text; see [docs/writing-bills.md](docs/writing-bills.md). A bill whose quoted words are not in the text does not compile. A bill that touches one of the 20 open findings (places where the 2081 wording differs from the Ministry copy in a way that could affect meaning, `data/findings.json`) compiles and is warned. These are open questions, not proved errors. `#test` reports which tests a bill would break.

## Phase 4: the site

A static site, built by `python tools/build_site.py` into `_site/` (not committed) and served by GitHub Pages under `/nepaleansambidhan/` (every link is relative, no custom domain). It has the contents by Part, each article with its history from the 2072 base text, exact-word search, the 20 open findings with links to the review pages (Gazette crops, Ministry copy against the 2081 text), the sources with their sha256, and a page where a bill is written and checked in the browser.

- `site/engine.js` is the bill engine: a port of `Lang/Bill.lean`, `Test.lean` and `Lint.lean` on UTF-8 bytes, with the same messages. It does not run the Lean kernel; the proof that an edit fits stays Lean's. `python tools/agree_bills.py` puts every bill of `tools/bill_corpus.py` to Lean (`#lint`, `#test`, the text of each changed article) and to the engine and requires the same answer on accepted or refused, the first error, every warning, the lint text, the test text and the changed text.
- Findings are shown as **open** and **agent-read, not human-verified**, never as errors.
- Everything a reader types is shown as text. The page builds elements with `createElement` only, has a Content-Security-Policy with no inline script, and `node tools/test_site.mjs` renders it against hostile input, bans `innerHTML` and friends, and checks weight and dead links.
- Fonts: Noto Sans Devanagari v2.007 (SIL OFL 1.1), Regular and Bold, subset to the characters the site uses and bundled as woff2 in `site/fonts/` (`python tools/subset_font.py`; address and sha256 in `data/MANIFEST.json`, licence in `NOTICE` and `site/fonts/OFL.txt`). The English text beside the Nepali is not built yet.
- Deploy: `.github/workflows/site.yml` builds and checks the site on every push to `main` and deploys it only when the repository variable `DEPLOY_PAGES` is `true` (and Pages is switched on in the repository settings).
