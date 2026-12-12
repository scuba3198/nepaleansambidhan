# Nepaleansambidhan

The Constitution of Nepal as Lean 4 code, with its two amendments replayed as exact edits, a way to write bills against it, and a [static site](https://scuba3198.github.io/nepaleansambidhan/).

**This is not an official text and not legal advice.** For the law, use the Nepal Gazette and a lawyer. This project is not connected with the Government of Nepal.

## The 20 differences are unverified

The Law Commission's 2081 text and the Ministry of Law's consolidated copy differ in 20 places in a way that could affect meaning. They are listed as **open findings** in [`data/findings.json`](data/findings.json) and on the [site](https://scuba3198.github.io/nepaleansambidhan/#/findings).

- **No person has verified them.** They rest on Ministry of Law copies and on Wayback Machine copies of Gazette page scans that an AI agent read. No Gazette has been checked by a human.
- The Ministry copies are Word-made PDFs from moljpa.gov.np. They are not Gazette scans.
- The Wayback scans are archived copies of pages from `rajpatra.dop.gov.np`, not files received from the Department of Printing.
- The base Gazette of 2072 predates both amendments, so it cannot settle wording that an amendment changed.
- A finding does not say which printing is right. It is not a proved error.

You can help check them: see [CONTRIBUTING.md](CONTRIBUTING.md). A correction is accepted only with a source image.

## What Lean proves, and what it does not

Lean proves that the recorded 2072 text plus the recorded edits gives the recorded 2081 text, unit by unit. It does **not** prove that any of those recorded texts matches what was printed. That depends on how the PDFs were read, and the readings were settled by an AI agent looking at page images.

The edits include the two amendments and also the printing differences between copies, some of which no amendment explains. The open findings are among those.

## What is here

| Part | What it does | Details |
|---|---|---|
| Text | 35 Parts, 308 Articles and 9 Schedules in `data/constitution.json`. Each page was read twice: from the PDF's glyph ids and with Tesseract `nep`. | [docs/reading-policy.md](docs/reading-policy.md) |
| History | 2072 base text, two amendments and the printing differences as byte edits, checked by Lean, Python and JavaScript. | [PLAN.md](PLAN.md), Phase 2 |
| Bills | Write a bill against the 2081 text. Wrong quotations do not compile. A bill that touches an open finding is warned. | [docs/writing-bills.md](docs/writing-bills.md) |
| Site | Read, search, see each article's history, and check a bill in your browser. Nothing you type is sent anywhere. | `site/`, `tools/build_site.py` |

The second amendment's date is recorded as 2077-03-04. The Ministry's copy of the amendment prints 2077-03-18, and that is unexplained: [docs/amendment-date.md](docs/amendment-date.md).

## Build

```
lake build                     # the proofs
python tools/build_site.py     # the site, into _site/
```

CI (`.github/workflows/build.yml`) lists every check. It runs on committed data only and downloads nothing from government sites.

The source PDFs from the Ministry and the Wayback page scans are not in the repository. `data/MANIFEST.json` records each source's address and sha256. Reading them again needs those files, Tesseract 5.4 and `tools-cache/tessdata/nep.traineddata`:

```
python tools/glyph_read.py     # data/readings/glyph/
python tools/ocr.py 1 183      # scratch/ocr
python tools/compare.py && python tools/sheets.py
python tools/finalize.py       # fails while any disagreement is open
python tools/parse.py glyph    # data/constitution.json
```

## Rules

- No legal text is hand-edited to force a match. A typo in a source stays in the reading.
- Every source has its address and sha256 in `data/MANIFEST.json`.
- Nothing is called a legal error unless Lean proves it.

## Credit

Built from [Leanvidhan](https://github.com/Kuberwastaken/leanvidhan) by Kuber Mehta (Apache 2.0). See [NOTICE](NOTICE) and [CITATION.cff](CITATION.cff). The site bundles Noto Sans Devanagari (SIL OFL 1.1).
