import Nepaleansambidhan.Lang.Lint
import Nepaleansambidhan.Tests.Rights
/-! A bill that cuts through a place where the 2081 text and the Ministry copy differ. Article 297 has `अर्का` in the 2081 text where the Ministry copy
has `अर्को` (finding F18). The bill compiles. It is warned, and `#lint` and `#test` list the finding. -/
namespace Sambidhan

bill BillB "संविधान (चौथो संशोधन) विधेयक, २०८२ (नमूना: खुला निष्कर्षलाई छुने)" at 20820101 where
  clause "२" in a297 replace "अर्का" with "अर्को"

#lint BillB
#test BillB

end Sambidhan
