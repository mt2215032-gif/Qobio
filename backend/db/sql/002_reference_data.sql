-- =====================================================================
-- Qubico — curated career reference data
-- =====================================================================
-- Editorial content maintained by the Qubico team. Role requirement lists
-- summarise skills that entry-level postings for each role commonly ask
-- for. They are guidance for planning, NOT a validated assessment, and
-- the product says so wherever they are shown.
--
-- Levels: 1 = basic, 2 = working, 3 = strong.
-- Importance: 3 = core, 2 = important, 1 = nice to have.
-- =====================================================================

INSERT INTO skills (key, name_en, name_ar, category) VALUES
    ('excel',              'Spreadsheets (Excel / Google Sheets)', 'جداول البيانات (إكسل / جوجل شيتس)', 'data'),
    ('sql',                'SQL',                                  'لغة SQL',                           'data'),
    ('python',             'Python',                               'بايثون',                            'programming'),
    ('statistics',         'Descriptive statistics',               'الإحصاء الوصفي',                    'data'),
    ('data_visualization', 'Data visualization',                   'عرض البيانات بصريًا',               'data'),
    ('bi_tools',           'BI tools (Power BI / Looker Studio)',  'أدوات ذكاء الأعمال (Power BI)',     'data'),
    ('html_css',           'HTML & CSS',                           'HTML و CSS',                        'web'),
    ('javascript',         'JavaScript',                           'جافاسكريبت',                        'web'),
    ('typescript',         'TypeScript',                           'تايب سكريبت',                       'web'),
    ('react',              'React',                                'React',                             'web'),
    ('git',                'Git & GitHub',                         'Git و GitHub',                      'tools'),
    ('http_apis',          'HTTP & REST APIs',                     'HTTP وواجهات REST',                 'web'),
    ('databases',          'Relational database design',           'تصميم قواعد البيانات العلائقية',    'data'),
    ('testing',            'Automated testing',                    'الاختبارات الآلية',                 'programming'),
    ('linux_cli',          'Linux command line',                   'سطر أوامر لينكس',                   'tools'),
    ('accessibility',      'Accessibility (a11y)',                 'إتاحة الاستخدام (Accessibility)',   'design'),
    ('seo',                'Search engine optimization (SEO)',     'تحسين محركات البحث (SEO)',          'marketing'),
    ('content_writing',    'Content writing (Arabic & English)',   'كتابة المحتوى (عربي وإنجليزي)',     'marketing'),
    ('social_media',       'Social media marketing',               'التسويق عبر السوشيال ميديا',        'marketing'),
    ('web_analytics',      'Web analytics',                        'تحليلات المواقع',                   'marketing'),
    ('paid_ads',           'Paid advertising',                     'الإعلانات الممولة',                 'marketing'),
    ('ux_research',        'User research',                        'أبحاث المستخدمين',                  'design'),
    ('wireframing',        'Wireframing & prototyping',            'الرسومات التخطيطية والنماذج الأولية','design'),
    ('visual_design',      'Visual design fundamentals',           'أساسيات التصميم البصري',            'design'),
    ('communication',      'Professional communication',           'التواصل المهني',                    'soft'),
    ('english',            'Professional English',                 'الإنجليزية المهنية',                'soft');

INSERT INTO career_roles (key, title_en, title_ar, summary_en, summary_ar, reviewed_on) VALUES
    ('data_analyst', 'Data Analyst', 'محلل بيانات',
     'Turns business data into answers: cleans data, writes queries, builds reports and explains findings to decision makers.',
     'بيحوّل بيانات الشغل لإجابات واضحة: ينضّف البيانات، يكتب استعلامات، يعمل تقارير، ويشرح النتايج لأصحاب القرار.',
     DATE '2026-12-01'),
    ('frontend_developer', 'Frontend Developer', 'مطور واجهات أمامية',
     'Builds the parts of websites and web apps that people see and use, with attention to performance and accessibility.',
     'بيبني الأجزاء اللي المستخدم بيشوفها ويتعامل معاها في المواقع والتطبيقات، مع الاهتمام بالأداء وسهولة الاستخدام.',
     DATE '2026-12-01'),
    ('backend_developer', 'Backend Developer', 'مطور خلفية (Backend)',
     'Builds the server side of applications: APIs, business logic, databases and the reliability around them.',
     'بيبني الجزء الخلفي من التطبيقات: الـ APIs، منطق العمل، قواعد البيانات، واستقرار النظام.',
     DATE '2026-12-01'),
    ('digital_marketer', 'Digital Marketing Specialist', 'أخصائي تسويق رقمي',
     'Plans and runs online campaigns, writes content, and measures what works using analytics.',
     'بيخطط ويدير الحملات أونلاين، يكتب المحتوى، ويقيس إيه اللي بينجح باستخدام التحليلات.',
     DATE '2026-12-01'),
    ('ui_ux_designer', 'UI/UX Designer', 'مصمم واجهات وتجربة مستخدم',
     'Researches user needs and designs clear, usable interfaces, from wireframes to polished screens.',
     'بيفهم احتياجات المستخدمين ويصمم واجهات واضحة وسهلة، من الرسومات الأولية لحد الشاشات النهائية.',
     DATE '2026-12-01');

