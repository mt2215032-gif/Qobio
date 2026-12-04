"""User-facing strings for assistant responses, in Egyptian Arabic and English."""

from typing import Any

_M: dict[str, dict[str, str]] = {
    # ---- generic
    "unclear": {
        "en": "I'm not sure what you need yet. Choose one of these, or rephrase your request:",
        "ar": "مش متأكد إنت محتاج إيه بالظبط. اختار حاجة من دول، أو اكتب طلبك بشكل تاني:",
    },
    "failed": {
        "en": "Part of this request failed ({step}), so I stopped instead of giving you an incomplete answer. Please try again.",
        "ar": "جزء من الطلب ده فشل ({step})، فوقفت بدل ما أديك إجابة ناقصة. جرّب تاني لو سمحت.",
    },
    "timeout": {
        "en": "This request took longer than allowed, so it was stopped. Try a narrower question.",
        "ar": "الطلب ده خد وقت أكتر من المسموح فاتوقف. جرّب سؤال أضيق.",
    },
    "platform_help": {
        "en": "Here is what I can do today. Calculations come from your own data; I tell you when something can't be computed.",
        "ar": "ده اللي أقدر أعمله دلوقتي. الحسابات كلها من بياناتك إنت، ولو حاجة مش ممكن تتحسب هقولك.",
    },
    # ---- business needs-input
    "workspace_required": {
        "en": "Create a business workspace and upload a sales file first.",
        "ar": "اعمل مساحة عمل للبيزنس وارفع ملف المبيعات الأول.",
    },
    "workspace_choice": {
        "en": "You have more than one business workspace. Which one should I use?",
        "ar": "عندك أكتر من مساحة عمل. أستخدم أنهي واحدة؟",
    },
    "dataset_required": {
        "en": "Upload a sales file (CSV or Excel) to “{workspace}” so I can analyse real numbers. I need at least a date and either a sales total or quantity and price.",
        "ar": "ارفع ملف مبيعات (CSV أو Excel) في «{workspace}» عشان أحلل أرقام حقيقية. محتاج على الأقل تاريخ، وإجمالي البيع أو الكمية والسعر.",
    },
    "mapping_required": {
        "en": "Before I analyse “{file}”, confirm which column is which. Some columns could not be identified with confidence.",
        "ar": "قبل ما أحلل «{file}»، أكّد كل عمود بيمثل إيه. في أعمدة مقدرتش أحددها بثقة.",
    },
    "scenario_params_required": {
        "en": "Tell me the change as a percentage, for example “what if I raise prices 10% and sales drop 5%”, or use the scenario form.",
        "ar": "قولّي التغيير بنسبة مئوية، مثلًا «لو زودت الأسعار 10% والمبيعات قلت 5%»، أو استخدم نموذج السيناريو.",
    },
    # ---- business summaries (template)
    "overview_summary": {
        "en": "From {start} to {end}, revenue was {revenue} {currency} across {transactions} transactions (average {avg} {currency}).",
        "ar": "من {start} لـ {end}، الإيرادات كانت {revenue} {currency} في {transactions} عملية بيع (متوسط {avg} {currency}).",
    },
    "overview_change": {
        "en": " Revenue in {current} changed {change}% compared with {previous}.",
        "ar": " إيرادات {current} اتغيرت {change}% مقارنة بـ {previous}.",
    },
    "overview_profit": {
        "en": " Gross profit was {gross} {currency} (gross margin {margin}%).",
        "ar": " مجمل الربح كان {gross} {currency} (هامش {margin}%).",
    },
    "overview_no_profit": {
        "en": " Profit can't be calculated because the file has no usable cost data.",
        "ar": " مش ممكن أحسب الربح لأن الملف مفيهوش بيانات تكلفة صالحة.",
    },
    "overview_recs": {
        "en": " I found {n} point(s) worth acting on below.",
        "ar": " لقيت {n} نقطة تستاهل تتعمل عليها تحت.",
    },
    "forecast_summary": {
        "en": "Expected revenue for {period}: about {value} {currency} (likely range {low}–{high}). Method: {method}, chosen because it had the lowest error when tested on the last {h} {granularity}s.",
        "ar": "الإيراد المتوقع لـ {period}: حوالي {value} {currency} (المدى المحتمل {low}–{high}). الطريقة: {method}، اخترناها لأنها كان عندها أقل خطأ لما اختبرناها على آخر {h} {granularity}.",
    },
    "forecast_rejected": {
        "en": "I can't make a reliable forecast from this data: {reason}",
        "ar": "مقدرش أعمل توقع موثوق من البيانات دي: {reason}",
    },
    "scenario_summary": {
        "en": "Using {basis_start}–{basis_end} as the baseline, revenue would go from {base_rev} to {new_rev} {currency} ({rev_pct}%).",
        "ar": "باستخدام الفترة من {basis_start} لـ {basis_end} كأساس، الإيرادات هتبقى {new_rev} بدل {base_rev} {currency} ({rev_pct}%).",
    },
    "scenario_profit": {
        "en": " Gross profit would go from {base_gp} to {new_gp} {currency}.",
        "ar": " ومجمل الربح هيبقى {new_gp} بدل {base_gp} {currency}.",
    },
    "scenario_break_even": {
        "en": " With this price change, sales volume could fall by up to {be}% before gross profit drops below today's level.",
        "ar": " مع تغيير السعر ده، الكمية المباعة ممكن تقل لحد {be}% قبل ما مجمل الربح ينزل عن مستواه الحالي.",
    },
    "quality_summary": {
        "en": "“{file}” has {rows} rows and {cols} columns. I found {warnings} warning(s) and {infos} note(s).",
        "ar": "«{file}» فيه {rows} صف و{cols} عمود. لقيت {warnings} تحذير و{infos} ملاحظة.",
    },
    # ---- career
    "role_required": {
        "en": "Which role are you aiming for? Choose one, or set a target role in your career profile.",
        "ar": "إنت بتستهدف أنهي دور؟ اختار واحد، أو حدد الدور المستهدف في ملفك المهني.",
    },
    "skills_required": {
        "en": "Rate your current skills first (it takes a minute). Without them, every skill would look missing.",
        "ar": "قيّم مهاراتك الحالية الأول (هتاخد دقيقة). من غيرها كل المهارات هتبان ناقصة.",
    },
    "gap_summary": {
        "en": "For {role}, you meet {met} of {total} listed skills; readiness is {readiness}% by Qubico's weighted checklist. Top priorities: {top}.",
        "ar": "لدور {role}، إنت مستوفي {met} من {total} مهارة؛ الجاهزية {readiness}% حسب قائمة Qubico الموزونة. أهم الأولويات: {top}.",
    },
    "gap_none": {
        "en": "For {role}, you already meet every listed skill at the target level.",
        "ar": "لدور {role}، إنت مستوفي كل المهارات المطلوبة بالمستوى المستهدف.",
    },
    "plan_created": {
        "en": "I created a {n}-step learning plan for {role}, ordered by priority. Mark steps as done from your Career page.",
        "ar": "عملتلك خطة تعلم من {n} خطوة لدور {role}، مترتبة حسب الأولوية. علّم على الخطوات اللي خلصتها من صفحة المسار المهني.",
    },
    "plan_existing": {
        "en": "You already have an active plan for {role}: {done} of {total} steps done.",
        "ar": "عندك خطة نشطة لدور {role}: خلصت {done} من {total} خطوة.",
    },
    "plan_other_role": {
        "en": "You have an active plan for {current}. Replace it with a new plan for {role}? Your old plan will be archived, not deleted.",
        "ar": "عندك خطة نشطة لدور {current}. تحب أستبدلها بخطة جديدة لدور {role}؟ الخطة القديمة هتتأرشف، مش هتتمسح.",
    },
    "opportunities_summary": {
        "en": "Live search for jobs and scholarships is not connected in this version, so I won't list openings I can't verify. You are tracking {n} opportunity(ies); {soon} have deadlines in the next 14 days.",
        "ar": "البحث المباشر عن الوظايف والمنح مش متوصل في النسخة دي، فمش هعرض فرص مقدرش أتأكد منها. إنت متابع {n} فرصة، منهم {soon} آخر ميعاد للتقديم فيهم خلال 14 يوم.",
    },
    "not_available": {
        "en": "{feature} isn't available in Qubico yet. Here is what you can do now instead:",
        "ar": "{feature} لسه مش متاح في Qubico. ده اللي تقدر تعمله دلوقتي بدل كده:",
    },
    "guidance_template": {
        "en": "Qubico currently has detailed skill plans for these roles. Pick the one closest to your interests to see what it needs and how ready you are.",
        "ar": "Qubico عنده دلوقتي خطط مهارات تفصيلية للأدوار دي. اختار الأقرب لاهتماماتك عشان تشوف محتاج إيه وجاهزيتك قد إيه.",
    },
    # ---- section titles
    "t_metrics": {"en": "Key figures", "ar": "أهم الأرقام"},
    "t_trend": {"en": "Revenue by period", "ar": "الإيرادات حسب الفترة"},
    "t_products": {"en": "Top products", "ar": "أفضل المنتجات"},
    "t_profit": {"en": "Profitability", "ar": "الربحية"},
    "t_inventory": {"en": "Inventory movement", "ar": "حركة المخزون"},
    "t_recs": {"en": "Recommendations", "ar": "التوصيات"},
    "t_limits": {"en": "Limitations and assumptions", "ar": "حدود التحليل والافتراضات"},
    "t_next": {"en": "Next steps", "ar": "الخطوات الجاية"},
    "t_forecast": {"en": "Forecast", "ar": "التوقع"},
    "t_backtest": {"en": "How the method was chosen", "ar": "إزاي اخترنا الطريقة"},
    "t_scenario": {"en": "Scenario result", "ar": "نتيجة السيناريو"},
    "t_assumptions": {"en": "Your assumptions", "ar": "افتراضاتك"},
    "t_quality": {"en": "Data-quality findings", "ar": "ملاحظات جودة البيانات"},
    "t_gap": {"en": "Skill gaps", "ar": "فجوات المهارات"},
    "t_plan": {"en": "Learning plan", "ar": "خطة التعلم"},
    "t_opps": {"en": "Your tracked opportunities", "ar": "الفرص اللي بتتابعها"},
    "t_options": {"en": "Choose", "ar": "اختار"},
    "t_capabilities": {"en": "What Qubico can do", "ar": "Qubico يقدر يعمل إيه"},
    "t_roles": {"en": "Roles with skill plans", "ar": "أدوار ليها خطط مهارات"},
    # ---- limitations
    "lim_net_profit": {
        "en": "Net profit is not calculated: operating expenses (rent, salaries, utilities) are not in a sales file.",
        "ar": "صافي الربح مش محسوب: المصاريف التشغيلية (إيجار، مرتبات، كهرباء) مش موجودة في ملف المبيعات.",
    },
    "lim_newer_unmapped": {
        "en": "Results use “{used}”. The newer file “{pending}” is waiting for you to confirm its columns.",
        "ar": "النتايج دي من «{used}». الملف الأحدث «{pending}» مستني تأكيد الأعمدة.",
    },
    "lim_excluded": {
        "en": "{n} row(s) were excluded because the date or amount could not be read.",
        "ar": "اتشال {n} صف لأن التاريخ أو المبلغ مكانش مقروء.",
    },
    "lim_duplicates": {
        "en": "{n} identical row(s) were kept; if they are accidental copies, totals are overstated.",
        "ar": "اتساب {n} صف متكرر زي ما هو؛ لو دول نسخ بالغلط، الإجماليات هتبقى أعلى من الحقيقة.",
    },
    "lim_partial_profit": {
        "en": "Cost is missing for some rows; profit covers {pct}% of rows only.",
        "ar": "التكلفة ناقصة في بعض الصفوف؛ الربح محسوب على {pct}% من الصفوف بس.",
    },
    "lim_revenue_derived": {
        "en": "Revenue was calculated as quantity × unit price because the file has no total column.",
        "ar": "الإيرادات اتحسبت كـ الكمية × سعر الوحدة لأن الملف مفيهوش عمود إجمالي.",
    },
    "lim_no_inventory": {
        "en": "Inventory analysis needs product and quantity columns and at least 4 weeks of data.",
        "ar": "تحليل المخزون محتاج أعمدة المنتج والكمية وبيانات 4 أسابيع على الأقل.",
    },
    "lim_self_reported": {
        "en": "Skill levels are self-reported; the role checklist is Qubico's curated guidance, not a validated test.",
        "ar": "مستوى المهارات من تقييمك الشخصي، وقائمة الدور إرشادات من Qubico مش اختبار معتمد.",
    },
    "lim_no_search": {
        "en": "No live job or scholarship search is connected. Add opportunities you find with their official link to track deadlines.",
        "ar": "مفيش بحث مباشر عن وظايف أو منح متوصل. ضيف الفرص اللي بتلاقيها برابطها الرسمي عشان تتابع المواعيد.",
    },
    "lim_scenario": {
        "en": "This is arithmetic on your assumptions, not a prediction. Price changes usually affect how much customers buy.",
        "ar": "ده حساب على افتراضاتك، مش توقع. تغيير السعر غالبًا بيأثر على الكمية اللي الزباين بتشتريها.",
    },
    "lim_llm_rejected": {
        "en": "An AI-written explanation was discarded because it contained figures not found in the analysis; the summary above is generated directly from the computed results.",
        "ar": "اتلغى شرح مكتوب بالذكاء الاصطناعي لأنه كان فيه أرقام مش موجودة في التحليل؛ الملخص اللي فوق متولد مباشرة من النتايج المحسوبة.",
    },
    "lim_forecast_history": {
        "en": "Forecasts use past revenue only; they do not know about promotions, price changes, holidays such as Ramadan, or market shocks unless those repeat in the history.",
        "ar": "التوقع مبني على الإيرادات اللي فاتت بس؛ ميعرفش عن العروض أو تغيير الأسعار أو مواسم زي رمضان إلا لو اتكررت في البيانات.",
    },
    "lim_forecast_estimate": {
        "en": "Treat the forecast as a planning estimate, not a guaranteed outcome.",
        "ar": "اعتبر التوقع تقدير للتخطيط، مش نتيجة مضمونة.",
    },
    # ---- actions
    "a_create_workspace": {"en": "Create a workspace", "ar": "اعمل مساحة عمل"},
    "a_upload": {"en": "Upload a sales file", "ar": "ارفع ملف مبيعات"},
    "a_mapping": {"en": "Confirm columns", "ar": "أكّد الأعمدة"},
    "a_open_analysis": {"en": "Open full analysis", "ar": "افتح التحليل كامل"},
    "a_scenario_form": {"en": "Open scenario form", "ar": "افتح نموذج السيناريو"},
    "a_forecast": {"en": "Forecast revenue", "ar": "توقع الإيرادات"},
    "a_profile": {"en": "Complete career profile", "ar": "كمّل ملفك المهني"},
    "a_skills": {"en": "Rate your skills", "ar": "قيّم مهاراتك"},
    "a_plan": {"en": "Open learning plan", "ar": "افتح خطة التعلم"},
    "a_make_plan": {"en": "Create a learning plan", "ar": "اعمل خطة تعلم"},
    "a_replace_plan": {"en": "Replace my plan", "ar": "استبدل خطتي"},
    "a_add_opportunity": {"en": "Add an opportunity", "ar": "ضيف فرصة"},
    "a_gap": {"en": "Check my skill gap", "ar": "اعرف فجوة مهاراتي"},
    "cap_business": {
        "en": "Analyse sales files: revenue trends, top products, profit (when cost data exists), slow movers and stock risk.",
        "ar": "تحليل ملفات المبيعات: اتجاه الإيرادات، أفضل المنتجات، الربح (لو في بيانات تكلفة)، البضاعة الراكدة وخطر نفاد المخزون.",
    },
    "cap_forecast": {
        "en": "Forecast revenue when there is enough history, with a tested method and an honest range.",
        "ar": "توقع الإيرادات لما يكون في تاريخ كفاية، بطريقة متجربة ومدى واضح.",
    },
    "cap_scenario": {
        "en": "What-if scenarios for price, cost and volume changes.",
        "ar": "سيناريوهات «لو» لتغيير السعر والتكلفة والكمية.",
    },
    "cap_gap": {
        "en": "Compare your skills with a target role and build a staged learning plan.",
        "ar": "مقارنة مهاراتك بدور مستهدف وعمل خطة تعلم على مراحل.",
    },
    "cap_opps": {
        "en": "Track opportunities you find, with deadlines and status.",
        "ar": "متابعة الفرص اللي بتلاقيها، بمواعيدها وحالتها.",
    },
    "feature_cv": {"en": "The CV assistant", "ar": "مساعد السيرة الذاتية"},
    "feature_interview": {"en": "Interview practice", "ar": "التدريب على الإنترفيو"},
    "granularity_week": {"en": "week", "ar": "أسابيع"},
    "granularity_month": {"en": "month", "ar": "شهور"},
    "method_naive": {"en": "last period's value (baseline)", "ar": "قيمة آخر فترة (الأساس)"},
    "method_moving_average_4": {"en": "4-period moving average", "ar": "متوسط آخر 4 فترات"},
    "method_linear_trend": {"en": "linear trend", "ar": "اتجاه خطي"},
    "method_seasonal_naive": {"en": "same period last year", "ar": "نفس الفترة السنة اللي فاتت"},
}


# How currency codes are written inside Arabic sentences.
CURRENCY_AR = {"EGP": "ج.م", "SAR": "ر.س", "AED": "د.إ", "USD": "دولار", "EUR": "يورو"}


def currency_label(code: str, locale: str) -> str:
    return CURRENCY_AR.get(code, code) if locale == "ar" else code


def t(key: str, locale: str, **kwargs: Any) -> str:
    entry = _M[key]
    text = entry.get(locale) or entry["en"]
    if "currency" in kwargs:
        kwargs["currency"] = currency_label(str(kwargs["currency"]), locale)
    return text.format(**kwargs) if kwargs else text


def fmt_num(value: float | int | None, decimals: int = 0) -> str:
    if value is None:
        return "—"
    return f"{value:,.{decimals}f}"
