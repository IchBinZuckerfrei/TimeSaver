# AI tab (aijobs/ → docs/ai/)

AI roles at big tech companies and all roles at AI labs and the other watch-list companies,
**without software engineering**, shown as the 「Private Sector」 tab of the site (named 「AI 岗位」
until 2026-12-23; `docs/ai/`, data in `docs/ai/data/`). Same pipeline as `scraper/`
(international organizations): `aijobs/{run,details,translate,pending,daily}.py` are adapted copies;
`scraper.common`, `scraper.boards` and `scraper.llm` are imported, not copied (`aijobs/boards.py`
adds Ashby pay ranges, SmartRecruiters, Gem, Rippling's ATS, Homerun, Comeet, Deel's ATS, Scalis and
ByteDance's hiring system, which Feishu Hire 飞书招聘 also runs).

Sources: one module per company in `aijobs/sources/`: OpenAI, Anthropic, Google DeepMind, Google,
Microsoft, Amazon, Apple, ByteDance (global site plus the China experienced-hire site 社招; campus
hiring 校招 is not read), TikTok (both over `aijobs.boards.bytedance_ats`), Tencent (腾讯, its
careers JSON API), plus the user's watch list (about 130 AI labs, AI startups and tech
companies, most a few lines over a board adapter; Sakana AI, Dream Labs, Fundamental Research
Labs and Ndea read their own server-rendered careers pages, doubleAI its site's JSON);
FAR.AI, CAIS, Epoch AI and UK AISI (group 「AI 安全研究」) and Ember (its own careers page) and ClimateWorks (Workable), group 「能源与气候」, moved from
国际组织 on 2026-12-31 (user's request); so did GovAI and Apollo Research (「AI 安全研究」), Bridgespan (「智库」, its Taleo Business Edition board), Plan International (「国际发展与全球卫生」, its SuccessFactors pages), RMI, CPI and ISA (「能源与气候」), Gavi, Global
Fund and GPE (「国际发展与全球卫生」), and the new Rockefeller Foundation and Urban Institute modules, later that day;
METR (user's request, 2026-12-24; group 「AI 安全研究」 in `GROUPS`) was on both tabs until 2026-12-31, now only here;
The user's list of 2026-12-31 (「这些都放在private」: tech, finance, education consulting, foundations, think tanks,
research institutes, international development, university research centres, job boards) added, each a module
(new ATS adapters in `aijobs/boards_{b,c,d,e,g,h,i}.py`: Oracle Recruiting Cloud lists, Eightfold, Goldman's GraphQL,
JazzHR, BambooHR, UKG Ready, ADP Workforce Now, Paylocity, Recruitee, ClearCompany, …): Adobe, Salesforce, NVIDIA (Workday
now answers), IBM (list API only: its posting pages answer scripts with an empty 202, so the JD is the list's
~300-character snippet), Intuit, Snowflake, Palantir, Pinterest, Dropbox, Duolingo, Neuralink, Uber, Lyft, DoorDash,
WeRide (Lever only; its China hiring is a Moka JS app), Goldman Sachs, JPMorgan Chase (Chase bank-branch staff left out as
store staff, `roles.CHASE_BRANCH`), Robinhood, PayPal, Coinbase; the education consultancies, foundations, think tanks and
development organizations in `GROUPS` (「教育咨询与教育机构」, 「慈善基金会」, 「智库」, 「国际发展与全球卫生」, 「能源与气候」,
「招聘平台」: Higher Ed Policy is Hiring and the PIE Network board, whose `unit` is the employer). Many small orgs list no
openings now; their modules return [] while the page says so and raise if the layout they rely on goes. Not readable
by a script (checked 2026-12-31): Meta, Bloomberg (PerimeterX), eBay and BCG (CloudFront blocks), McKinsey (resets),
LinkedIn (openings only on linkedin.com), Aspen Institute, CAP, CBPP, The Century Foundation, EPI, Gates Foundation, Open
Society Foundations (Workday challenge), Charles Koch Foundation, Lumina, Cato, The Hunt Institute, Climatebase, WorkMonger's TrulyHired,
ifo, NewGlobe (challenges or 403); SAFE (widget needs an API key), American Councils (Paycom JS portal); iCIMS hosts
(AEI, Brookings, Pew, NRDC, EducationCounsel's Nelson Mullins board) don't resolve from this Mac's DNS; Smith Richardson
and ERS's own site time out (ERS read from its JazzHR board). No own listing: Policy Academies, NewSchools, Grantmakers for
Education, Innovation Ohio, Kitamba, Strata9; Education Cannot Wait posts on UNICEF's site (国际组织 tab). Education research organizations (group 「教育研究与政策」, adapters in `aijobs/boards_g.py`: ADP, UKG Ready,
Trakstar): AIR is on Greenhouse now (its iCIMS board is retired), RAND on Workday (ids rebuilt from the requisition
number: its first list bullet is the worker type), NWEA through HMH's SuccessFactors (titles naming NWEA only),
Education Northwest's Trakstar board without its scholarships. Not readable: Mathematica, NORC (challenges), WestEd
(403; UltiPro board id unknown), Westat (Brassring app), SRI (iCIMS); McREL posts on ESC Region 13's board (Texas
school jobs, none McREL's), AERA's job board answers 403; Policy Studies Associates, UCEA and RMC Research have no
careers page; RELs are not tagged on any listing. University research centres (group 「大学研究中心」, `aijobs/boards_i.py`) are searched
in the parent university's HR system (Harvard's SmartRecruiters API, read once per run for all five Harvard centres;
Stanford's and Tulane's Oracle sites, UW's and Penn's Workday, UVA's Phenom site, BU's SilkRoad, UMich, GWU's PeopleAdmin)
and keep only postings whose text names the centre; others read the centre's own page. Not readable (2026-12-31):
Brown, Georgetown, UChicago, NYU, Vanderbilt and ASU Workday (Cloudflare challenge), MSU and Columbia (AWS WAF), JHU,
Michigan's Youth Policy Lab site, Harvard CEPR's own site (403), UC Berkeley's PeopleSoft gateway (JS only), USAJOBS
for IES / NCER (API key); Edunomics Lab, FutureEd, EPIC, TERA, the JHU Institute for Education Policy, Berkeley's
Institute for Young Americans and the Global Family Research Project have no module. "Center for Policy Research and
Evaluation" and "Pathways to Research and Doctoral Careers" matched no organization by that name. Held back for
the user: the Whiteboard Advisors job board (3,600 postings of 326 employers, mostly not policy; read through its own
front-end API with the page's CSRF token). New postings wait for Claude extras like any other (`details.MAX_PER_RUN`),
smaller backlogs first.
`python3 -m aijobs.run openai apple` tests modules without writing files. Every company keeps all
its postings (minus the rules below): the watch list since 2026-12-22 and big tech
(`roles.BIG_TECH`) since 2026-12-27 (user's rules; before that big tech kept only postings naming
AI, `roles.AI_ONLY`). Amazon is read one business category at a time (its search stops at 10,000),
Apple across all teams (mostly Apple Retail). New companies go in `GROUPS` (and, if renamed, `ORG_ZH`)
in `docs/ai/app.js`. Board slugs are often not the company name ("Gray Swan
AI", "mistral.ai", "skildai-careers", Nscale's "nscaleoperationsukltd"): start from the company's
careers page. Renamed or merged:
Magic is Longrun, AAI is doubleAI, EvolutionaryScale hires through Biohub (AI departments only),
Subquadratic is SubQ, Grammarly is Superhuman. Boards added while empty: SSI (its one posting is
unlisted), Isara, Erebor, Emulate, Arcee AI, OpenEvidence (2026-12-22; its site answers 403).
Genspark's board lists only sales and go-to-market roles (its own careers page answers 403).
No public listing (checked 2026-12-21): Decart (Amazon took its team), Glov (now Gengage), Roze,
Flapping Airplanes, Core Automation, Flourish, Arda, Essential AI (team joined NVIDIA),
Intelligent Machines, Standard Intelligence, EquiLibre, Corma, Sooth Labs, Revolution Labs
(insolvent); Project Prometheus (prometheus.ai) answers a Vercel checkpoint (429). Same-name
boards that belong to other companies: Ashby `magic` (Loyalist), `merge` (Merge API), `vastai`
(Vast.ai, not Tripo's VAST), Greenhouse `flourish`.
Google and DeepMind share one read of Google Careers (`aijobs/google_careers.py`).
Not covered: Meta (metacareers.com answers 400 to non-browser requests), NVIDIA (Workday 429) and
QuantumBlack (McKinsey's careers site resets non-browser connections). Rippling's ATS API answered
403 to every request for some hours on 2026-12-22 (after many probes), then recovered.
No bot-protection workarounds.

## What counts as an AI job (`aijobs/roles.py`)

`roles.select()` keeps every posting but engineering (titles saying Software / SDE / SWE /
Developer, and every other engineering role except customer-facing ones, `SOLUTIONS_ENG`:
solutions / account / legal / marketing engineers and architects, FDE, AWS ProServe consultants and
architects, delivery consultants; Engineering Project / Program Managers stay as `OTHER_ROLE`; "Sweden",
"independent software vendors" and team names like "Software Partner" aren't software titles); since
2026-12-27 research, ML and applied-AI engineers go too;
"Member of Technical Staff, Post-Training" is judged by its specialty like "Post-Training
Engineer", `roles.as_engineer()`, and a bare "Member of Technical Staff" is engineering),
corporate support functions (finance, HR and people teams incl. Amazon's MHLS (MyHR live support) advisors, recruiting, real estate incl. Amazon's Global Realty, …) and hardware (manufacturing
as the customers' industry in a sales / solutions / marketing title is not hardware).
User's rules: machine-learning and algorithm engineers (2026-12-23, `roles.ML_ENGINEER`), then
算法专家, 算法研究员 (`roles.ZH_ML_ENGINEER`, checked before the other-role names), research engineers
and applied-AI / AI engineers (2026-12-27); titles that also name a scientist role stay, and so do
other researchers (大模型研究员). Chinese titles (ByteDance China, Tencent) have their own
`ZH_*` patterns, applied to the role part of the title without the team names around it
(`roles.role()`: "微信搜索-AI Infra 工程师-大模型推理方向" → "AI Infra 工程师"); ByteDance's own job categories (研发 ·
后端/前端/客户端/测试/运维) count as software engineering (`SWE_UNIT`). Each job gets `track` (research,
solutions, product, policy, data, business, other; "eng" was dropped with the engineers), `kind` ("program" for fellowships, residencies
and rotational programs, or "") and `regions` (us, europe, china, apac, other) for the site's
filters. After changing rules, re-run `python3 -m aijobs.run` (Claude extras are cached by job id,
so only new postings cost calls).

**Internships** (intern, internship, student researcher, co-op, apprentice, 实习, and the German / French / Spanish words: Praktikum, Werkstudent, Ausbildung, Duales Studium, Stagiaire, Alternance, Pasante, …) are left out
(user's rule, `roles.INTERN`); fellowships, residencies and rotational programs stay. Postings based
**only in India** are left out too (user's rule, `roles.india_only()`: every place named is in
India; "United States; India" stays), and so are postings based only in Brazil, Mexico, Malaysia, Poland,
Romania, Indonesia, Thailand, Egypt, the Philippines, Israel, Vietnam, Kazakhstan or South Africa (user's rules of 2026-12-28, `roles.only_in_skipped_countries()`), and since 2026-12-31 Myanmar (`roles.myanmar_only()`, also on 国际组织). Data-centre, supply-chain / logistics and investor-relations
roles stay (user's rule, `roles.KEPT_FUNCTIONS`: the rest of the title still decides, so "Accountant,
Supply Chain" goes; an on-site data-centre technician goes, see `roles.DC_TECH` below, and an electrician goes as manual labour). Expressions of interest, talent pools and general / open
applications are not vacancies (`scraper.boards.NOT_A_ROLE`: `boards.roles()` in most sources, and
`select()` for the big-tech and DeepMind sources that don't call it).

Postings whose JD **requires a PhD** (or being a PhD student) with no alternative are left out
(user's rule): `roles.phd_required()` reads the Chinese `degree` text from the Claude extras
("…博士（必需）" counts; "博士，或硕士加 4 年经验", "博士或同等经验", a later 「硕士 + N 年 / 等同」 clause,
"（优先 / 优选 / 优势 / 为佳）" do not; Amazon's 「最低学历」 boilerplate is not an alternative; J.D. (法律博士)
and M.D. are not a PhD). `run.py` applies it after the details merge, so the caches keep those
postings (no re-reads) and a posting not read yet stays until its degree is known; per-source
counts go to `sources[org]["phd"]`, shown on the site. Postdoc requirements count as a PhD since
2026-12-28. `run.excluded()` (also used by `backlog.py`) also leaves out postings whose JD requires a
nationality other than Chinese (`nationality`), a language other than English, Chinese or German
(`lang_req`), or is written in one (`posting_lang`, else the title: Japanese, Spanish, Portuguese, …; user's
rules of 2026-12-28, as on 国际组织); `roles.select()` drops postdoc titles, titles naming a U.S. security
clearance (TS/SCI, Top Secret, Microsoft's "CTJ"), pharmacists, roles the user named (`roles.NAMED`: "Shipping
Specialist", "Shipping and Freight Coordinator", "Shipping & Receiving", Apple's IS&T "HelpLine", fiber network build-out, customs (brokerage) specialists; 2026-12-29; Amazon's Denied Party Screening risk specialists and its loss-prevention specialists / experts but not their managers, AMXL / XLDS / XLFC area managers, Amazon's operations field-engineering project / program managers, migration delivery consultants, Amazon Connect applied-AI solutions architects and Apple's AFM and Personal Intelligence & Experiences AIML residencies (the other AIML residencies stay), Amazon Books' seasonal risk-management coordinators, 2026-12-31; later that day, each judged by its JD: every AWS ProServe
delivery consultant and ProServe AI/ML consultant (Amazon's opaque "Professional Services II - AMZ…" titles by their
summary, `roles.named_by_jd` in `run.excluded`), writing / editing roles (editors, technical writers, copywriters, writers;
UX content designers stay), hands-on video makers, Amazon Germany's Graduate / Junior Logistik Managers and Bereichsleitung
(floor managers, `roles.FLOOR_MANAGER`), 抖音生活服务's local-merchant sales and ByteDance CQC's copyright desk), occupational health and
safety (`roles.EHS`: EHS / WHS / HSE, Health & Safety, Arbeitssicherheit; counsel stays; 2026-12-29), manual labour (`roles.PHYSICAL`, user's rule of
2026-12-29: warehouse / fulfilment floor, forklift, material handlers, logistics technicians, food service, cleaning,
building trades, machine shop, maintenance trades such as Amazon's Mechatronics & Robotics Tech, drivers, data-centre
material associates), on-site data-centre technicians (`roles.DC_TECH`, user's rule of 2026-12-29: server / network /
facilities / controls technicians, installers, Apple's facilities operations-centre operators, their trainees and
hiring events; data-centre managers, engineers, trainers, programme managers and ByteDance's IDC specialists stay), Amazon's warehouse / delivery-station floor managers (`roles.floor_manager()`, user's rule of 2026-12-31: Area / Shift Managers, Schichtleiter, Bereichsleiter whose JD leads hourly associates through a shift, the Operations Supervisors / Gruppenleiter Logistik a level below (same JD; later that day), and the site Operations Managers over them (incl. Sr. / Transportation / ICQA / MBA Pathways, Betriebsleiter); maintenance (RME), data-centre, commissioning, DCCM, physical-security, NOC, volume-planning and Nexus managers stay, and so do operations managers of marketing, sales, trade compliance, partners, research and strategy) and store staff (`roles.store_staff()`: every
Apple Retail store role, "Store Advisor", Apple's "Community Specialist, Channel Retail", Amazon's "Retail Lead Associate", store clerks). Later on 2026-12-31 (user's rules, each judged by the JD's function): roles that need long medical training or a
clinical licence (`roles.MEDICAL`: nurses / nurse practitioners, physicians, psychiatrists, therapists, medical directors /
fellows, pharmacy managers, certified pharmacy technicians, Amazon's onsite medical representatives; patient advocates,
customer care, medical coders and clinical-trial operations stay), roles that need a law licence (`roles.LAW_TITLE`:
counsel, attorneys, lawyers, solicitors; `roles.law_licence` in `named_by_jd`: a degree text requiring bar admission),
roles that do only finance (`roles.PURE_FIN` without `roles.FIN_KEEP`: financial analysts, finance managers, product /
sales finance, FP&A; finance and strategy, structured finance, financing products, finance-industry sales and pricing
stay) and internal administrative support (`roles.SUPPORT`: executive business partners, office coordinators, business /
site administrators, staffing admins, onboarding coordinators, travel and expense; `roles.admin_by_jd` in `named_by_jd`:
the summary's first clause says administrative support, an office's day-to-day operations or a calendar and travel).
Same day: roles that do only legal work (`roles.PURE_LEGAL` without `roles.LEGAL_KEEP`: contracts managers, legal
analysts / programme managers / trainees, heads of legal, eDiscovery), pure graphic / brand / motion design
(`roles.GRAPHIC_TITLE` judged by `roles.graphic_by_jd`: gone unless the summary's first sentence is about a product
interface or design system), and US-only postings whose JD says it won't sponsor a visa (`roles.NO_SPONSOR` on the
whole JD: set as `no_sponsor` at each scrape for boards that list descriptions, else once when details.py reads the
posting and cached; `run.excluded` → "sponsor" when `regions == ["us"]`; Private Sector only).
Pure recruiting (「纯纯recruiter岗位不要」, same day): `roles.SUPPORT` also names talent specialists / associates and
candidate engagement, `ZH_SUPPORT` 高招 / 猎头, and `roles.recruit_by_jd` in `named_by_jd` drops a posting whose summary's
first clause is about finding or hiring candidates (not managers hiring their team, recruiting merchants / creators /
partners / experts for the business, recruiting systems, or talent-pool pages).
Logistics desk jobs (「Logistics Services Specialist (12-month Contract) 不要」, same day): `roles.logistics_desk`, a
logistics / shipping / fulfilment / inventory / transportation title at specialist / associate / coordinator level
(parts rooms, shipping and receiving, delivery exceptions, 3PL follow-up, yard moves) without `roles.LOGISTICS_KEEP`
(managers, planners, analysts, partnership, business development, training, cost, allocation, systems).
Later the same day the logistics rule grew to analysts and planners (Last Mile / Returns Coordinator, Network
Optimization Analyst, Last Mile S&OP Specialist: S&OP, demand / inventory planning, network optimisation; managers, compute
capacity planners stay); data-centre operations crews' managers and field engineers go (`roles.DC_OPS`: operations /
facilities / infrastructure-delivery / technician managers on any shift, DCO field engineers; DC programme, construction,
security, acquisition, capacity roles stay), and so do emergency-response desks (`roles.EMERGENCY_OPS`) and carrier / transport execution managers
(`roles.CARRIER_OPS`: 「不要 3PL Carrier Execution Manager」; carrier performance and compliance, linehaul / middle-mile
dispatch, delivery stations and DSPs, regional fleets, site transportation and logistics operations managers;
logistics programme / product managers, planning, supplier, partnership and settlement managers stay). Very small
startups go (「还在a轮的创业公司不要，或者seed轮的」, 「主要是筛掉超小公司」, 「没有明确确认种子轮就不卡」): `roles.EARLY_STAGE`, companies
whose latest round is a confirmed seed or Series A under $100M (checked 2026-12-31 by web search, round and date noted;
mega seeds, unconfirmed rounds and self-funded companies stay); `select()` returns [] for them. Re-check when a company
on it raises again.
Hourly pay goes too (「private小时薪水的不要」, same day; `run.hourly` in `run.excluded` → "hourly"): the first pay unit
the `salary` names is per hour; an annual figure first with an hourly note after it stays.
Generalist sales go too (「纯纯generalist销售不要，垂直领域的可以」, same day; `roles.generalist_sales` in `run.excluded` →
"sales"): a quota-carrying sales title (`roles.GEN_SALES`, not `roles.NOT_SALES`) naming no industry: a segment, region
or language doesn't count; an industry in the title / team (`roles.VERTICAL`) or the summary's first clause
(`roles.VERTICAL_SUMMARY`), a one-industry company (`roles.VERTICAL_ORGS`: Harvey, Legora, Rogo, Forus) or a technology
specialist (`roles.TECH_SPECIALIST`) keeps it.
Audit of 2027-01-01 (every posting since 2026-12-20 re-judged, Sonnet reviews; user's question 「有没有误筛漏筛」): customer-facing titles that also say ML engineer stay (`roles.CUSTOMER_FIRST`: forward-deployed, solutions engineers / architects, delivery consultants; 前线部署 / 现场部署 / 咨询架构师 / 交付 in Chinese titles, checked before 算法工程师), so do TPMs and (wet-lab) research associates; Goldman's corporate levels ("- Analyst") name no other role; SREs are engineers; ByteDance's R&D categories 研发 · 算法 / 机器学习 and R&D titles about inference, operators, heterogeneous compute, infra or algorithms are ML engineering (`ZH_RD_ENG`). Logistics: programme / account managers and 3PL integration stay (`CARRIER_OPS`), so do systems analysts, ERP / SAP, insurance, compliance, security and risk roles (`LOGISTICS_KEEP`); supply / demand / factory planners, stock and inventory control and supervisors go. Amazon's floor rule also covers Abteilungsleiter:in in Logistik, site / station managers and leads, ICQA managers, fulfilment-centre / line-haul / logistics supervisors, assistant general managers and "Sr Manager, Operations"; incident-detection, work-authorisation, investigation, secure-facility and ELM operations managers stay. "Attorneys General" is no attorney; site / utility / clinical / campus / construction contracts managers are not legal work; "Tech Lead" is no DC technician. Chefs, waitstaff and catering supervisors are manual labour; 编剧 and "Creative, Copy" are writers; `CHASE_BRANCH` also catches associate bankers anywhere in the title, assistant branch managers and branch ops leads; DoorDash's DashMart floor (unit "Order Fulfillment": shift leads, site / district / kitchen managers) is store staff; `NOT_A_ROLE_MORE` drops talent networks / pipelines / reserves, "Don't see your role", interest posts, spontaneous / general applications and test / template postings. JD rules: evaluation, benchmark, measurement and forward-deployed researchers are general research (`run.GENERAL_RESEARCH`); admin support listed with client service, sales or investment work is not admin (`admin_by_jd`); a recruiting word in brackets doesn't make a recruiter; sales: "Sales Operation(s)" is no seller, Copilot / Black Belt specialists are technology specialists, Twitch / streaming, shop / commerce, residential, treasury, 美妆 / 住宅 / 财资 are verticals.
Second pass the same day (the listed titles): engineers also by "Engr" / "Enginer", tech / technical leads, "MTS -", HDE (hardware), app-dev, compiler, QA-automation and tester titles, penetration testers, threat hunters, Uber's security technologists, JPMorgan's Technology Support I–III, algorithm tech leads / experts, chip / SerDes / ATE / failure-analysis hardware, an English "Engineer" in a Chinese title; an ML "behavior policy" or "policy fabric" is no policy role and Apple's internal "G&A Solutions Engineering" no customer team (AI red-teaming titles stay); summer associates / analysts and programmes for students are internships; MRI / imaging technologists are clinical; industrial hygiene, injury prevention and safety-training managers are EHS; ground handlers, robot operators / pilots, teleoperation techs, data-collection and test operators (not flight-test), shop foremen, field superintendents, loading docks, mail insertion, data entry, IBM's system service representatives and TikTok Shop's sort-centre supervisors are manual labour; TurboTax store advisors are store staff; support adds Rezeptionist:in, relocation, labour relations, leave-of-absence case managers, ER investigators, human capital, talent strategists, business assistants, meeting coordinators, travel operations, VAT, auditors, payment / invoice-to-pay / procure-to-pay and consolidation roles; pure finance adds "Director / Manager, Finance", financial systems, finance officers, JPMorgan's Finance & Business Management (F&BM) and product control; pure legal adds contract-lifecycle administration, outside-counsel management and IP-rights specialists; named adds ProServe migration consultants, 后期 / 视效 post-production and 原画 illustrators, marketing designers; logistics desk adds middle-mile and load planning, schedulers and officers; Amazon's floor rule adds "Site Manager, Operations" and "Manager II / III, Operations"; job fairs, talks and assessments are no vacancies. Both tabs: "Japanese Bilingual" and "with French" ask for the language; 年卒 / 新卒 and French technicien / développeur / ingénieur, Portuguese gerente / operações mark a foreign title.

Postings based **only in mainland China** that are not AI roles go too (user's rule of 2026-12-31,
`roles.mainland_only()` and `roles.names_ai()`: AI named in the title or team, as big tech's AI_ONLY test did; Hong Kong,
Macau and Taiwan are not mainland; nor is 「发展中国家」, developing countries; in Chinese titles `roles.ZH_AI_MORE` also counts Agent / HiAgent, 模型 (not a game's 3D / scene / character models), 智能 (not smart cockpits or hardware), 具身, 火山方舟, 数据标注 and a lowercase "ai": the audit of 2027-01-01 found ~95 ByteDance / Tencent AI roles such as 「Agent产品经理」, 「模型运营」, 「智能客服产品运营」 gone as non-AI). **Unpaid** roles go (user's rule of 2026-12-31, `run.unpaid()` in `run.excluded()`):
titles saying Unpaid / (Volunteer) / Volunteer Mentor …, or `salary` "无薪", which `details.PROMPT` writes when the JD
states no pay (a stipend is pay); paid roles managing volunteers stay. Postings that require **4+ years** of
experience are left out the same way (user's rules: 8+ on 2026-12-27, 5+ on 2026-12-28, 4+ on 2026-12-31, 「4年(含4年以上」,
`aijobs.run.MAX_YOE`; 国际组织 drops 5+; `scraper.run.min_years` on `yoe`, the reading 国际组织 uses). Deadlines: most tech boards state none;
the site shows 「未注明截止日期」 then. Postings **closed more than 7 days** ago are removed from the
data (user's rule, `run.CLOSED_KEEP`; boards often leave them up), before Claude reads them when
the board gives the deadline; within those 7 days the site hides them. Marked and starred jobs
keep their snapshot in the browser.

**Technical research** (user's rule of 2026-12-31: 「太 technical 的我做不了，比如算法，但是 general research
还可以」): research-track postings (`roles.track`) are classified once by `aijobs/depth.py` from title and summary
(Claude, no JD re-read; cache `docs/ai/data/depth.json`, `technical` / `general`), and `run.excluded()` leaves out
the technical ones (algorithms, model training / post-training / RL, generative or multimodal models, ML systems,
robotics, optimization models in code, vulnerability research, lab or computational natural science; the labs'
alignment / safety researchers too). General research stays: policy, social-science / economics impact, user / UX,
market and industry research, forecasting and strategy, evaluation / benchmark design, research operations. A user's
「不要 X」 for a posting is judged by its JD's core function, not by the title (user's rule of 2026-12-31).

## Claude extras

`aijobs/details.py` writes `yoe`, two-sentence Chinese `summary`, `degree` (Chinese, required vs.
preferred), `lang_req`, `nationality` and `posting_lang` (VERSION 2, 2026-12-28: every posting was read once
more for these, with the user's leave), and `location` / `deadline` / `salary` from the JD (only where the board left them
empty); `aijobs/translate.py` writes Chinese titles (titles already in Chinese are skipped). yoe
and degree **only as stated in the text**, "" otherwise. At most 400 postings per run. A big
backlog (2026-12-28: ~19,600 after big tech was opened up) is read by `aijobs/backlog.py` (user's
wish: as fast as possible): one fetch, then chunks of 1,000 under the daily lock, each merged,
committed and pushed; waits an hour at Claude's usage limit; log `~/Library/Logs/job-tracker/backlog.log`. The site's
experience filter (「3 年以下」 / 「3 年」 / 「未注明年限」; 「3–4 年」 until 4+ postings were dropped on 2026-12-31, 5 / 5+ before 5+ were) reads the years from the yoe text in the browser
(`yoeYears()` in `docs/ai/app.js`: the first "N 年", the lower end of a range).

## Scheduled run

`scraper/retry.py` (hourly, launchd) re-runs this tab's failing sources too (`main(only=...)`).
`scraper/daily.py` calls `aijobs.daily.update()` after its own commit and before the push:
scrape (child process, killed after 45 min) → Claude extras → health alerts → commit only
`docs/ai/data/{jobs,details,zh}.json`. `python3 -m aijobs.daily` does the same by hand under the
shared `.cache/daily.lock` (never pushes).

## 「处理 Private Sector 新岗位」 (manual fallback)

The phrase was 「处理 AI 新岗位」 until 2026-12-31 (user's wish); the site's reminder button copies the new one.

`python3 -m aijobs.pending export` → write `.cache/pending-ai/out_NN.json`
(`{id: {yoe, summary, location, deadline, salary, degree}}`, rules as in `aijobs/details.PROMPT`)
and `zh_00.json` (`{title: "中文"}`, keep product names, levels and acronyms) →
`python3 -m aijobs.pending apply` → commit the three `docs/ai/data` files and ask the user to push.

A deadline before the posting date is the org's slip: `scraper.common.impossible_deadline()` (both tabs'
run.py before the closed check, and the end of each `details.merge()`) clears it and keeps the date in
`deadline_typo`; the site shows 「未注明截止日期」 with a tooltip (user's wish of 2026-12-31; UNESCO's Dakar consultants).

The site's reminder (「N 个岗位还没有经验要求和中文概述」) counts postings not read yet, leaving out `jd_wait`
ones (`details.merge()`: tried, but the site refused, throttled or failed; `later` / `tries` in the cache),
which it only mentions; a posting read with an empty summary counts as `no_jd`. The manual fallback's
`unavailable.json` marks `later` (the scheduled run tries again), not 「no description」 (2026-12-31).


User's answers of 2027-01-02: applied-AI engineers in a customer-facing unit stay (`roles.APPLIED_AI_ENG` + `CUSTOMER_UNIT`: OpenAI Go To Market · Technical Success / OpenAI for Gov, Anthropic's unit "Applied AI", Mistral Solutions, Cognition Customer Engineering, Baseten Forward Deployed Engineering; product teams' applied-AI engineers still go). Titles in a Romance language go even before the JD is read (`scraper/run.py` foreign_posting: a Romance accent outside place names, or 3+ French / Spanish stop words, in a title with no plain-English part); German titles stay. "Abteilungsleiter:in in der Logistik" is floor management. The borderline roles of the audit (JPMorgan research / quant, Google Aircraft Captain) stay.