-- Helper to keep the requirement rows readable.
CREATE TEMPORARY TABLE _req (role text, skill text, importance smallint, target smallint,
                             why_en text, why_ar text);

INSERT INTO _req VALUES
    -- Data analyst
    ('data_analyst', 'excel', 3, 3, 'Most analyst work in Egyptian companies still starts and ends in spreadsheets: pivot tables, lookups and clean formulas.', 'أغلب شغل المحلل في الشركات المصرية بيبدأ وينتهي في الإكسل: Pivot Tables و Lookups ومعادلات منظمة.'),
    ('data_analyst', 'sql', 3, 3, 'Company data lives in databases; SQL lets you pull and aggregate it yourself instead of waiting for exports.', 'بيانات الشركات موجودة في قواعد بيانات، والـ SQL بيخليك تسحبها وتجمّعها بنفسك بدل ما تستنى حد يصدّرها لك.'),
    ('data_analyst', 'statistics', 3, 2, 'Averages, distributions and variability are needed to tell a real change from noise.', 'المتوسطات والتوزيعات والتباين لازمين عشان تفرّق بين تغيير حقيقي ومجرد صدفة.'),
    ('data_analyst', 'data_visualization', 3, 2, 'A clear chart is usually how findings reach managers.', 'الرسم البياني الواضح هو غالبًا الطريقة اللي النتايج بتوصل بيها للمديرين.'),
    ('data_analyst', 'python', 2, 2, 'Python (pandas) handles data too large or messy for spreadsheets and automates repeated reports.', 'بايثون (pandas) بتتعامل مع بيانات أكبر أو ألخبط من إن الإكسل يشيلها، وبتأتمت التقارير المتكررة.'),
    ('data_analyst', 'bi_tools', 2, 2, 'Many teams publish dashboards in Power BI or Looker Studio.', 'فرق كتير بتنشر الداشبوردات على Power BI أو Looker Studio.'),
    ('data_analyst', 'communication', 2, 2, 'Analysis only matters if you can explain it simply and honestly.', 'التحليل ملوش قيمة لو مش قادر تشرحه ببساطة وأمانة.'),
    ('data_analyst', 'english', 1, 2, 'Documentation, tools and many job postings are in English.', 'التوثيق والأدوات وإعلانات وظايف كتير بتكون بالإنجليزي.'),
    -- Frontend developer
    ('frontend_developer', 'html_css', 3, 3, 'Every web interface is built on semantic HTML and CSS layout.', 'أي واجهة ويب مبنية على HTML منظم وتنسيق CSS.'),
    ('frontend_developer', 'javascript', 3, 3, 'JavaScript is the language of the browser and of most frontend frameworks.', 'جافاسكريبت هي لغة المتصفح ولغة أغلب أطر العمل الأمامية.'),
    ('frontend_developer', 'react', 3, 2, 'React is the framework most often requested in frontend postings.', 'React هو الإطار الأكثر طلبًا في إعلانات وظايف الواجهات الأمامية.'),
    ('frontend_developer', 'git', 3, 2, 'Teams collaborate through Git branches and pull requests.', 'الفرق بتشتغل مع بعض عن طريق فروع Git والـ Pull Requests.'),
    ('frontend_developer', 'typescript', 2, 2, 'TypeScript is now standard in many production codebases.', 'تايب سكريبت بقت أساسية في مشاريع إنتاجية كتير.'),
    ('frontend_developer', 'http_apis', 2, 2, 'Frontends fetch and send data through HTTP APIs.', 'الواجهات بتجيب وتبعت البيانات عن طريق HTTP APIs.'),
    ('frontend_developer', 'accessibility', 2, 2, 'Accessible interfaces work for more people and are increasingly expected.', 'الواجهات اللي بتراعي الإتاحة بتخدم ناس أكتر، وبقت متوقعة أكتر.'),
    ('frontend_developer', 'testing', 1, 1, 'Basic component tests catch regressions before users do.', 'اختبارات المكونات البسيطة بتمسك الأخطاء قبل ما توصل للمستخدم.'),
    ('frontend_developer', 'english', 2, 2, 'Framework docs and technical discussions are mostly in English.', 'توثيق الأطر والنقاشات التقنية أغلبها بالإنجليزي.'),
    -- Backend developer
    ('backend_developer', 'python', 3, 3, 'A solid grasp of one backend language; Python is common and beginner-friendly.', 'لازم تتقن لغة خلفية واحدة كويس؛ وبايثون منتشرة وسهلة للمبتدئين.'),
    ('backend_developer', 'sql', 3, 3, 'Backends read and write data with SQL every day.', 'الـ Backend بيقرا ويكتب البيانات بالـ SQL كل يوم.'),
    ('backend_developer', 'databases', 3, 2, 'Good table design prevents bugs and slow queries later.', 'تصميم الجداول الصح بيمنع أخطاء وبطء في المستقبل.'),
    ('backend_developer', 'http_apis', 3, 3, 'Designing and implementing APIs is the core of backend work.', 'تصميم وتنفيذ الـ APIs هو قلب شغل الـ Backend.'),
    ('backend_developer', 'git', 3, 2, 'Version control is required for any team work.', 'التحكم في الإصدارات أساسي لأي شغل في فريق.'),
    ('backend_developer', 'linux_cli', 2, 2, 'Servers run Linux; you will deploy and debug from a terminal.', 'السيرفرات شغالة لينكس، وهتعمل نشر وتتبع أخطاء من التيرمنال.'),
    ('backend_developer', 'testing', 2, 2, 'Automated tests keep APIs reliable as they change.', 'الاختبارات الآلية بتحافظ على استقرار الـ APIs وهي بتتغير.'),
    ('backend_developer', 'english', 2, 2, 'Library documentation and error messages are in English.', 'توثيق المكتبات ورسائل الأخطاء بالإنجليزي.'),
    -- Digital marketer
    ('digital_marketer', 'content_writing', 3, 3, 'Clear Arabic and English copy is the raw material of every campaign.', 'الكتابة الواضحة بالعربي والإنجليزي هي المادة الخام لأي حملة.'),
    ('digital_marketer', 'social_media', 3, 3, 'Most Egyptian brands reach customers on Facebook, Instagram and TikTok.', 'أغلب البراندات في مصر بتوصل لعملائها على فيسبوك وإنستجرام وتيك توك.'),
    ('digital_marketer', 'web_analytics', 3, 2, 'Analytics shows which campaigns actually bring customers.', 'التحليلات بتوضح أنهي حملات بتجيب عملاء فعلًا.'),
    ('digital_marketer', 'seo', 2, 2, 'Search traffic is a long-term, low-cost channel.', 'زيارات البحث قناة طويلة المدى وتكلفتها قليلة.'),
    ('digital_marketer', 'paid_ads', 2, 2, 'Paid campaigns are a common part of junior marketing roles.', 'الحملات الممولة جزء معتاد من وظايف التسويق للمبتدئين.'),
    ('digital_marketer', 'excel', 2, 1, 'Campaign results are tracked and reported in spreadsheets.', 'نتايج الحملات بتتسجل ويتعمل لها تقارير في الإكسل.'),
    ('digital_marketer', 'communication', 2, 2, 'You will coordinate with designers, sales and clients.', 'هتتعامل مع مصممين ومبيعات وعملاء.'),
    ('digital_marketer', 'english', 2, 2, 'Ad platforms and many clients work in English.', 'منصات الإعلانات وعملاء كتير بيشتغلوا بالإنجليزي.'),
    -- UI/UX designer
    ('ui_ux_designer', 'ux_research', 3, 2, 'Design decisions should start from what users actually need.', 'قرارات التصميم لازم تبدأ من احتياج المستخدم الحقيقي.'),
    ('ui_ux_designer', 'wireframing', 3, 3, 'Wireframes and prototypes let teams test ideas before building.', 'الرسومات الأولية والنماذج بتخلي الفريق يجرب الفكرة قبل التنفيذ.'),
    ('ui_ux_designer', 'visual_design', 3, 3, 'Typography, spacing and colour make interfaces clear and trustworthy.', 'الخطوط والمسافات والألوان بتخلي الواجهة واضحة وموثوقة.'),
    ('ui_ux_designer', 'accessibility', 2, 2, 'Accessible design works for users with different abilities.', 'التصميم المتاح بيخدم مستخدمين بقدرات مختلفة.'),
    ('ui_ux_designer', 'html_css', 1, 1, 'Knowing how interfaces are built improves handoff to developers.', 'لما تفهم الواجهات بتتبني إزاي، التسليم للمطورين بيبقى أسهل.'),
    ('ui_ux_designer', 'communication', 3, 2, 'Designers present, defend and adjust their decisions constantly.', 'المصمم بيعرض قراراته ويدافع عنها ويعدّلها باستمرار.'),
    ('ui_ux_designer', 'english', 2, 2, 'Design tools, references and many clients use English.', 'أدوات التصميم والمراجع وعملاء كتير بيستخدموا الإنجليزي.');

