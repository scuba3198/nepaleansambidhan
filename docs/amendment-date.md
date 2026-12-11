# Which date for the second amendment, and what Article 274 says

## Article 274 (भाद्र २०८१ text, page 148, clause (10))

> राष्ट्रपतिले उपधारा (९) बमोजिम पेश भएको विधेयक प्राप्त भएको पन्ध्रदिन भित्र प्रमाणीकरण गर्नेछ र प्रमाणीकरण भएको मिति देखि संविधान संशोधन हुनेछ ।

An amendment takes effect **from the date it is authenticated** (प्रमाणीकरण) by the President, not from the date the Gazette prints it. The second amendment's own text also says (clause 1(2)) `यो संशोधन तुरुन्त प्रारम्भ हुनेछ` (it starts at once). So the date an edit should carry in the history is the authentication date.

## What the sources print

| Source | Printed | Label on the page |
|---|---|---|
| Ministry copy of the amendment itself (`sources/moljpa/4-...`) | `२०७७।०३।१८` | `राजपत्रमा प्रकाशित मिति` (Gazette publication date) |
| Ministry consolidated copy with the second amendment (`5-...`), page 1 | `२०७७।०३।०४` | beside the title `नेपालको संविधान (दोस्रो संशोधन), २०७७` |
| Law Commission text भाद्र २०८१, page 1 | `२०७७।०३।०४` | same |

## Outside evidence (news, not an official record)

- The Himalayan Times, 18 June 2020, 6:44 pm: the President "has authenticated" the bill, citing Article 274(10) ([article](https://thehimalayantimes.com/ampArticle/273066)). It gives no separate date for the act itself.
- Ratopati, dated 19 June 2020: the amendment "has been published in Nepal Gazette on Thursday" and comes into force immediately ([article](https://english.ratopati.com/story/13605)). The page gives a weekday, not a calendar date.
- The National Assembly passed the bill on 18 June 2020 (same Ratopati article); the House passed it on 13 June 2020 ([Himalayan Times](https://thehimalayantimes.com/ampArticle/272766)).

## Converting the Bikram Sambat dates

Using the `nepali-datetime` 1.0.8.5 table (a third-party table, not an official one; the plan asks for a checked table, so this is one check, not the final one):

| BS | AD | Weekday |
|---|---|---|
| 2077-03-04 | 2020-06-18 | Thursday |
| 2077-03-18 | 2020-07-02 | Thursday |

2077-03-04 is the Thursday of the news reports, 18 June 2020. 2077-03-18 is a Thursday two weeks later, and the reports of 18 and 19 June already say the amendment was authenticated and published.

## Is `०३।१८` a typo for `०३।०४`?

Not shown, but unlikely to be a one-key slip: both digits of the day differ (`१८` against `०४`). What the evidence shows:

1. Two printings (the Ministry's consolidated copy and the Law Commission text) print 2077-03-04.
2. News of 18 and 19 June 2020 puts authentication and Gazette publication on the Thursday that is 2077-03-04.
3. 2077-03-18 falls after the amendment was reported as in force.
4. The amendment's own page labels its date as the Gazette publication date, which is a different event from authentication, and the Ministry copy is not a Gazette scan. A Gazette issue would settle it.

## Recommendation

Use **2077-03-04 (`20770304`)** for the second amendment's edit in Lean. Article 274(10) makes authentication the moment the amendment takes effect, and every source that is not the page of the Ministry's amendment copy puts that on 2077-03-04. Keep `2077-03-18` in `data/amendments.json` as the date printed on that page, with its label.

Applied: `tools/amend.py` now has `"amd2": 20770304` and `"print2": 20770304`. `data/amendments.json` keeps `printed_date_bs` 2077-03-18 (the date on the amendment's own page, under a Gazette-publication label) and adds `effective_date_bs` 2077-03-04 with its basis. `tools/test_replay.py` now uses `20770318` as its deliberately wrong day. Replay, the Lean proofs and `tools/agree.mjs` pass unchanged.

Not tested: the first amendment prints `२०७२।११।१६` under the same Gazette label; whether that is its authentication date was not checked.
