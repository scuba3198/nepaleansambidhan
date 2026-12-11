# Writing a bill

Adapted from Leanvidhan (Apache 2.0). A bill is Lean code. If it compiles, every clause found its words in the text and the kernel has checked that the amended articles are what the clauses make them.

```lean
import Nepaleansambidhan
namespace Sambidhan

bill BillA "संविधान (तेस्रो संशोधन) विधेयक, २०८२" at 20820101 where
  clause "२" in a273 replace "एक महीनाभित्र" with "पन्ध्र दिनभित्र"

#lint BillA   -- dangling citations, open findings touched
#test BillA   -- which tests would no longer hold

end Sambidhan
```

* The day is Bikram Sambat, `yyyymmdd`, and cannot be before `20810500`: a bill is written against the Law Commission text of भाद्र २०८१.
* Article names: `a273` is Article 273, `s6` is Schedule 6, `preamble` is the preamble.
* Clause forms: `in aN replace "x" with "y"`, `in aN after "x" insert "y"`, `in aN strike "x"`, `in aN add "y"`, `in aN substitute "y"`, `strike aN`, `create aNA "शीर्षक" "text"`. `within "w"` limits a search to what follows `w`.
* Quotations must match the 2081 text byte for byte. Wrong words, or words found twice, stop the bill and the error names the clause and shows the nearest words. A quotation or insertion that starts or ends inside a Devanagari cluster (a consonant with its vowel sign, virama or joiner) is refused.
* **Open findings.** In 20 places the 2081 wording differs from the Ministry's consolidated copy in a way that could affect meaning (`data/findings.json`, review page `docs/review-2081-vs-ministry.html`). They are open questions, not errors; nothing says which printing is right. A clause that touches one of them compiles and carries a warning that names the finding.
* Tests: `test name : aN.speaks now law!"words"`, in `Nepaleansambidhan/Tests/`. `#test Bill` asks every test again inside the bill.
