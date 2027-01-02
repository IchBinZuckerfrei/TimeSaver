# TimeSaver job tracker

Scrapers for international-organization job boards → `docs/data/jobs.json` → GitHub Pages (`docs/`).
Everything runs on the user's Mac; GitHub only hosts the results (no Actions workflow).
Sources: one module per organization in `scraper/sources/` (`ORG` + `fetch()`, optional
`describe(job)`; shared adapters in `scraper/common.py`); `python3 -m scraper.run who unicef` tests a
few modules without writing files. Postings the user finds outside those career sites (e.g. a call on
an organization's own page) go by hand into `scraper/extra.json`. Left out (`run.wanted`, the user's
rules): drivers, security guards and other manual labour (carpenters, labourers, cleaners, cooks, trades; 2026-12-29), roles that do only HR (`run.HR_ROLE` titles without finance / project / logistics words, `run.HR_MIXED`; 2026-12-31), roles that do only procurement (`run.PROC_ROLE` without `run.PROC_MIXED`; 2026-12-31), roles that do only office chores (`run.OFFICE_ROLE` without `run.OFFICE_MIXED`: office / administrative / team / executive assistants, receptionists, general services; 2026-12-31), roles that only manage budgets (`run.BUDGET_ROLE` without `run.BUDGET_MIXED`; 2026-12-31), roles that do only finance (`run.FIN_ROLE` without `run.FIN_MIXED`: finance / accounting / treasury / payroll / payments titles, also with admin, HR, procurement, budget or grants; finance as a subject (climate, biodiversity, blended, local finance, financial sector, markets, investment, financial crime), programme / project, risk, audit, data / IT / systems and operations generalists stay; 2026-12-31, 「如果纯纯财务不要」), roles that do only routine administration (`run.ADMIN_ROLE` without `run.ADMIN_MIXED`; admin no longer makes an HR / procurement / budget title mixed; an administration named as a subject or institution, "Civil Aviation Administration … Expert", "Public Administration", is not office work; 2026-12-31), stores clerks (`run.STORES_ROLE`: receiving and inspection, property management assistants, warehouse / stores assistants; 2026-12-31), clinical roles that need long medical training (`run.MEDICAL_PRO`: nurses, midwives, doctors / medical officers, pharmacists, radiographers, medical lab technologists, veterinarians …; public-health roles stay; 2026-12-31), UN DESA, UNESCO, UNDP, CTBTO, UNFPA, WRI, GIZ, UNFCCC, WFP, IUCN and OECD internships (`run.NO_INTERNS`, `run.NO_INTERN_UNIT` for UNFCCC's posts on careers.un.org; WRI, UNFCCC, WFP, IUCN and OECD 2026-12-31 (OECD: 「不要oecd实习」); GIZ 2026-12-31, 「不要giz的实习生」: its Praktikum grade, Referendar posts included, and Ausbildung apprentices), internships based in Beijing, postings based only in India (`aijobs/roles.india_only`,
shared by both tabs) or only in Myanmar (`roles.myanmar_only`, both tabs; 2026-12-31, 「不要缅甸的岗位」), UN P3 / P4 / P5 / P6 / D1 / D2 posts and ASG / USG (`run.senior_un`, `run.TOP_LEVEL`; P3 since 2026-12-31, 「un的p3也不要把」; a range like P2/P3 stays), UNDP's NB-1 band, posts open only to staff
(`run.internal_only`: UNDP tiers 0-2, "internal / affected staff only") or to nationals of a country other
than China (`run.nationals_only`: NO-A…D, NPSA, NPP, national consultants, "… nationals only", JPOs not
sponsored by China, or the JD's `nationality`; national posts based in China stay, and so do restrictions
a Chinese national meets: member states of an organization China belongs to, "not a national of the duty
station's country" away from China), postdoc / PhD-student
titles (`aijobs.roles.PHD_TITLE`), postings written in a language other than English, Chinese or German
(`run.foreign_posting`: the JD's `posting_lang`, whose first-named language is taken as the main one, so "法语和英语" goes and "英语和法语" falls back to the title; else the title, where a bilingual title with an English role part waits for the JD), titles asking for another language (`run.title_language`: "(Japanese Speaking)", "Bilingual Spanish"; a choice that includes English, Chinese or German stays; also on the Private Sector tab), and, by the Claude extras, a required
language other than English, Chinese or German (`lang_req`, `run.other_language_required`; French went on
2026-12-28; every 以及/；-separated group must be met, 「之一 / 任一 / 其一」 makes a group a choice, and
"another official language of FAO" counts as open), a PhD requirement (`degree`, `aijobs.roles.phd_required`:
a doctorate with no master's / bachelor's / equivalent-experience path, J.D. and M.D. not counted, nor a PhD asked only of some roles of a pool, 「研究岗位需博士」, `roles.SOME_ROLES`) or a
requirement of 5+ years of experience (`run.MAX_YOE`: 8, then 6, then 5 on 2026-12-28; `yoe`, `run.min_years`).
`min_years` reading (audited 2026-12-28 against a Sonnet review of 290 yoe texts): clauses split on ；。;
a clause naming a degree or level (or 或-alternatives after a comma) is a path, the lowest non-doctorate path
counts (a doctorate-only path lowers nothing; 「学士学位加 12 年」 is 12, not a cut); 「可减 / 替代 / 抵」 cuts count
only when below that; clauses starting 另 / 此外 / 同时 and 另需 after a degree are further requirements, and the
highest of those raises the figure (5 years of management and 10 of critical facilities → 10); 优先 / 理想 /
preferred clauses and time windows (近五年内) don't count; English "N years" is read too. Audit of 2026-12-31: a university
degree / 学历 that takes years off counts like a degree (「相关大学学历可抵 2 年」 5 → 3), so does a bare 「减」, but not when
the result is stated (「有学士学位者减 2 年（5 年）」 → 5); 「最多 3 年学习可折抵」 takes 3 off (`run.STUDY_REDUCE`); 中等教育
names a path; 「（4 级）」 level notes and clauses after 「分级：」 are one path per level (the lowest counts). Audit of 2027-01-01: 「N 年（优先具有…经验）」 / 「（最好为…）」 prefer the kind of experience, not the years (only 「N 年（优先）」, 「（优先，…）」 and 「N 年以上优先」 are soft); 「硕士或博士需 N 年」 is one path, not a doctorate-only one; 「否则需 N 年」 is a fallback path; 「硕士可替代博士」 is no substitute of years; a clause ending 「为优先条件」 / 「者优先」 is a preference; 「A 年…，且 B 年…」 (no degree, 或 or 优先 in that clause) needs both.
Nationality (same audit): 「须非派驻国国籍」 is "not a national of the duty station" (kept away from China); a stated
restriction that also accepts work-permit holders is a right-to-work rule and stays (`run.WORK_PERMIT`; not when the
permit is required on top, 「并须持有工作许可」); "(Open to non-Afghan nationals)" / "not for hungarian nationals" don't
make a national post (`run.NOT_FOR_NATIONALS`); "for vietnamese national", "National … Consultant" (not subjects like
National Referral Mechanism), "Local Consultant" and FAO's "National Operations / Administrative Assistant" do
(`run.NATIONAL_TITLE_MORE`). "其他两种或以上联合国正式语言" (interpreters) is not met by English and Chinese (`run.SEVERAL`). Standing calls
(EOIs, talent pools, spontaneous applications, WHO's General Profile, CGIAR / ICAO / UNITAR rosters, BSTDB's
internship call, MIT FutureTech's expression-of-interest forms) stay, marked
`standing` by their modules (`boards.standing` for the board sources); `run.standing_deadline` gives them
a deadline two months after posting (first seen if no posting date; an earlier stated one stays) and
`deadline_standing`; the site tags them 常年开放. `docs/rules.js`
shows each job page's own filter rules (plus the shared ones) at its top: keep it in step when a rule changes.
Answering bot challenges (checked 2026-12-27; a failing source keeps its last postings until
they close): IFAD (job.ifad.org, no feed anywhere) and ADB behind Cloudflare, and UNFCCC, whose
Incapsula wall now also refuses the r.jina.ai reader (not on careers.un.org or ReliefWeb either).
All of afdb.org (even robots.txt) answers scripts with a Cloudflare challenge, so `sources/afdb.py` reads
UNjobnet's repost of AfDB's openings (`scraper/unjobnet.py`; its robots.txt allows crawlers); IFAD falls
back to the same while its own site refuses (user's wish of 2026-12-28). UNFCCC did too until 2026-12-31, when the user
ruled the repost not an official channel (「unfccc这个渠道有问题,不是官方渠道」): it now fails while unfccc.int refuses.
ADB falls back to its own vacancy feed (`adb.FEED`: no grade, location or closing time, so known
postings keep theirs) and `adb.describe` raises `common.Later` while its posting pages are challenged.
Some Workday tenants (UNHCR, WEF, WTO, IMF, RMI, …) answer with a Cloudflare challenge served as HTTP
429 (`cf-mitigated: challenge`, no Retry-After), not a rate limit: `common` sends Workday requests 1.5 s
apart, never retries a challenge (other 429s / 5xx get a backoff), raises `common.Challenged` (a
`Later`) and leaves that host alone for 15 min; sources that swallow detail errors re-raise it.
The challenges come and go (the user's rule of 2026-12-28): `scraper/retry.py` re-runs the failing
sources every hour (see below). UNICEF's WAF blocks the IP for
~15 min after a few requests (6 posting pages at one a minute), so `unicef.describe` reads posting
pages 2 min apart, 15 a run, and raises `common.Later` once refused (details.py then holds the
posting without counting a try).
CEPI, Afreximbank and EIB are not read (their modules were removed on 2026-12-31, the user's wish: 「不要CEPI任何岗位」,
「所有Afreximbank的岗位都不要」, 「eib的岗位都去掉」).
FAR.AI, Epoch AI, CAIS, UK AISI, Ember and ClimateWorks moved to the Private Sector tab (`aijobs/sources/`) on 2026-12-31, the user's wish,
and later that day Gavi, Global Fund, GovAI, RMI, CPI, ISA, Apollo Research, Bridgespan and Plan International (METR and Rystad Energy were on both tabs and are now only there).
`scraper/sources/unv.py` reads UN Volunteers' public assignment search (app.unv.org JSON API), onsite
assignments only (user's rule of 2026-12-31; online volunteering left out); national UNV assignments carry a
"National UN Volunteer" grade, so `run.nationals_only` drops them away from China.
Added on 2026-12-31 (user's list): GIZ (`giz.py`, jobs.giz.de's BeeSite JSON search; grade = career level and
contract type, "Inlandsmitarbeiter/-in" / "Auslandsmitarbeiter/-in"; no national-staff postings there), Plan
International (`plan_international.py`, SuccessFactors pages; deadline_at from the page's validThrough, a UTC instant; moved to the Private Sector tab later that day),
GPPi (`gppi.py`, its jobs page; no openings yet, so the link parsing is unproven) and Bridgespan (`bridgespan.py`,
Taleo Business Edition; moved to the Private Sector tab later that day). Not readable by a script: ADB's consultant system (CMS / CSRN, an empty Oracle page; adb.org is
challenged) and UNRISD (its vacancy API needs a token); GPE's careers table moved with GPE to the Private Sector tab.
The Yale Peace Fellowship (Jackson School) call for the 2027 cohort closed on 2026-09-09; add it to `extra.json` when
the next call opens.
`scraper/sources/un_careers.py` keeps careers.un.org postings of the secretariat departments and of UNFCCC,
UNITAR and UNU (their own modules don't cover careers.un.org).
Where an org states a closing date but no time, its module may set `DEADLINE_TZ` (the user's rules:
UNHCR → Geneva, AIIB → Beijing, EBRD → London; a dict maps units: CGIAR's IWMI → IST); `run.zone_deadline` then sets `deadline_at` to 23:59 there and `deadline_assumed`.

The site's second tab, 「Private Sector」 (all roles at big tech, AI labs and the other watch-list
companies; no engineering roles but customer-facing ones, no HR), is `aijobs/` → `docs/ai/`; see `aijobs/CLAUDE.md`
(also for 「处理 Private Sector 新岗位」). `scraper/daily.py` runs it via `aijobs.daily.update()` after its own
commit.

The third tab, 「知识库」 (`docs/kb/`), is the user's AI-safety knowledge base, written by hand and not
touched by the daily run: 信息 / 知识 are static HTML in `docs/kb/index.html`; 课程 / 申请 are cards
rendered by `docs/kb/app.js` from `docs/kb/data/kb.json` (`programs`: stage 0–3, track, section
`courses` / `apply`, status `open|rolling|upcoming|closed|ended|unknown|self`, `deadline`, eligibility,
`degree`, `phd_required`; `resources`: plain links keyed by name; `people`: the researchers,
cards by direction with current role, earlier roles and education, only as a homepage, employer page
or similar source states, doubts in `bio_note`; handles never guessed from the name). 申请 is the first and
default view. Each card can be starred and marked 已申请 or 归档 (user's wish of 2026-12-28; this browser's
`kb:starred` / `kb:marks`, keyed by program name): a marked program leaves 全部状态 / 可申请 for the
已申请 / 已归档 filters. The roadmap (Stage 0–3 × track) and
the link lists are `ROADMAP` / `LISTS` in `app.js`, matched to `kb.json` by name. Same rules as the
job tabs: eligibility, degree and dates **only as stated on the official page**, "" otherwise, with
anything taken from search snippets or third parties said so in `note`; programs that require a PhD
stay in the file with `phd_required: true` and the page leaves them out (and names them). 「更新知识库
申请情况」: re-check the official pages, edit `kb.json` (and its `updated` date), commit and push.

「个人工作台」 (`docs/home/index.html`, one self-contained page, first in every page's `.sites` nav) is the
hub for the three tabs: it reads their data files and this browser's marks (`jobMarks` / `jobStars`,
`ai:` prefix; 知识库's `kb:starred` / `kb:marks`) for the figures. The site root is still 国际组织.
Its 「降价追踪」 section lists clothes the user watches, from `docs/home/data/prices.json` (`items`:
shop, name, `name_zh`, color, url, currency, `target` or null, `history` of `{date, price, list (the
crossed-out price while on sale), soldout}`, `image` = product photo url, optional; `checked` = date of the last check).
Massimo Dutti photos come from its image host, which answers scripts: `static.massimodutti.net/3/photos/<year>/<I|V>/0/1/p/
<model>/<quality>/<colour>/<model><quality><colour>_1_1_3.jpg` (364×546; l06440720 → 6440/720, the colour code by trying);
the other shops' photo urls are on their product pages (Chrome). Cards without one show a hanger. An item with
`kind: "link"` (the Aritzia cart) is a link card: it shows its `note` and is not price-checked. The shops (Massimo
Dutti, COS, & Other Stories) answer scripts with Akamai bot challenges, so there is no scraper:
「查一下大衣价格」 means opening each url in the user's Chrome (Claude in Chrome), reading the price
the page shows, appending one history entry per item, setting `checked`, and committing.

## Local scheduled run

- The repo lives in `~/job-tracker`; `~/Desktop/job-tracker` is only a symlink (macOS blocks launchd
  jobs from reading ~/Desktop). Use the real path in launchd and scripts.
- launchd job `local.job-tracker.daily` (template: `launchd/local.job-tracker.daily.plist`, installed
  in `~/Library/LaunchAgents/`) runs `python3 -m scraper.daily` once a day at 4:00 New York time (launchd had been firing it at 7:00 New York
  after a time-zone change until it was reloaded on 2026-12-31, the user's wish: 「纽约4点跑吧」) with miniforge
  Python (`/Users/fermi/miniforge3/bin/python3`): pull → scrape → Claude extras → health check
  (macOS notification) → commit `docs/data/{jobs,details,zh}.json` → push. Log:
  `~/Library/Logs/job-tracker/daily.log`. `--no-push` for testing.
- launchd job `local.job-tracker.retry` (`launchd/local.job-tracker.retry.plist`, every hour) runs
  `python3 -m scraper.retry`: when either tab's `jobs.json` marks sources failing and the daily lock
  is free, it pulls, re-runs only those (`run.main(only=...)` / `aijobs.run.main(only=...)`: every other
  source keeps its postings, status and extras; Claude reads only the returning sources' postings,
  `RETRY_BUDGET` 200k for both tabs), and commits (「Retry: … back」) and pushes a tab's files when any
  came back, else restores them. Same log.
- Claude is called through the local `claude` CLI (the user's Claude Code login; no API key), in
  `scraper/llm.py`: `details.py` writes experience (`yoe`), two-sentence Chinese `summary`, and
  `grade` / `location` / `deadline` from the JD (used only where the scraper left them empty), and
  required `languages` (Chinese, required vs. desirable, e.g. "英语（必需）；法语（优先）") and
  `lang_req` (only the required languages other than English, e.g. "法语"; shown next to yoe), and the
  contract length `duration` (e.g. "1 年（可续）"; WHO and IAEA list it, so their scrapers set it);
  `degree`, `nationality` (a restriction by nationality or citizenship, "" if anyone may apply) and
`posting_lang` (the JD's language; all since VERSION 5, 2026-12-28, when every listed posting was read once
more with the user's leave); `translate.py` writes Chinese titles for every listed posting. Rules: yoe, languages and duration **only as
  stated in the text**, never inferred from grade, title, duty station or outside sources; "" when
  the text states no number of years / no language requirement. The site shows all of these on
  each card, so every posting should have them.
- Claude usage is the user's own, so keep it small: Haiku by default (Sonnet only as fallback,
  never Opus for bulk reads); each posting is read once (no re-reads to backfill a new field);
  `CLAUDE_TOKEN_BUDGET` (default 2,000,000 per run since 2026-12-28, the user's choice; 国际组织 may use
`CLAUDE_MAIN_SHARE` = 40% of it, the AI tab gets the rest) caps a run, and once a
  call shows Claude's usage limit, every later call raises `llm.Stopped` without starting the CLI.
  Callers leave stopped postings for the next run without counting a try.

## 「处理新岗位」 (manual fallback)

The scheduled run normally does this. If asked anyway: `python3 -m scraper.pending export` → write
`.cache/pending/out_NN.json` (`{id: {yoe, summary, grade, location, deadline, languages, lang_req, duration}}`, rules as in
`details.PROMPT`) and `zh_00.json` (`{title: "中文"}`, keep grade codes and acronyms) → `python3 -m
scraper.pending apply` → commit the three data files and ask the user to push.

Keep code 3.9-compatible. Don't add bot-protection workarounds to scrapers.

A deadline before the posting date is the org's slip: `scraper.common.impossible_deadline()` (both tabs'
run.py before the closed check, and the end of each `details.merge()`) clears it and keeps the date in
`deadline_typo`; the site shows 「未注明截止日期」 with a tooltip (user's wish of 2026-12-31; UNESCO's Dakar consultants).

The site's reminder (「N 个岗位还没有经验要求和中文概述」) counts postings not read yet, leaving out `jd_wait`
ones (`details.merge()`: tried, but the site refused, throttled or failed; `later` / `tries` in the cache),
which it only mentions; a posting read with an empty summary counts as `no_jd`. The manual fallback's
`unavailable.json` marks `later` (the scheduled run tries again), not 「no description」 (2026-12-31).

Audit of 2027-01-01 (「现在所有的规则都apply了吗？有没有误筛漏筛」: every posting of both tabs since 2026-12-20 re-judged, Sonnet reviews of each rule's drops and of the listed titles): a slug title "national-international … consultant" is no national post; "non-Solomon Islands nationals" (several words) opens a post; WEF's P grades are its own (`OWN_P_SCALE`); an evaluation or review of a budget is no budget job, nor French climate-adaptation project finance; "Snr Executive Support Asst" and a title that is only "Assistant" are office chores; calls for suppliers ("Pre-Qualification of Suppliers") are no jobs. Both tabs: 「当地语言」 is met where that is English (UK, Ireland, US, Canada, Australia, Singapore …, `LOCAL_OK`); an unnamed 「另一种欧洲语言 / 外语 / 第二语言」 is open (German or Chinese counts); "(French)" or "with Dutch Language" in a title asks for it (a list with "/" or "," is a choice); a French title's "H/F" marks a French posting; a PhD requirement with a lower-degree path in any clause (also before the PhD one) is not required.


User's answers of 2027-01-02: a consultant's fee pegged to a P level (UNIDO ISA-P3, UN Women / UNFPA International Consultant P4, WFP CST 2) is no staff P grade (`NON_STAFF` in senior_un); temporary appointments at P3 still go. Titles in a Romance language go before the JD is read (foreign_posting, both tabs); German titles stay. The borderline mixed posts of the audit (UNOPS PMSO, IOM Resources Management Associate, CGIAR Operations Manager / Greenhouse Technician) stay.
