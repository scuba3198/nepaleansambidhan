import Nepaleansambidhan.Lang.Lint
/-! What the bill language must refuse, and what it must warn about. Adapted in spirit from Leanvidhan `Tests/Mutation.lean`.
`#guard_msgs` makes the build fail if a message here is missing or changes. -/
namespace Sambidhan

-- words that are not in the article: refused, and the error names the clause
/-- error: clause ७: article a273 has no such words. Nearest: -/
#guard_msgs (substring := true) in
bill M1 "wrong words" at 20820101 where
  clause "७" in a273 replace "एक महीनाभित्री" with "पन्ध्र दिनभित्र"

-- words that are there twice: refused
/-- error: clause ३: these words are in article a273 -/
#guard_msgs (substring := true) in
bill M2 "ambiguous words" at 20820101 where
  clause "३" in a273 replace "राष्ट्रपतिले" with "प्रधानमन्त्रीले"

-- a quotation that ends just after a virama, inside a letter cluster: refused before the kernel sees it
/-- error: clause ४: the quoted words begin or end inside a Devanagari letter cluster -/
#guard_msgs (substring := true) in
bill M3 "cut inside a cluster" at 20820101 where
  clause "४" in a297 replace "्बन्धी" with "x"

-- a day before the text it amends
/-- error: a bill is written against the text of भाद्र २०८१ -/
#guard_msgs (substring := true) in
bill M4 "too early" at 20770304 where
  clause "१" in a273 replace "एक महीनाभित्र" with "पन्ध्र दिनभित्र"

-- an article that is not there
/-- error: Unknown identifier `a999` -/
#guard_msgs (substring := true) in
bill M5 "no such article" at 20820101 where
  clause "१" in a999 replace "क" with "ख"

-- an edit away from every open finding: no warning at all
#guard_msgs in
bill M6 "quiet" at 20820101 where
  clause "२" in a273 replace "एक महीनाभित्र" with "पन्ध्र दिनभित्र"

-- an edit on an open finding: warned, and the warning names the finding and the article
/-- warning: clause २: this touches open finding F18 in art:297. -/
#guard_msgs (substring := true) in
bill M7 "touches F18" at 20820101 where
  clause "२" in a297 replace "अर्का" with "अर्को"

-- an edit that overlaps part of the 14-finding group in Article 286: one warning for the group
/-- warning: clause ५: this touches open finding F04 to F17 in art:286. -/
#guard_msgs (substring := true) in
bill M8 "touches the Article 286 group" at 20820101 where
  clause "५" in a286 replace "संविधान प्रारम्भ हुँदाका बखत" with "संविधान प्रारम्भ भएका बखत"

-- striking a whole article that has findings touches them
/-- warning: clause १: this touches open finding F03 in art:242. -/
#guard_msgs (substring := true) in
bill M9 "strike 242" at 20820101 where
  clause "१" strike a242

-- two clauses in one article: the second is placed with the first clause's shift taken into account
/-- warning: clause २: this touches open finding F18 in art:297. -/
#guard_msgs (substring := true) in
bill M10 "shifted" at 20820101 where
  clause "१" in a297 replace "(१) यो संविधान" with "(१क) अतिरिक्त शब्दहरू समेत (१) यो संविधान"
  clause "२" in a297 replace "अर्का" with "अर्को"

-- the finding table itself
example : findings.length = 20 := findings_count

end Sambidhan
