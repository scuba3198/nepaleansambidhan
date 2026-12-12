# nepaleansambidhan: plan

**Goal.** The Constitution of Nepal as Lean 4 code, with its amendments replayed as exact edits, a language for writing bills against it, and a static site. The Nepali text is the text proved in Lean. English sits beside it as a reading aid. Built from [Kuberwastaken/leanvidhan](https://github.com/Kuberwastaken/leanvidhan) (Apache 2.0). We keep its LICENSE and NOTICE and credit the author in README, NOTICE and CITATION.cff.

**Hard rules** (from Brief.md). Never hand-edit legal text to force a match. No `sorry`, no `native_decide`, no new axioms. Every source gets its address and sha256 in `data/MANIFEST.json`. Nothing is called a legal error unless Lean proves it. Static site on GitHub Pages, no backend, no secrets.

Library name `Nepaleansambidhan`, repo `nepaleansambidhan`.

## What the prototype showed (2026-12-11, 10 articles plus the whole document)

Scripts: [prototype/](prototype/). They are throwaway. Outputs went to a scratch folder.

| Question | Result | Evidence |
|---|---|---|
| Does the Nepali PDF's text layer extract correctly? | **No.** 41% of words survive (49 of 120, articles 35 to 37) against my reading of the page image. | `prototype/score.py`. Page 16 image is clean. Text layer reads `िक` for `हक`, `स्िास््य` for `स्वास्थ्य`, `मनःशुल्क` for `निःशुल्क`. |
| Why? | The embedded Kalimati font's ToUnicode CMap is lossy. Different glyph IDs map to the same character (`<0088>` and `<008F>` both give `ि`), and the file was made by Word 2013 from a legacy-font draft. | `fitz` dump of font object 12 on page 16. The font subset has 696 glyphs, most named `glyphNNNNN`, so glyph names do not decode it. |
| Is the problem confined to a few pages? | No. Page 1, page 6 and page 16 all show it. | Same dump. |
| Does Lean check Devanagari fast enough? | **Yes.** 10 articles (14.8 KB): 3.5 s, almost all import load. All 304 headings (647 KB): 6.7 s. Axioms: `propext` only, using `decide +kernel`. | `prototype/genlean.py`, Lean 4.36.0, reference kernel files copied unchanged. |
| Does the reference kernel accept Devanagari unchanged? | Yes. `Text` stores UTF-8 bytes in a Nat, and `law!"..."` takes any string literal. | Compiled as is. |

Caveats. The Lean test used unverified extracted text and one synthetic one-word edit per article. It proves speed and kernel acceptance, not legal content. The 41% figure was read by eye on three articles only (the reader trial below measures it again on five pages).

**Consequence.** The text layer is not a source of truth. Phase 1 starts there.

## Reader trial (2026-12-11, 5 pages, Nepali PDF only)

Pages: 1 (title and preamble), 16 (articles 34 to 38, underlined headings), 101 (Part 17, articles 214 and 215), 161 (clauses (7) to (13) with sub-lists), 183 (Schedule 9, a ruled table). All five carry a light grey watermark. Page images (300 dpi) and the side-by-side view are in `trial/` (`trial/compare.html`). Scripts: `trial/glyphs.py`, `decode.py`, `score.py`.

**Routes.**
- *Text layer* as shipped (PyMuPDF).
- *Tesseract 5.4.0 + `nep.traineddata`* (tessdata_best), raw 300 dpi image, psm 6 for prose and psm 4 for the table page. Installed with winget `UB-Mannheim.TesseractOCR`. Model fetched over verified TLS from `https://github.com/tesseract-ocr/tessdata_best/raw/main/nep.traineddata`, sha256 `54907633d05bb9fae7dbfb3d8a61ddf2f579127375aa53b8afc657efb34a79f0`, kept in `tools-cache/` (not committed). Thresholding or table-line removal made the OCR worse, so it is not used.
- *Glyph-ID decode*: read the glyph ids from the content stream (Kalimati is an Identity-H font whose glyph ids are exact, even though its ToUnicode map is lossy), label each id from its drawn shape (`trial/sheet12.png`, `zoom.png`, `zoom2.png`), then undo the visual order (pre-base `ि` moves after its cluster, reph moves to the front).

**Reference text.** The reference is the glyph decode, with every word where it and Tesseract disagreed (about 25 places) settled by looking at the page image. Result: the glyph route was right in all of them except 2 stray spaces (`२१४.स्थानीय`, `२१५.गाउँ` print with no gap). Limits: (1) the glyph score is partly circular because the reference started from it; the Tesseract and text-layer scores are independent of that. (2) A word both routes got wrong the same way would not show up. (3) Only I have read these pages so far. Treat the reference as "reviewed once", not as proved. The side-by-side page is there so you can check it.

| Route | Word accuracy | Character accuracy |
|---|---|---|
| Text layer | 48.7% (520 of 1014 words wrong) | 86.4% |
| Tesseract `nep`, raw | 96.6% (35 wrong) | 99.5% (33 wrong of 7029) |
| Glyph-ID decode | 99.6% (4 wrong) | 99.97% (2 wrong) |

Normalisation used for all three: NFC, drop ZWJ/ZWNJ, `:` equals visarga (the font draws them the same), all dash types equal, page number and header line removed. Real finding: article 38(3) prints `विरुद्व` (द्व), not `विरुद्ध`. It is what the page shows, so the text keeps it. It is a printed form, not something we may "correct" or call an error.

**Decision: use the glyph-ID route as the reader, Tesseract as the second reading.** Why: it is exact where the font is exact, it needs no model, and Tesseract is an independent check with a different failure profile (it loses commas, `ँ`, `ं`, and confuses `भौ/वी`, `३६/२६`). The Phase 1 agreement rule (two readings agree line by line) then runs glyph vs Tesseract, and the 96.6% word agreement means roughly 3 words per 100 go to the review list.

**What is still open on the glyph route.**
- Round 2 (done): the other 53 Kalimati glyphs and the minor fonts are now labelled from their drawn shape and an in-page crop, so every glyph on all 183 pages has a label. The decoder (`trial/decode.py`) now stops with an error on any unlabelled glyph, unknown font, or mark with nothing to attach to. Correction to round 1: glyph 583 is `ैं` (the page prints a dot beside the ai-sign), so the round-1 reference had `लैङ्गिक` where the page prints `लैंङ्गिक` (pages 1 and 16); the 99.6% above was scored against that wrong word. Shape-labelled oddities to look at: 668 draws `े` on a dotted circle (p. 7, after `पर्ने`); 278 reads `छ्रैन` (p. 73); 361 reads `द्र्ध` where `र्ध` may be meant (p. 170); Preeti glyph 11 is a `९`-shaped mark where `(` is expected (p. 84). These are printed forms, not proved errors.
- Round 2 test: 5 random pages never used for tuning or label-reading (seed 20261211; pages 54, 69, 111, 143, 167), decoder untouched afterwards. Glyph vs Tesseract disagree in 12 places (16 words) of 894 words; see `trial/compare2.html`. None is settled yet, so there is no accuracy figure for it.
- The decoder was developed while looking at these same five pages, so 99.6% is optimistic for other pages. First-pass bugs I fixed from structure, not from the reference: pre-base `ि` placed inside a half-form cluster; four combined matra+reph glyphs (`े ै ी ो` with reph); a space glyph that follows a half-form is not a word gap; marks sit at a slightly different y than the line. Expect a few more such rules on unseen pages. The way to find them is the Tesseract comparison on the whole document.
- Other fonts exist but are minor: Himalaya TT (page numbers, legacy ASCII-mapped), Preeti, Mangal, Kokila, Wingdings on a few pages.
- Dash and colon: the glyph for `ः` is used where a colon is meant, and `—` has one glyph. The text layer says `–` (en dash). We cannot tell en from em dash by shape alone; decide the policy in the normalisation step.

**304 versus 308 articles.** Explained. The Constitution has 308 articles and all 308 headings are in the text layer. The prototype's regex required a full stop and a space (`१०८. `). Four headings print without the space or the stop: `१०८.पाररश्रममकः` (p. 54), `१३२.प्रधान न्यायाधीश` (p. 65), `१३५ बिस पैरिी` (p. 67, no stop), `२७०.राजनीमिक` (p. 145). 304 + these four = 308, none missing, none duplicated. Fix: match `^N\.?\s*` and require the numbers to run in order 1 to 308.

**Source check.** Both PDFs in `sources/` (copied from the earlier download folder, which is where they were; the project had no `sources/` folder before) match the recorded sha256 values exactly. No mismatch. The landing-page hash was not rechecked (the page is not stored locally).

**Looking for the 2072 base text and the two amendment Acts.** Not found as separate files yet. What I found:
- The Law Commission's constitution page (`https://lawcommission.gov.np/content/13437/`) offers only the consolidated Nepali PDF and the English PDF. Its Constitution category (`/category/1807`) lists nothing else.
- Older consolidated copy: `https://lawcommission.gov.np/np/wp-content/uploads/2021/01/नेपालको-स‌ंविधान.pdf` (percent-encoded in the real address, with a ZWNJ in the name). Also consolidated copies at `https://www.snp.gov.np/uploads/legislation/1622799453.pdf`, `https://www.moljpa.gov.np/public/uploads/cff6c0ea-7736-412f-bafd-75b64afcdf17.pdf` and a Madhesh province copy "with second amendment". Not yet fetched, so no hashes. A consolidated copy can't give the base text.
- The Nepal Gazette collection index is at `https://dop.gov.np/pages/nepal-gazette-collection-main-table-of-contents-book/`. The base text should be in the Gazette of 2072-06-03 and each amendment in its own Gazette (2072-11-16 and 2077-03-04). The Department of Printing's own archive is the place to look next; I did not get into it.
- `https://nepallaws.com` has the constitution as HTML text. It is unofficial but could serve as an independent third reading.
Search results gave conflicting AD dates for the amendments, so do not convert BS dates until we have a checked table.

**Base text and amendments: found (2026-12-11), decision made to use the Ministry of Law copies.** The Gazette issues themselves were not found. The Department of Printing's new site holds only 2080 to 2083 and 2008 to 2014. The 2072 and 2077 lists are on `rajpatra.dop.gov.np`, which resolves but does not accept connections from here (ports 80 and 443 time out, browser and curl). The Ministry of Law, Justice and Parliamentary Affairs lists the base text and both amendments as separate files at https://www.moljpa.gov.np/constitution-detail/389, and they are now in `sources/moljpa/` with addresses and sha256 in `data/MANIFEST.json`. They are Word-made PDFs (March 2025) with a Ministry watermark, not Gazette scans, so they are a Ministry reading of the Gazette text, one step from the source. Phase 2 must say so wherever it cites them.
- Base: 219 pp, prints `राजपत्रमा प्रकाशित मिति २०७२।०६।०३`. First amendment: 1 p, prints `२०७२।११।१६`. Second amendment: 2 pp, prints `२०७७।०३।१८`, not 2077-03-04 as this plan said earlier. Do not pick between them until a checked source says which is the passage date and which the Gazette date.
- Two consolidated Ministry files (with first amendment, with second amendment) are stored and, in Phase 2, read with the two readers. They are the independent check on replay.
- **Label rule.** All five files are Ministry of Law copies from moljpa.gov.np. They are not Gazette scans and are never called that: not in this file, not in `data/MANIFEST.json` (`label`), not in the site. If the Gazette issues are found later they become another reading of the same text.
- Not yet done: the glyph-ID decoder has not been run on these files (they may use other fonts), and only the first pages were read by eye.
- Still open: the Gazette PDFs from the old site, if you can reach it. If so they replace these files as the source.

**TLS.** With default (verified) settings, curl to `lawcommission.gov.np` and `giwmscdnone.gov.np` fails (`Connection was aborted`). I did not turn certificate checks off. The built-in browser (Chromium, verified) opens the Law Commission pages fine, so fetches for Phase 1 should go through a browser-based or Python `requests` path. Not yet tried: `requests`/`urllib` with a pinned TLS version.

## Sources recorded so far

| Source | Address | sha256 |
|---|---|---|
| Landing page, fetched 2026-12-11 | https://lawcommission.gov.np/content/13437/ | `17caeadd1680b25d653fea39c98ac7d21494500deaa30561f0c864bbd66b907c` |
| Nepali PDF, "unicode भाद्र २०८१", 183 pp, Word 2013, 2024-09-18 | `https://giwmscdnone.gov.np/media/pdf_upload/%E0%A4%A8%E0%A5%87%E0%A4%AA%E0%A4%BE%E0%A4%B2%E0%A4%95%E0%A5%8B%20%E0%A4%B8_%E0%A4%82%E0%A4%B5%E0%A4%BF%E0%A4%A7%E0%A4%BE%E0%A4%A8%20unicode%20%E0%A4%AD%E0%A4%BE%E0%A4%A6%E0%A5%8D%E0%A4%B0%20%E0%A5%A8%E0%A5%A6%E0%A5%AE%E0%A5%A7_mtbuyjt.pdf` | `5110a034bd4e37d5970a9515a4f9d937614b47509082642542aa3c004d1ff6b4` |
| English PDF, "2nd amd.", 202 pp | `http://giwmscdnone.gov.np/media/files/Constitution%20of%20Nepal%20(2nd%20amd.%20English)_xf33zb3.pdf` | `13e93bd7caf254c49229b09bf8b3a9ca8f7d4d8a2c5cc1c077150f553cab2176` |

Two fetch problems to fix in Phase 1. The site's TLS handshake failed with default curl settings, and I got through with `-k` (certificate not verified) and, for the Nepali PDF, `--http1.1`. The hashes still pin the bytes, but the fetch tool must record how it connected, and a verified-TLS fetch should be tried first. The PDF's own header lists two amendments (1st, 2072-11-16; 2nd, 2077-03-04) on a base promulgated 2072-06-03.

## Reuse from the reference

I read these reference files closely: `Kernel/Text`, `Syntax`, `History`, `Search` (headers), `Lang/Bill`, `Lang/Test` (headers), `Rules/Basic`, both workflows, `NOTICE`, tool and site file lists. The rest is judged from names and sizes and must be checked when each phase starts.

**Copy, then rename `Vidhan`/`Leanvidhan` to `Nepaleansambidhan` (keep the credit):**
- `lean-toolchain`, `lakefile.toml`, `LICENSE`, `NOTICE` (extended), `CITATION.cff` (extended), `.gitignore`, `.gitattributes`
- `Kernel/Text.lean`, `Syntax.lean`, `Cite.lean`, `Search.lean`: text as a Nat of UTF-8 bytes, `law!`, search. Proved working on Devanagari.
- `Kernel/History.lean`: `Edit`, `Op.run`, `replay`, `Article.ok`, `ok_sound`. Needs the two changes below.
- `Lang/Bill.lean`, `Lang/Test.lean`, `Lang/Lint.lean`, `Lang/Statute.lean`: bill and test language. Checked in Phase 3.
- `Rules/Basic.lean`: typed rule kinds with quotes tied to positions.
- `Audit.lean`, `tools/audit.sh`, `tools/lean.sh`: axiom audit and fast single-file compile.
- `tools/replay.py` (Python second replay), `tools/gen_lean.py` (data to Lean), `tools/fetch.py` (sources and MANIFEST), `tools/agree.mjs`, `tools/words.mjs`, `tools/standalone.mjs` (browser engine agrees with Lean).
- `.github/workflows/build.yml` and `site.yml` (drop the custom domain, see Phase 4).
- `site/engine.js`, `editor.js`, `write.js`, `bill.js`, `leanfile.js`, `float.js`, `build.py` (static shell). Fonts: Tiro Devanagari Hindi is already bundled under the SIL OFL and fits Nepali.

**Rewrite or replace (India-specific or broken for Nepali):**
- All data and generated Lean: `Const/*`, `Rules/Part*`, `Acts/*`, `Central/*`, `data/*`, `Findings`, `Charter`, `Refs`.
- `Model/*` (Federation, Emergency, President, Parliament, Sunsets, Hindsight, Amendment-as-Gödel): India's story. Nepal gets its own, small, only after Phase 2.
- `tools/parse_today.py`, `collate_1949.py`, `ocr_scans.ps1`, `align.py`, `acts.py`, `central.py`, `powers.py`, `proposals.py`, `bills.py`, `faults.py`: source-specific. Rewrite on the new reader.
- **Dates.** Reference uses `yyyymmdd` AD. Nepali sources use Bikram Sambat. Store the BS date as printed, plus a checked BS-to-AD table, and make ordering use one of them only.
- **Edit positions are UTF-8 byte offsets.** Devanagari is 3 bytes per letter. A splice at a non-boundary byte would pass `Text.has` and still corrupt the text. Add a proved `Utf8Boundary` check to `Op.run` and to the bill compiler. Also add a grapheme rule (do not cut between a consonant and its matra, virama or ZWJ).
- **Normalisation.** Fix NFC and a policy for ZWJ/ZWNJ and the danda `।` before any hash or edit is made. Apply it identically in Lean, Python and JS.
- All site copy, case pages, charts and prompts: English and India-bound. Rewrite in Nepali with English alongside.
- `prompts/*`: replace with Nepal prompts only if the same agent workflow is used. Otherwise drop.

## Phases

Each phase ends only when its gate passes in CI. Later phases do not start on a failed gate.

### Phase 1: sources and parsing
Work:
1. Reader decided by the trial above: glyph-ID decode first, Tesseract `nep` as the second reading. Still to do: label the other 53 glyphs, handle the minor fonts, and check Hindi (`hin`) against `nep` only if Tesseract's error profile turns out to matter. Still worth trying (a): another official file of the same text (Gazette PDF or Word file) as a third reading.
2. Run the reader on the 10-article set and then the whole document. Compare against the page images.
3. Rule for text entering `data/`: two independent readings must agree line by line. Every disagreement goes to a review list, is settled by looking at the page image, and the resolution is recorded with page number and crop sha256. Final text is never patched to pass a check.
4. Split into Parts, chapters, articles, clauses, schedules. Heading rule: `^N\.?\s*`, numbers must run 1 to 308 in order (this fixes the 304 count, see the trial).
5. Fetch tool writes `data/MANIFEST.json` (URL, how it was fetched, date, sha256, size). Also fetch the base 2072 text and the two amendment texts, because replay needs them.
6. Normalisation policy from the rewrite list.

Gate: 10-article trial reaches 0 unresolved disagreements, all 308 articles are found, schedules are included, and every source has a manifest line.

### Phase 2: amendment replay and Lean proofs with CI
**CI rule (decided 2026-12-11).** CI runs on committed data only and never downloads from government sites. Source PDFs under `sources/` are ignored by git, except the two older ones already tracked (`constitution-ne-2081.pdf`, `constitution-en-2nd-amd.pdf`), which stay tracked. The three Ministry PDFs in `sources/moljpa/` are never in a CI checkout. So Phase 2 must commit the extracted text of the base text and both amendments, together with the source address and sha256 of each PDF it came from, and CI checks the committed text against those recorded hashes, not against the PDFs. A local check against the real PDFs stays a local step.

Work: encode base (2072) text, the two amendments as exact byte edits, and today's text (2081). `Article.ok` proves base plus edits equals today for every article. Add the UTF-8 boundary check. Port the Python replay and the browser engine, and check all three agree. Set up the CI from `build.yml`: `lake build`, `audit.sh`, Python replay, generated files up to date, `agree.mjs`.

Gate: `lake build` green, `Audit.lean` shows no `sorry`, no `native_decide`, no axioms beyond `propext` and the standard set, build time under 2 minutes (measured baseline: 6.7 s for all text without proofs of edits), and a deliberate one-word corruption of the data makes CI fail.

**Phase 2 result (2026-12-11).**
- All pages of all five Ministry PDFs (base 219, first consolidated 219, second consolidated 218, first amendment 1, second amendment 2) are read twice: Kalimati glyph ids and Tesseract 5.4 `nep`. Every disagreement was settled against the page image: `data/readings/*/disagreements.json`, verdicts in `data/verdicts/`. No hunk is open. Odd printed forms (a vowel sign drawn on a dotted circle, सटृा, पुनस्र्थापना) are kept as printed.
- One Phase 1 label was wrong and is fixed: Kalimati glyph 668 is a dotted circle, not the vowel sign े. Seven 2081 pages change, `data/readings/glyph/`, `data/constitution.json`, `data/printed_forms.json`, and the crops were looked at again. The decoder was not patched to hide anything.
- Dates. The first amendment prints 2072-11-16. The second amendment's own page prints 2077-03-18 (zoomed, Devanagari digits `२०७७।०३।१८`). The second consolidated copy prints 2077-03-04 for the same amendment (`२०७७।०३।०४`, zoomed), and so does the Law Commission 2081 header. These cannot be reconciled from the sources in hand. Both are kept. The Lean edit carries the date on the amendment's own page, 20770318. The other date and its source are in `data/amendments.json`. A Gazette issue would settle it.
- Replay (`tools/amend.py` writes `data/edits.json`). Each amendment instruction is in `data/amendments.json`; its new words are cut from the amendment's own reading, never typed. Replay of base plus amendment 1 gives the first consolidated copy in 310 of 318 units exactly. The other eight are listed with their rule in `data/edits.json`: six spaces before the danda, one dotted circle (Article 63), and Article 286's `रहनेछन्` (amendment) against `रहने छन्` (consolidated copy). The second amendment replays to the second consolidated copy except for seven units that differ by a dotted circle, one of them Article 76, which also carries the lost space below. The 2081 text differs from the second consolidated copy in 90 units: 162 edits closed by a printing rule (nasal ङ् for ं, spaces, dashes, doubled vowel signs) and 174 `unexplained` edits that no amendment and no printing rule accounts for. They were all classed against the page images of both copies (`data/classification.json`, `tools/locate.py`, `tools/classify.py`): 152 printing details (118 of them list numbers printed with a full stop in the 2081 text), 2 letter-level spelling differences, 20 that could affect meaning (Article 242 a proviso `तर`/`र`, Article 42 `राज्यका`/`राज्यको`, Article 84 `विशिष्टताका` dropped, Article 286 clauses (5) and (6) worded differently, Article 297 `अर्को`/`अर्का`, Schedule 6 two rows), and 1 reading error in our decoder (fixed, above). Every edit that is not a list number was looked at by eye; 30 of the 118 list-number edits were, the rest were classed by the same rule. The 20 are on one page, `docs/review-2081-vs-ministry.html`, with both page images side by side. Lean does not say which printing is right and nothing here does.
- Amendment 1 quotes the words to replace in Article 84 as `जनसंख्याको`; the base text has `जनसंख्या`. The edit finds the words by the base text. Both forms are in the edit record (`amendment_quotes_old_as`).
- Amendment 2 replaces Schedule 3 with a new picture of the emblem. Replay checks the words and they are the same as before. The picture change cannot be checked by text replay.
- Decoder limit, fixed. The glyph decoder dropped a space glyph after a half-form, which cost one word gap in the second consolidated copy (Article 76, `मन्त्रिपरिषद् गठन`). The rule now keeps the space glyph only inside the listed conjunct pairs (`CONJ` in `tools/glyph_decode.py`) and reads any other as a word gap. All six sources were re-decoded from the cached runs: only that page changed. `data/known_limits.json` keeps the record, marked fixed.
- Proofs: 37 generated Lean modules, `decide +kernel`, `_ok` and `_accounted` for every unit. `lake build` from clean takes 44 s. `Audit.lean` lists 78 theorems; all rest on `propext` at most. A one-letter break of an amendment edit is rejected by the Lean kernel, and 9 of 9 broken cases are rejected by the Python replay. Python, the JavaScript engine and the Lean files agree on all 318 units (`tools/agree.mjs`). A one-word change in a committed reading fails `tools/check_sources.py`.
- Article 274(10) says an amendment takes effect from the date the President authenticates it. News of 18 June 2020 puts authentication of the second amendment on the Thursday that is 2077-03-04, and two printings print 2077-03-04; the amendment's own Ministry page prints 2077-03-18 under a Gazette-publication label. **Applied (Phase 3):** the Lean edit carries `20770304`; `data/amendments.json` keeps `printed_date_bs` 2077-03-18 and records `effective_date_bs` 2077-03-04 with its basis. See `docs/amendment-date.md`.
- CI (`.github/workflows/build.yml`) runs only on committed data. It runs on GitHub in the private repository https://github.com/scuba3198/nepaleansambidhan: the first run (commit d705af4) passed all steps in 1 m 11 s, including `lake build` under the two-minute limit.


**Gazette dates for the second amendment (2026-12-12).** Four Gazette issues are now in `data/MANIFEST.json` as Wayback Machine copies of page scans from `rajpatra.dop.gov.np` (`sources/wayback/`, not committed; not the Department's own files): base text (ref 22517, Khanda 65, Asoj 3 2072, 194 pp), first amendment (22577, Falgun 16 2072 = 2072-11-16, 2 pp), second amendment (24111, Khanda 70, Asar 4 2077 = **2077-03-04**, 3 pp), and a notice of the second-amendment bill (24095, Part 4, Jestha 18 2077 = 2077-02-18, 3 pp).
- The Gazette prints **2077-03-04** for the second amendment. This agrees with the two consolidated printings and with the date the Lean edit carries.
- **No 2077-03-18 issue exists** (stated by the user; this project holds only the four issues above and did not search further).
- The Ministry's `२०७७।०३।१८` on its copy of the amendment is **unexplained**. A possible cause only, not established: the Jestha 18 notice (2077-02-18) is a different date, month and part, so it may have been confused with it. Nothing here shows that it was.
- The Gazette scans are page images and are not yet read. Tesseract is used only to point at which Gazette page holds a passage. It is never evidence. A human reads the crops.


**Gazette comparison pages (2026-12-12).** `docs/gazette-review/` (index.html) puts three printings side by side for each of the 20 open findings: Gazette base text (Wayback page scan, `sources/wayback/22517`), the Ministry consolidated copy, and the 2081 text. It also shows Gazette issues 22577 and 24111 against the Ministry amendment copies. Built by `tools/gazette_review.py`; crop addresses and hashes in `data/gazette_review.json`. Tesseract only pointed at pages (`tools/gazette_find.py`): Art 42 p20, Art 84 p47, Art 242 p125, Art 286 p159, Art 297 p165-166, Schedule 6 p187-188 (table rows chosen by neighbouring lines, flagged `neighbour`).
- All 43 distinct images were read twice, **agent-read, not human-verified**: by the main agent and by one fresh blind subagent (neutral file names, no labels, no first reading). `data/gazette_readings.json`: 32 agree, 11 left open (unreadable marks, or the two readings differ). No finding status was changed and nothing rules which wording is right.
- Places not found or wrong: F10 has no 2081 crop (locator found no page). The 2081 crop for F12 shows the Article 286 heading, not the clause. In the base text Articles 84 and 286 stand in other words than in either later printing (they predate the first amendment). F18 has two Gazette lines with the same words and the pointer cannot say which is meant. In the 22577 and 24111 comparison, the two readers disagree on `अर्का`/`अर्को` in the 2081 crop for F18, so that one is open.
- Agent-read only: the Gazette second amendment pages print `मिति २०७७।०३।०४` in the header and `प्रमाणीकरण मिति: २०७७।३।४`; the first amendment prints `प्रमाणीकरण मिति: २०७२।११।१६`. A person should check these on the images before they are used.


**Gazette comparison, round 2 (2026-12-12).** Fixes marked "FIXED in round 2" on the pages. No finding's status changed. All readings are agent-read, not human-verified.
- F10, F12, F19, F20: the 2081 passage was found by searching the committed 2081 reading text (data/readings/glyph), not Tesseract: F10 pages 153 (lines 28-29) and 154 (lines 2-4), F12 page 154 lines 4-5, F19 page 179 lines 6-8, F20 page 179 lines 28-30. The earlier F12 crop (Article 286 heading) is replaced.
- F18: the finding's edit is at byte 2736 of the 2081 text of Article 297, in clause (5). The Ministry copy's clause (5) (consol2 page 190, lines 12-14) matches the Gazette's clause (5), the first Gazette line (page 166). The Gazette clause (ग) line also has `अर्को`, and both later printings print `अर्को` there, so no finding is on it. This settles which line, not which wording is right. Gazette crops are enlarged 2x from the 1599 px scan (size only, no new detail). Ministry and 2081 crops are at full 300 dpi.
- A fresh blind subagent read the 8 new crops (neutral names, no labels, no first reading): all 8 agree with reader 1 (Gazette `अर्को` in both lines, Ministry `अर्को`, 2081 `अर्का`). The round 1 F18 2081 disagreement is superseded by this clearer crop; the round 1 record is kept in `data/gazette_readings.json`. F18 stays open as a finding.
- Still open: F10's 2081 crop now exists, but the Ministry-side pairing is unchanged. Gazette crops for Schedule 6 (F19, F20) are still placed by neighbouring lines, and the 11 round 1 open readings stand.


### Phase 3: bill language and tests
Work: adapt `Lang/Bill`, `Test`, `Lint`. Keep the keywords as the reference has them, with Nepali quoted text; decide in this phase whether Nepali keywords are worth the parser cost. Write 5 to 10 example bills and 10 or so tests (for example, rights that article 273 emergency powers cannot suspend). Mutation tests from `Tests/Mutation.lean` ported.

Gate: bills compile, wrong quoted text fails with an error naming the clause, tests pass on the real text and flag a change on a sample bill.

**Phase 3 result (2026-12-11).**
- Text a bill applies to: the 2081 Law Commission text, as decided. A bill's day must be on or after 20810500.
- The 20 differences that could affect meaning are **open findings**, not errors (`data/findings.json`, `Nepaleansambidhan/Findings.lean`, both generated by `tools/findings.py` from `data/classification.json`). They fall into 7 groups: Articles 42, 84, 242, 286 (one group of 14, because later edits re-word earlier ones), 297 and two rows of Schedule 6. Each group is placed by byte offsets into the 2081 text, and a theorem per group checks the words really stand there between clean cuts. No theorem says which printing is right.
- A clause that cuts, replaces, inserts at, or strikes a place on a finding compiles and is warned (`warning: clause X: this touches open finding F18 in art:297 ...`). Positions are followed through the bill's own earlier clauses. An article already changed by another bill has no 2081 positions, so every cut in it warns.
- Language (`Nepaleansambidhan/Lang/`): `Bill` (replace, after-insert, strike, add, substitute, strike article, create, `within`; every cut is checked to fall between Devanagari clusters before the kernel sees it, with a friendly error), `Test` (`test name : ...`, `#test Bill`), `Lint` (`#lint Bill`: citations of `धारा N` that dangle, articles still citing a struck article, open findings). Keywords stay English, quoted law is Nepali. Nepali keywords were not worth the parser cost: the drafter's text is the quotation, and the keywords are a dozen words.
- Examples: `Bills/Sample.lean` (amendment bill that breaks one test, as it should), `Bills/Touching.lean` (touches F18), `Bills/Breaking.lean` (removes the right to life from the Article 273(10) list). Tests: `Tests/Rights.lean` (4 tests about Article 273). `Tests/Mutation.lean` has ten `#guard_msgs` cases that fail the build if a refusal or a warning changes. `tools/test_bills.py` compiles six bills for real and checks exit code and message.
- Audit: `implemented_by` is allowed only in `Kernel/Cite.lean` and `Lang/Lint.lean` (elaboration-time readers); `tools/audit.sh` rejects it anywhere else. 94 theorems audited, all on `propext` at most.
- Not done: Nepali keywords, typed rules per article (Phase 5), dangling-reference lint for lists such as `धारा २०, २१`.

### Phase 4: website with browser editor
Work: static build with `site/build.py`. Reading view with Nepali beside English, search, per-article history, and a "write a bill" page that runs the JS engine in the browser. GitHub Pages under `/nepaleansambidhan/`, so every link is relative and there is no CNAME. Nothing is sent anywhere. Bundle the OFL fonts.

Gate: `agree.mjs` passes, the deployed site works with network disabled after load, Nepali renders correctly on a phone-width screen, no external requests, no secrets in the repo.

**Phase 4 result (2026-12-12).**
- Site: `site/` (index.html, app.js, engine.js, style.css), built by `tools/build_site.py` into `_site/` (not committed). Contents by Part, each unit with its history from the 2072 text, exact-word search, sources with sha256, a bill page, and the 20 open findings. Findings are labelled `open`, `agent-read, not human-verified` and `not a proved error`, each with a link to its review page (`review/F01.html` and so on: Gazette, Ministry copy and 2081 crops) and to the page with the Ministry copy against the 2081 text. No finding is called an error anywhere.
- Engine: `site/engine.js` ports `Lang/Bill.lean`, `Test.lean` and `Lint.lean`. It does not run the kernel. `tools/agree_bills.py` compiles every bill of `tools/bill_corpus.py` in Lean (with `#lint`, `#test` and a dump of each changed article) and runs the same text through the engine. They must agree on accepted or refused, the first error, every warning in order, the lint text, the test text and the changed text. Result in CI and locally: see the commit message for the final count. A first corpus did not catch a deliberately broken finding-tracking rule (`z.hi < i` for `z.hi <= i`); cases that cut into text inserted next to a finding were added, and the broken rule is then caught on 5 bills. Browser-only restriction: `create` accepts names like `a273A` or `s10` only.
- Escaping: the page builds elements with `createElement` and text nodes only. `tools/test_site.mjs` renders every route against a stand-in DOM that refuses `innerHTML`, with hostile address, search and bill input, and checks tags, attributes, links, source bans (innerHTML, eval, outside addresses), the Content-Security-Policy, weight and dead links. That test found a real bug (a `null` child printed as text) which is fixed. Checked once by hand in the in-app browser: a bill with `<img onerror>` and `<script>` in the title and new words adds no element.
- Phone: 375 px wide, no horizontal overflow on any of nine routes (measured by script), 44 px tap targets, 16 px inputs. Looked at by eye on three pages.
- Speed (local server, no compression, not a phone network): DOMContentLoaded 120 ms. First load 27 KiB gzipped (html, css, js, index.json); the whole text 75 KiB gzipped, fetched after first paint; history 4 KiB. Lighthouse mobile: accessibility 100, SEO 100; best practices 81 only because localhost is not HTTPS.
- Offline: with the server stopped after load, reading, history, search and bill checking all work. The review pages are separate documents and need the network.
- Font (2026-12-12, approved): Noto Sans Devanagari v2.007 from the official notofonts/devanagari release, fetched with certificate checks on; zip and font sha256 in `data/MANIFEST.json` (`fonts`). Regular and Bold subset to the 179 characters the site can show, woff2, 32.3 and 33.7 KB, committed in `site/fonts/` and checked in CI (`tools/subset_font.py --check`). All 693 distinct words of Articles 42, 84, 242, 286, 297 and Schedule 6 shape identically in the subset and the full font (HarfBuzz, advances and offsets), no .notdef. Looked at by eye at 375 px: conjuncts, matras, half letters, reph and digits are right. First load gzipped: 26.8 KiB without fonts, 58.4 KiB with Regular, 91.3 KiB with both (Bold loads for bold headings). The dotted circle plus vowel sign in Article 297(4) is the printed form kept from the source, not a font fault. U+2192 (an arrow in UI text) is not in the font and falls back to the device.
- Not done: the English text beside the Nepali, an editor with syntax colouring, deploy to Pages (the workflow exists and deploys only when the repository variable `DEPLOY_PAGES` is `true`; Pages is not switched on here).

### Phase 5: rules and faults
Work: typed rules per article, each tied to a quote and a position and checked by `Reading.quotes`. A fault is either a **candidate** (a heuristic hit shown as "worth a look") or **proved** (a Lean theorem). The word "error" appears only on proved ones. Candidates to try first: references to a missing article or clause, deadlines that contradict each other, terms defined twice, mentions of the repealed Interim Constitution 2063.

Gate: each proved fault ships with its theorem, each candidate is labelled as one, and the site never uses "error" for a candidate.

### Phase 6: cross-references in other Nepali Acts
Work: pick a bounded first set (for example 20 Acts that cite the Constitution), fetch each with address and sha256, and read them with the Phase 1 reader (many will be in legacy fonts, so budget for that). Extract references to articles and check they point at an article that exists and still says what is cited. Check the site's terms before any bulk fetch, and fetch slowly.

Gate: every reference is classed as resolves, resolves to changed text, or dangling, and each class has a Lean or Python check that anyone can rerun.

## Main risks

1. **Reading the PDF.** Reduced, not gone. On 5 pages the glyph decode and Tesseract agree on 96.6% of words and I settled the rest by eye. It is untested on the other 178 pages and 53 glyphs are unlabelled. The reference text is reviewed only by me so far.
2. **Base and amendment sources.** Replay needs the 2072 gazette text and the two amendment Acts. Their addresses are not yet found. If only the consolidated text exists, Phase 2 shrinks to "today's text is internally recorded" and must say so.
3. **TLS on the source host.** Handshake failed with defaults. Hashes still pin content, but the manifest must say how each file was fetched.
4. **Grapheme and normalisation bugs** in Devanagari edits. Handled by the Phase 1 policy and the Phase 2 boundary proof.
5. **Scale of the reference.** About 16,000 lines of Lean there. Nepal's text is much smaller, so copy the machinery and none of the content.

## Decisions for you

- Tesseract and `nep` model: installed (decision made).
- Please check the five pages in `trial/compare.html` against the images before we treat the reference text as settled.
- Dates (decided): store BS exactly as printed, and show AD beside it. AD comes from a checked conversion table, never from search results (they disagreed on the amendment dates). The BS string is the stored value and the AD is derived.
- Folder rename: done, the folder is `nepaleansambidhan`.
- Base text and amendments (decided): use the Ministry of Law copies in `sources/moljpa/`. Gazette scans replace them only if you can fetch them from `rajpatra.dop.gov.np`.
