import Nepaleansambidhan.Lang.Lint
import Nepaleansambidhan.Tests.Rights
/-! A first bill, to show the language. Not a proposal: the words are made up.

Article 273(3) says a state-of-emergency order goes to both Houses within one month (`एक महीनाभित्र`). This bill makes it fifteen days.
It touches no open finding, and it breaks one test: `one_month_to_parliament` says exactly the thing the bill changes. `#test` reports that without anyone looking for it. -/
namespace Sambidhan

bill BillA "संविधान (तेस्रो संशोधन) विधेयक, २०८२ (नमूना)" at 20820101 where
  clause "२" in a273 replace "एक महीनाभित्र" with "पन्ध्र दिनभित्र"

#lint BillA
#test BillA

end Sambidhan
