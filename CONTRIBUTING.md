# Contributing

The most useful help is a person looking at printed pages. You need to read Nepali. You do not need to program.

## One rule for corrections

**A correction is accepted only with a source image.** Attach a photo or scan that shows the words, and say which publication and page it is from. A correction from memory, from another website's typed text, or from an AI reading is not accepted.

Do not edit legal text in a pull request. The text in `data/` comes from recorded readings, and CI rejects a hand-changed reading. Open an issue with the image and the change will be made from it.

## What needs checking

| Task | Where |
|---|---|
| Compare the crops on the review pages with the Gazette page images | [Review pages](https://scuba3198.github.io/nepaleansambidhan/review/index.html) and the issue about crops |
| Check the three Gazette date lines | the issue about date lines |
| Send photos of the printed Gazette | the issue about photos |

All three are in the [open issues](https://github.com/scuba3198/nepaleansambidhan/issues). Report a result even when the reading is correct: "I compared F03 and it matches" is useful.

For each thing you checked, write:

1. The finding or line (for example `F03`, or "Gazette issue 24111, page 3").
2. What the image shows, typed in Devanagari, exactly as printed. Keep odd spellings.
3. Whether the recorded reading matches.

## Before you upload a photo

- Images in issues are public.
- Only upload photos you took yourself or are allowed to share.
- Turn off location tagging, and keep faces, names written by hand and library cards out of the frame.

## Code changes

Open a pull request. CI runs on it with a read-only token and no secrets. A first-time contributor's pull request waits for the maintainer to approve the run.