INSERT INTO role_skill_requirements (role_id, skill_id, importance, target_level, rationale_en, rationale_ar)
SELECT r.id, s.id, q.importance, q.target, q.why_en, q.why_ar
FROM _req q
JOIN career_roles r ON r.key = q.role
JOIN skills s ON s.key = q.skill;

-- Learning resources: official documentation and long-standing free
-- curricula only. Skills without a resource here show "no curated
-- resource yet" in the product instead of an invented link.
CREATE TEMPORARY TABLE _res (skill text, title text, url text, provider text,
                             language text, kind text);
INSERT INTO _res VALUES
    ('html_css',      'MDN: HTML reference and guides',      'https://developer.mozilla.org/en-US/docs/Web/HTML',                 'MDN Web Docs',     'en', 'docs'),
    ('html_css',      'MDN: CSS reference and guides',       'https://developer.mozilla.org/en-US/docs/Web/CSS',                  'MDN Web Docs',     'en', 'docs'),
    ('javascript',    'MDN JavaScript Guide',                'https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide',     'MDN Web Docs',     'en', 'docs'),
    ('javascript',    'The Modern JavaScript Tutorial',      'https://javascript.info/',                                          'javascript.info',  'en', 'tutorial'),
    ('typescript',    'The TypeScript Handbook',             'https://www.typescriptlang.org/docs/handbook/intro.html',           'TypeScript',       'en', 'docs'),
    ('react',         'Learn React',                         'https://react.dev/learn',                                           'React',            'en', 'docs'),
    ('git',           'Pro Git book',                        'https://git-scm.com/book/en/v2',                                    'Git',              'en', 'docs'),
    ('python',        'The Python Tutorial',                 'https://docs.python.org/3/tutorial/',                               'Python Software Foundation', 'en', 'docs'),
    ('python',        'pandas: Getting started',             'https://pandas.pydata.org/docs/getting_started/index.html',         'pandas',           'en', 'docs'),
    ('sql',           'PostgreSQL Tutorial',                 'https://www.postgresql.org/docs/current/tutorial.html',             'PostgreSQL',       'en', 'docs'),
    ('sql',           'SQLBolt interactive lessons',         'https://sqlbolt.com/',                                              'SQLBolt',          'en', 'practice'),
    ('databases',     'PostgreSQL: Data definition',         'https://www.postgresql.org/docs/current/ddl.html',                  'PostgreSQL',       'en', 'docs'),
    ('http_apis',     'MDN: An overview of HTTP',            'https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview',        'MDN Web Docs',     'en', 'docs'),
    ('http_apis',     'FastAPI Tutorial',                    'https://fastapi.tiangolo.com/tutorial/',                            'FastAPI',          'en', 'tutorial'),
    ('testing',       'pytest: Get started',                 'https://docs.pytest.org/en/stable/getting-started.html',            'pytest',           'en', 'docs'),
    ('linux_cli',     'Learning the Shell',                  'https://linuxcommand.org/lc3_learning_the_shell.php',               'LinuxCommand.org', 'en', 'tutorial'),
    ('accessibility', 'Introduction to Web Accessibility',   'https://www.w3.org/WAI/fundamentals/accessibility-intro/',          'W3C WAI',          'en', 'docs'),
    ('accessibility', 'MDN: Accessibility',                  'https://developer.mozilla.org/en-US/docs/Web/Accessibility',        'MDN Web Docs',     'en', 'docs'),
    ('statistics',    'Statistics and probability',          'https://www.khanacademy.org/math/statistics-probability',           'Khan Academy',     'en', 'course'),
    ('data_visualization', 'pandas: Chart visualization',    'https://pandas.pydata.org/docs/user_guide/visualization.html',      'pandas',           'en', 'docs'),
    ('bi_tools',      'Power BI training',                   'https://learn.microsoft.com/en-us/training/powerplatform/power-bi', 'Microsoft Learn',  'en', 'course'),
    ('excel',         'Excel help & learning',               'https://support.microsoft.com/en-us/excel',                         'Microsoft',        'en', 'docs'),
    ('seo',           'SEO Starter Guide',                   'https://developers.google.com/search/docs/fundamentals/seo-starter-guide', 'Google Search Central', 'en', 'docs'),
    ('ux_research',   'UX articles',                         'https://www.nngroup.com/articles/',                                 'Nielsen Norman Group', 'en', 'docs'),
    ('english',       'LearnEnglish',                        'https://learnenglish.britishcouncil.org/',                          'British Council',  'en', 'practice');

INSERT INTO learning_resources (skill_id, title, url, provider, language, kind)
SELECT s.id, r.title, r.url, r.provider, r.language, r.kind
FROM _res r JOIN skills s ON s.key = r.skill;

DROP TABLE _req;
DROP TABLE _res;
