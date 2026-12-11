import Nepaleansambidhan.Lang.Test
/-! Tests about the Constitution as the Law Commission prints it (भाद्र २०८१). A test is a yes-or-no question that must hold now.
`#test BillX` asks every test again inside a bill. -/
namespace Sambidhan

/-- Article 273(10): the right to a constitutional remedy and to habeas corpus cannot be suspended in an emergency. -/
test remedy_is_spared : a273.speaks now law!"संवैधानिक उपचारको हक र बन्दी प्रत्यक्षीकरणको उपचार प्राप्त गर्ने हक निलम्बन गरिने छैन"

/-- Article 273(10): the right to life (Article 16) is on the list of rights an emergency cannot suspend. -/
test life_is_spared : a273.speaks now law!"तर धारा १६, धारा १७ को उपधारा (२) को खण्ड (ग) र (घ)"

/-- Article 273(10): the right against torture (Article 22) is on that list. -/
test torture_is_barred : a273.speaks now law!"धारा २०, २१, २२, २४"

/-- Article 273(3): an emergency order goes to both Houses of the Federal Parliament within one month. -/
test one_month_to_parliament : a273.speaks now law!"एक महीनाभित्र अनुमोदनका लागि संघीय संसदका दुवै सदनमा पेश गरिनेछ"

end Sambidhan
