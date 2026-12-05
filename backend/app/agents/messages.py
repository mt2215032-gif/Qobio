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
    # ---- customers
    "customers_summary": {
        "en": "As of {as_of}: {customers} customers. {overdue} regular customers are overdue against their own buying rhythm; together they brought {overdue_share}% of revenue.",
        "ar": "لحد {as_of}: عندك {customers} عميل. {overdue} عميل منتظم متأخرين عن عادتهم في الشراء، ودول جابوا مع بعض {overdue_share}% من الإيرادات.",
    },
    "customers_eval": {
        "en": " Checked on past data (cutoff {cutoff}), the overdue rule was right {precision}% of the time, against {base}% for any customer.",
        "ar": " لما جربنا القاعدة على بيانات قديمة (لحد {cutoff})، صدقت {precision}% من المرات، مقابل {base}% لأي عميل.",
    },
    "customers_not_evaluated": {
        "en": " The overdue rule could not be checked on past data yet (not enough history), so treat the list as a prompt to look, not a prediction.",
        "ar": " مقدرناش نجرب القاعدة على بيانات قديمة (التاريخ مش كفاية)، فاعتبر القايمة دعوة للمراجعة مش توقع.",
    },
    "customers_rejected": {
        "en": "I can't analyse customers in this file: {reason}",
        "ar": "مش هقدر أحلل العملاء في الملف ده: {reason}",
    },
    "r_no_customer_column": {
        "en": "it has no column that identifies the customer on each sale.",
        "ar": "مفيهوش عمود بيحدد العميل في كل عملية بيع.",
    },
    "r_too_few_customers": {
        "en": "it identifies only {n} customers; segmentation needs at least {need}.",
        "ar": "فيه {n} عميل بس، والتقسيم محتاج {need} على الأقل.",
    },
    "seg_champions": {"en": "Champions", "ar": "الأبطال"},
    "seg_loyal": {"en": "Loyal", "ar": "الأوفياء"},
    "seg_new_or_occasional": {"en": "New or occasional", "ar": "جداد أو على فترات"},
    "seg_at_risk": {"en": "At risk", "ar": "معرضين نخسرهم"},
    "seg_hibernating": {"en": "Hibernating", "ar": "نايمين"},
    "seg_regular": {"en": "Regular", "ar": "عاديين"},
    "t_segments": {"en": "Customer segments", "ar": "شرائح العملاء"},
    "t_overdue": {"en": "Overdue regular customers (highest spend first)", "ar": "عملاء منتظمين متأخرين (الأعلى شراءً الأول)"},
    "lim_overdue": {
        "en": "Overdue does not mean lost: customers may be travelling or buying on a longer cycle. Only purchase behaviour is used, no personal attributes.",
        "ar": "التأخير مش معناه إن العميل راح: ممكن يكون مسافر أو بيشتري على فترات أطول. التحليل بيستخدم سلوك الشراء بس، من غير أي بيانات شخصية.",
    },
    "lim_segments_relative": {
        "en": "Segments are relative to this file (scores 1–5 by rank), not an external standard.",
        "ar": "الشرائح نسبية للملف ده (درجات من 1 لـ 5 حسب الترتيب)، مش معيار خارجي.",
    },
    # ---- associations
    "pairs_summary": {
        "en": "Across {orders} orders ({multi}% with more than one product), {held} product pairs held up on later orders. Strongest: of orders with “{a}”, {conf}% also had “{b}”, against {base}% of all orders.",
        "ar": "في {orders} طلب ({multi}% فيهم أكتر من منتج)، {held} زوج منتجات النمط بتاعهم اتكرر في الطلبات الأحدث. الأقوى: من الطلبات اللي فيها «{a}»، {conf}% كان فيها «{b}»، مقابل {base}% من كل الطلبات.",
    },
    "pairs_none": {
        "en": "Across {orders} orders, no product pair was bought together clearly more often than chance and held up on later orders.",
        "ar": "في {orders} طلب، مفيش زوج منتجات اتشروا مع بعض أكتر من الصدفة بشكل واضح واتكرر في الطلبات الأحدث.",
    },
    "pairs_rejected": {
        "en": "I can't find products bought together in this file: {reason}",
        "ar": "مش هقدر ألاقي منتجات بتتشري مع بعض في الملف ده: {reason}",
    },
    "r_missing_order_columns": {
        "en": "it needs an order (invoice) number and a product on each line.",
        "ar": "محتاج رقم طلب (فاتورة) ومنتج في كل سطر.",
    },
    "r_too_few_orders": {
        "en": "it has {n} orders; at least {need} are needed.",
        "ar": "فيه {n} طلب بس، ومحتاج {need} على الأقل.",
    },
    "r_too_few_multi_item_orders": {
        "en": "only {n} orders contain more than one product (at least {need} needed). If each line has its own invoice number, there are no baskets to compare.",
        "ar": "{n} طلب بس فيهم أكتر من منتج (محتاج {need} على الأقل). لو كل سطر ليه رقم فاتورة لوحده، يبقى مفيش سلات نقارنها.",
    },
    "verdict_held_up": {"en": "Held up", "ar": "اتكرر"},
    "verdict_did_not_hold_up": {"en": "Did not hold up", "ar": "متكررش"},
    "verdict_too_few_holdout_orders": {"en": "Too few later orders", "ar": "طلبات أحدث قليلة"},
    "avail_in_stock": {"en": "In stock", "ar": "متوفر"},
    "avail_out_of_stock": {"en": "Out of stock", "ar": "خلصان"},
    "avail_unknown": {"en": "Unknown", "ar": "مش معروف"},
    "avail_sold_recently": {"en": "Sold recently", "ar": "اتباع مؤخرًا"},
    "avail_not_sold_recently": {"en": "Not sold recently", "ar": "متباعش مؤخرًا"},
    "t_pairs": {"en": "Products bought together", "ar": "منتجات بتتشري مع بعض"},
    "lim_pairs": {
        "en": "Bought together does not mean one causes the other. Placing or suggesting them together is a test to try, not a guaranteed increase. Check both margins before any bundle discount.",
        "ar": "إنهم بيتشروا مع بعض مش معناه إن واحد بيبيع التاني. حطهم جنب بعض أو اقترحهم كتجربة، مش زيادة مضمونة. وراجع هامش الاتنين قبل أي خصم باقة.",
    },
    # ---- reorder
    "reorder_budget_required": {
        "en": "Tell me your purchasing budget, for example “what should I order with 20,000 EGP?”, or use the reorder form.",
        "ar": "قولّي ميزانية الشراء، مثلًا «أطلب إيه بـ 20 ألف جنيه؟»، أو استخدم نموذج خطة الشراء.",
    },
    "reorder_summary": {
        "en": "With a budget of {budget} {currency} over {days} days: order {units} units of {products} products for {spend} {currency}, covering {covered}% of the expected shortfall. Estimated gross profit on those units: {gp} {currency}.",
        "ar": "بميزانية {budget} {currency} لمدة {days} يوم: اطلب {units} وحدة من {products} منتج بـ {spend} {currency}، وده بيغطي {covered}% من النقص المتوقع. مجمل الربح التقديري على الوحدات دي: {gp} {currency}.",
    },
    "reorder_optimal": {
        "en": " The solver proved this plan is the best possible under these estimates and constraints.",
        "ar": " الـ solver أثبت إن الخطة دي أحسن حاجة ممكنة بالتقديرات والقيود دي.",
    },
    "reorder_not_optimal": {
        "en": " The solver stopped before proving this plan is the best ({status}); it is feasible but may not be optimal.",
        "ar": " الـ solver وقف قبل ما يثبت إن الخطة دي الأحسن ({status})؛ هي ممكنة بس ممكن متكونش الأفضل.",
    },
    "reorder_nothing": {
        "en": "Current stock covers the expected sales of every product for the next {days} days, so nothing needs ordering.",
        "ar": "المخزون الحالي مغطي المبيعات المتوقعة لكل المنتجات في الـ {days} يوم الجايين، فمفيش حاجة محتاجة تتطلب.",
    },
    "reorder_infeasible": {
        "en": "The budget of {budget} {currency} cannot pay for the minimum coverage you asked for; that needs {need} {currency}. Raise the budget or lower the minimum.",
        "ar": "ميزانية {budget} {currency} مش كفاية للحد الأدنى من التغطية اللي طلبته؛ ده محتاج {need} {currency}. زوّد الميزانية أو قلّل الحد الأدنى.",
    },
    "reorder_rejected": {
        "en": "I can't build a reorder plan from this file: it needs product, quantity, stock on hand and cost columns. Missing: {missing}.",
        "ar": "مش هقدر أعمل خطة شراء من الملف ده: محتاج أعمدة المنتج والكمية والمخزون والتكلفة. الناقص: {missing}.",
    },
    "t_reorder": {"en": "Suggested order", "ar": "الطلبية المقترحة"},
    "t_reorder_numbers": {"en": "Plan totals", "ar": "إجماليات الخطة"},
    "lim_reorder_demand": {
        "en": "Demand is estimated from the last 28 days of sales; products that ran out sold less than customers wanted.",
        "ar": "الطلب متقدر من مبيعات آخر 28 يوم؛ المنتجات اللي خلصت اتباع منها أقل من اللي الزباين كانوا عايزينه.",
    },
    "lim_reorder_scope": {
        "en": "Supplier lead time, minimum order quantities, pack sizes, shelf life and storage space are not included. Nothing is ordered automatically.",
        "ar": "مدة توريد المورد والحد الأدنى للطلب وحجم الكرتونة ومدة الصلاحية ومساحة التخزين مش داخلين في الحساب. ومفيش أي طلب بيتعمل تلقائي.",
    },
    "a_customers": {"en": "Open customer analysis", "ar": "افتح تحليل العملاء"},
    "a_pairs": {"en": "Open products bought together", "ar": "افتح المنتجات اللي بتتشري مع بعض"},
    "a_reorder": {"en": "Open reorder planner", "ar": "افتح خطة الشراء"},
    "cap_customers": {
        "en": "Customer segments and customers who are overdue against their own buying rhythm (needs a customer column).",
        "ar": "شرائح العملاء والعملاء المتأخرين عن عادتهم في الشراء (محتاج عمود للعميل).",
    },
    "cap_pairs": {
        "en": "Products bought together in the same order, checked on later orders (needs order numbers).",
        "ar": "المنتجات اللي بتتشري في نفس الطلب، ومتجربة على طلبات أحدث (محتاج أرقام الطلبات).",
    },
    "cap_reorder": {
        "en": "A reorder plan within your budget, solved mathematically (needs stock and cost columns).",
        "ar": "خطة شراء في حدود ميزانيتك، محسوبة رياضيًا (محتاج أعمدة المخزون والتكلفة).",
    },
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
