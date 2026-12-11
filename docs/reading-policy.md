# Reading policy

1. The glyph reading is the text. Tesseract is a check, never a source of text.
2. Both readings are normalised before comparison by `tools/norm.py`: NFC, ZWJ and ZWNJ dropped, `:` read as visarga, all dashes as `-`, whitespace collapsed, footnote marker symbols ignored.
3. A disagreement is closed only by looking at the page image crop. The verdicts are `g` (glyph reading matches the page) and `s` (the page prints an odd form, kept as printed). A verdict `t` or `b` means the decoder is wrong. Then the decoder is fixed and the reading rebuilt. Text is never patched by hand. `tools/finalize.py` refuses to run while any hunk lacks a verdict or has `t` or `b`.
4. Tesseract errors are systematic. It drops commas, ँ, ं and ृ, confuses भौ and भी, and confuses ऋ and त्र. It cannot read the small print in Schedules 5 to 9, so those pages were checked against the page images directly.
5. Hunk ids (`PPP-NN`) depend on the decoder output. After any decoder change, rebuild the hunks and re-check the verdict mapping.
