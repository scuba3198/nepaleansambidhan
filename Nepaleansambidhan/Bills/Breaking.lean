import Nepaleansambidhan.Lang.Lint
import Nepaleansambidhan.Tests.Rights
/-! A bill that removes the protection of the right to life from the list in Article 273(10). It compiles, because it is well formed.
`#test` then reports the tests it would break, which nobody had to look for. -/
namespace Sambidhan

bill BillC "संविधान (पाँचौँ संशोधन) विधेयक, २०८२ (नमूना: परीक्षा तोड्ने)" at 20820101 where
  clause "२" in a273 replace "तर धारा १६, धारा १७ को उपधारा (२) को खण्ड (ग) र (घ), " with "तर "

#lint BillC
#test BillC

end Sambidhan
