"""Run every source, merge into docs/data/jobs.json.

    python -m scraper.run               # all sources
    python -m scraper.run imf undp      # only these modules (for testing; prints, doesn't save)
"""
import calendar
import importlib
import json
import pkgutil
import re
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from aijobs.roles import PHD_TITLE, india_only, myanmar_only, phd_required  # same rules on both tabs
from scraper import details, sources, translate
from scraper.common import get, html_text, impossible_deadline, job, local_instant

RETRY_PAUSE = 90  # seconds
CLOSED_KEEP = timedelta(days=7)  # closed postings stay this long (the site's 隐藏已截止 hides them), then go
DATA = Path(__file__).resolve().parent.parent / "docs" / "data" / "jobs.json"
# postings found outside the career sites we scrape (e.g. a call for applications on an organization's
# own page), listed by hand: [{"org", "title", "url", optional "deadline", "deadline_at", "location",
# "grade", "unit"}]. They join that org's postings, get the Claude extras and go 7 days after closing.
EXTRA = Path(__file__).resolve().parent / "extra.json"
# postings the user doesn't want listed (by title): drivers, incl. Driver/Clerk and Spanish/French/Portuguese
# and security guards (保安; not security assistants / officers, who coordinate security)
UNWANTED = re.compile(r"(?i)\bdrivers?\b(?! of\b)|\bchofer|\bmotorista|\bconduct(or|ora|or\(a\)) vehicular|"
                      r"\bchauffeur|\bguards?\b|\bguardia\b|\bvigilante|\bagente de seguridad|"
                      r"\bagent(s)? de s[ée]curit[ée]|\bgardien|\bwatch(man|men)\b|"
                      # manual labour (user's rule of 2026-12-29)
                      r"\bcarpenters?\b|\bcarpintero|\bmenuisier|\blabou?rers?\b|\bman(œ|oe)uvre\b|\bcleaners?\b|\bjanitor\w*|"
                      r"\bcustodian\w*|\bcooks?\b|\bcocinero|\bplumbers?\b|\bplomero|\belectricians?\b|\belectricista|"
                      r"\bwelders?\b|\bmechanics?\b|\bmec[aá]nico|\bhandym[ae]n\b|\bgardeners?\b|\bjardinero|\bforklift\b|"
                      r"\bwarehouse\s+(?:workers?|associates?|hands?|helpers?|labou?rers?)\b|\bloaders?\b|\bpackers?\b|\bporters?\b|"
                      # not a job: calls for suppliers (audit of 2027-01-01, CGIAR's "Pre-Qualification of Suppliers")
                      r"\bpre-?qualification\s+of\s+(?:suppliers|vendors|firms|contractors)\b")
# nor UN DESA internships (UN Careers gives the department as unit; grade "Intern")
DESA = re.compile(r"(?i)\beconomic and social affairs\b|\bDESA\b")
INTERN = re.compile(r"(?i)\bintern(ship)?s?\b|\b(praktik(um|ant\w*)|pasant[ea]s?|pasant[ií]a|becari[oa]s?|stagiaire|"
                    r"est[aá]gio|estagi[aá]ri[oa]|tirocinio|stagista|auszubildende?|ausbildung)\b|インターン|实习")
# roles that do only HR (user's rule of 2026-12-31, 「国际组织不要所有单纯做人力资源的岗位」): HR officers / assistants /
# managers / interns, people & culture, talent development and acquisition, recruiters, compensation and benefits,
# HR data, staff engagement. A title that also names finance, projects or logistics is mixed work and stays (admin,
# procurement and budget don't mix: they are left out themselves, 2026-12-31); UNICEF's "Batch recruitment …" titles and recruitment-fraud research are not HR roles.
HR_ROLE = re.compile(r"(?i)\bhuman resources?\b|\bHR\b|\bpeople\s*(?:and|&)\s*culture\b|"
                     r"\bpeople\s+(?:development|data|operations|partners?|analytics)\b|"
                     r"\btalent\s*(?:acquisition|development|mobility|management|&\s*people)\b|\brecruiters?\b|"
                     r"\bcompensation\s*(?:and|&)\s*benefits\b|\bressources humaines\b|\brecursos humanos\b|"
                     r"\bculture\s+and\s+engagement\b|人力资源|招聘专员|人事专员")
HR_MIXED = re.compile(r"(?i)financ\w*|\boperations\s+manager\b|\bproject\b|"
                      r"\bprogramme\b|\bprogram\b|logistic\w*|财务")
# Roles that do only procurement (the user's rule of 2026-12-31: 「国际组织纯纯procurement的岗位去掉」): procurement,
# purchasing, sourcing, buyers, contract officers, tenders. A title that also names admin, finance, HR, logistics /
# supply chain, projects, operations, legal, audit, grants or engineering is mixed work and stays.
PROC_ROLE = re.compile(r"(?i)\bprocurement\b|\bpurchas(?:ing|er)\b|\bsourcing\b|\bbuyers?\b|"
                       r"\bcontracts?\s+(?:officer|assistant|associate|specialist|analyst|manager|management|administrator)\b|"
                       r"\bachats?\b|\bmarchés\b|\badquisiciones\b|\bcompras\b|\btenders?\b|采购|招标")
PROC_MIXED = re.compile(r"(?i)financ\w*|budget|\bHR\b|human resources|logistic\w*|supply\s*chain|\bproject\b|"
                        r"\bprogramme\b|\bprogram\b|\boperations?\b|legal|audit|\bgrants?\b|\bassets?\b|travel|"
                        r"engineer\w*|design|talent|财务|物流|项目")
# Roles that do only office chores (the user's rule of 2026-12-31: 「国际组织纯纯干办公室杂活的，比如Workplace and
# Accessibility Assistant去掉」): office / administrative / team / executive / personal assistants, receptionists,
# general services, registry and mail clerks, messengers, facilities assistants, administrative support rosters.
# A title that also names finance, budget, procurement, programme / project, HR, logistics, research, communications,
# data, IT, legal or grants is mixed work and stays; administrative officers (who run admin) stay.
OFFICE_ROLE = re.compile(
    r"(?i)\bworkplace\s+(?:and\s+accessibility\s+)?assistants?\b|\baccessibility assistants?\b|"
    r"\boffice\s+(?:assistant|clerk|support\s+assistant|attendant|helper)s?\b|\breceptionists?\b|\bgeneral services\b|"
    r"\badministrative\s+(?:assistant|associate|clerk|support)s?\b|\badmin(?:istration)?\s+assistants?\b|\bteam assistants?\b|"
    r"\b(?:office|bilingual|administrative|legal|medical)\s+secretar(?:y|ies)\b|\bregistry\s+(?:clerk|assistant)s?\b|"
    r"\bmail\s*(?:room)?\s+(?:clerk|assistant)s?\b|\bmessengers?\b|\bfacilit(?:y|ies)\s+(?:assistant|clerk|attendant)s?\b|"
    r"\b(?:personal|executive)\s+assistants?\b|\bassistante?\s+administrati\w+|行政助理|前台|文员|"
    # audit of 2027-01-01: "Snr Executive Support Asst", a title that is only "Assistant" (grade and brackets aside)
    r"\bexecutive\s+support\s+(?:asst|assistant)\b|^\s*assistant\s*(?:\([^)]*\)\s*)*(?:,?\s*G-?\d\b.*)?$")
OFFICE_MIXED = re.compile(r"(?i)financ\w*|budget|procurement|programme|\bprogram\b|project|\bHR\b|human resources|"
                          r"logistic\w*|research|communicat\w*|\bdata\b|\bIT\b|legal(?!\s+secretar)|\bgrants?\b|"
                          r"resource mobili|财务|项目")
# Clinical roles that need long medical training (the user's rule of 2026-12-31: 「国际组织nurse这种需要长期医学培训的
# 去掉」): nurses and nurse assistants, midwives, doctors / physicians / medical officers, surgeons, pharmacists,
# dentists, psychiatrists, clinical psychologists, physiotherapists, radiographers / radiology technologists,
# anaesthetists, paramedics, medical laboratory technologists, veterinarians. Public-health work (health officers,
# epidemiologists, nutrition) and clinic medical assistants (intake, records) stay.
MEDICAL_PRO = re.compile(
    r"(?i)\bnurs(?:e|es|ing)\b|\bmidwi(?:fe|ves|fery)\b|\bphysicians?\b|\bmedical\s+(?:doctor|officer|practitioner|specialist)s?\b|"
    r"\bdoctors?\b(?!al)|\bsurgeons?\b|\bpharmacists?\b|\bdentists?\b|\bpsychiatrists?\b|\bclinical\s+psychologists?\b|"
    r"\bphysiotherapists?\b|\bradiograph(?:er|ers|y)\b|\bradiology\s+technolog\w+|\ban(?:a)?esthe(?:tist|siologist)s?\b|"
    r"\bparamedics?\b|\blaboratory\s+technologists?\b|\b(?:medical|clinical)\s+laboratory\b|\bveterinar(?:ian|ians|y\s+officer)\b|"
    r"护士|医生|医师|药剂师|助产")
# Stores clerks (the user's rule of 2026-12-31: 「RECEIVING AND INSPECTION ASSISTANT, G4不要」): receiving and
# inspection of goods, property management / control assistants, warehouse and stores assistants, storekeepers,
# inventory clerks - checking deliveries and keeping stock records in a warehouse. Supply officers stay.
STORES_ROLE = re.compile(r"(?i)\breceiving\s+(?:and|&)\s+inspection\b|\bproperty\s+(?:management|control)\s+(?:assistant|clerk)s?\b|"
                         r"\bwarehouse\s+(?:assistant|clerk|keeper)s?\b|\bstore\s*keepers?\b|\bstores?\s+(?:assistant|clerk)s?\b|"
                         r"\binventory\s+(?:assistant|clerk)s?\b|仓库管理员|库管")
# Roles that only manage budgets (the user's rule of 2026-12-31: 「纯纯管budget的去掉」): budget officers, analysts,
# assistants, budget control / monitoring (also a finance associate whose role is budget monitoring). A title that
# also names programme work, grants, data, capacity building, projects, admin, procurement, HR or audit stays.
BUDGET_ROLE = re.compile(r"(?i)\bbudget(?:ary)?\b|预算")
BUDGET_MIXED = re.compile(r"(?i)\bprogram(?:me)?\s+(?:officer|specialist|manager|analyst|associate|assistant)\b|\bgrants?\b|"
                          r"\bdata\b|capacity|\bproject\b|\bHR\b|human resources|audit|项目|evaluat\w*|\breview\b|strat[ée]gi\w*")
# Roles that do only routine administration (the user's rule of 2026-12-31: 「纯纯日常行政去掉」): administration /
# administrative / admin in the title (Administration Associate, INTERN - ADMINISTRATION, PSP Assistant (Admin),
# HR administration). A title that also names finance / accounting, programme or project work, logistics, research,
# communications, data, IT or systems (CRM / application administration), legal or grants stays.
ADMIN_ROLE = re.compile(r"(?i)\badministrat(?:ion|ive)\b|\badmin\b|行政")
ADMIN_MIXED = re.compile(r"(?i)financ\w*|account(?:ing|ant)s?|\bprogram(?:me)?\b|project|logistic\w*|research|communicat\w*|"
                         r"\bdata\b|\bIT\b|develop\w*|system|application|database|network|\bCRM\b|software|legal|"
                         r"\bgrants?\b|财务|项目|"
                         r"\b(?:public|civil aviation|aviation|tax|customs|land|justice|health|electoral)\s+administration|"
                         r"\bexpert\b")  # an administration as a subject or institution, not office work
BEIJING = re.compile(r"(?i)\bBeijing\b|北京")  # no internships based there (the user's rule of 2026-12-28)
NO_INTERNS = {"UNESCO", "UNDP", "CTBTO", "UNFPA", "WRI", "GIZ", "UNFCCC", "WFP", "IUCN", "OECD"}  # organizations whose internships the user doesn't want (2026-12-28; WRI, GIZ, UNFCCC, WFP, IUCN and OECD 2026-12-31; GIZ's Praktikum grade covers its Referendar posts, Ausbildung its apprentices)
# Roles that do only finance (the user's rule of 2026-12-31: 「如果纯纯财务不要」): finance / accounting / treasury / payroll /
# payments titles, alone or with other back-office words (admin, HR, procurement, budget, operations, grants: "Finance and
# Administration Officer", "Finance Officer (Grants)"). Finance as a subject stays (climate / biodiversity / blended /
# local finance, financial sector, markets, investment, financial crime), and so do programme / project / portfolio,
# risk, audit, data / IT / systems, economics and policy titles.
FIN_ROLE = re.compile(r"(?i)\bfinanc(?:e|ial|es|ier|ière|iero|iera|eiro|eira|as)\b|\bfinanzas\b|\baccount(?:ant|ing|s)\b|"
                      r"\btreasury\b|\bpayroll\b|\bcomptroller\b|\bpayments?\b|\bdisbursements?\b|\binvoic\w*|\bbookkeep\w*|"
                      r"\bcomptab\w*|\bcontab\w*|\bfinanz\w*|\bbuchhalt\w*|财务|会计")
FIN_MIXED = re.compile(r"(?i)climat\w*|adaptation|projets?\b|green|sustainab\w*|environment\w*|biodiversity|nature|development|public\s+financ\w*|"
                       r"blended|catalytic|innovative|islamic|health|housing|municipal|urban|local\s+financ\w*|finanzas\s+locales|"
                       r"carbon|energy|agri\w*|food|\bS?MSMEs?\b|inclusi\w*|markets?|sector|polic\w*|econom\w*|invest\w*|"
                       r"(?<!graduate\s)\bprogram(?:me|a)?\b|project|proyecto|portfolio|partnerships?|resource mobili|risk|audit|"
                       r"logistic\w*|\bdata\b|\bIT\b|system|digital|\bERP\b|crime|sanction|integrity|laundering|\bAML\b|"
                       r"intelligence|regulat\w*|supervis\w*|stability|monetary|fiscal|\btax\w*|debt|capital|funding|trade|"
                       r"insurance|social protection|legal|intermediar\w*|clients?|solutions|derivative|\bassets?\b|liabilit\w*|"
                       r"account\s+manag\w*|industr\w*|\bSDGs?\b|\bODS\b|项目|投资|气候|"
                       r"^\W*(?:senior\s+)?operations\s+(?:associate|officer|manager|specialist|assistant|analyst)\b")
NO_INTERN_UNIT = re.compile(r"(?i)\bUNFCCC\b|Framework Convention on Climate Change")  # UNFCCC posts on careers.un.org (UN Careers, unit = department; 2026-12-31)
UNDP_NB1 = re.compile(r"(?i)^\s*NB-?\s*1\s*$")  # UNDP's NB-1 band (drivers, transport support): the user's rule
# The user's rules of 2026-12-27: no UN P4, P5, D1 or D2 posts; nothing that requires a
# language other than English, Chinese, French or German; nothing that requires MAX_YOE+ years of experience.
UN_LEVEL = re.compile(r"(?i)(?<![A-Z0-9])([PD])\s*-?\s*(\d)(?!\d)")  # P-4, P4, ISA-P4, D-2 ...
DROP_LEVELS = {"P3", "P4", "P5", "P6", "D1", "D2"}  # P3 since 2026-12-31 (user: 「un的p3也不要把」); P6 (WHO) sits above P5
# above D2: Assistant / Under-Secretary-General (WFP's Assistant Executive Directors are ASG)
TOP_LEVEL = re.compile(r"(?i)^\s*(ASG|USG)\s*$|\b(assistant|under)[- ]secretary[- ]general\b")
OWN_P_SCALE = {"IsDB", "WEF"}  # not UN; their P grades are their own scale (WEF: audit of 2027-01-01)
# consultants' fees pegged to a P level (UNIDO ISA-P3, UN Women / UNFPA International Consultant P4, WFP CST 2) are no
# staff P grade (user's answer of 2027-01-02: 「不是完全的p不要删」); temporary appointments at P3 are staff and still go
NON_STAFF = re.compile(r"(?i)\bconsult\w*|\bISA\b|\bCST\s*-?\s*(?:\d|I{1,3}\b)|individual\s+(?:service|contract)\w*")
LANG_OK = re.compile(r"英语|中文|汉语|普通话|粤语|德语")  # French went on 2026-12-28 (user's rule)
# can be met with Chinese or German: another UN official language, an EU language, the office's
LANG_OPEN = re.compile(r"联合国(正式|官方|工作)?语言|欧盟|办事处官方语言|亚洲语言|(?:欧洲语言|外语|第二语言)(?![^，,；;、]*?(?:法|西班牙|葡萄牙|意大利|日|韩|俄|阿拉伯|荷兰|波兰|土耳其)语)|"
                       r"(FAO|粮农组织)\s*的?\s*(其他|另一种?|第二种?)?\s*(正式|官方)语言")  # FAO's six include Chinese
# "当地语言" (the local language) is fine where that is Chinese (the user's rule) or German
LOCAL = re.compile(r"当地|工作地|本地|所在国|所在地|所在省|驻地|驻在国")
LOCAL_OK = re.compile(r"(?i)\b(China|Beijing|Shanghai|Hong Kong|Macao|Macau|Taiwan|Taipei|"
                      # English-speaking places (audit of 2027-01-01: Amazon Dundee, Uber Dallas / Toronto / San Francisco)
                      r"United States|USA?|United Kingdom|UK|GBR|England|Scotland|Wales|Ireland|IRL|Canada|CAN|"
                      r"Australia|AUS|New Zealand|NZL|Singapore|London|Dublin|Dundee|Edinburgh|Toronto|Vancouver|"
                      r"Sydney|Melbourne|New York|San Francisco|Seattle|Dallas|Chicago|Austin|Boston|Washington|"
                      r"Germany|Bonn|Berlin|Hamburg|Munich|Frankfurt|Austria|Vienna|"
                      r"Bern|Berne|Zurich|Luxembourg|Liechtenstein)\b|"
                      r"中国|北京|上海|香港|澳门|台湾")
SEVERAL = re.compile(r"(两|二|2|三|3)\s*种(或以上|以上|及以上)?|至少两")
ONE_OF = re.compile(r"之一|至少一种|其中一种|任一|任何一种|中的?一种|其一|任选|二选一|择一")
MAX_YOE = 5  # 国际组织 (user's rules: 8 on 2026-12-27, 6 then 5 on 2026-12-28); Private Sector has its own
YEARS = re.compile(r"(\d+(?:\.\d+)?)\+?(?:\s*[–\-~至到/]\s*\d+(?:\.\d+)?)?\s*\+?\s*(?:年|(?i:years?|yrs?)\b)")
ZH_NUM = dict(zip("一二三四五六七八九", range(1, 10)), 两=2)
DEGREE = re.compile(r"硕士|学士|博士|学位|高中|中学|中等教育|研究生|本科|文凭|职业教育|大专|专科|副学士|减至|减为|"
                    r"(?i:diploma|associate degree|bachelor|master'?s\b)")  # another path (not "Scrum Master")
# extra / substitute years; not a bare 加: "学士学位加 5 年经验" is the requirement itself (bachelor's plus five years)
MODIFIER = re.compile(r"(额外|另加|需另加|多|可抵|抵|再加|再|减少|可减|减免|减|替代|代替)\s*(至少\s*)?$")
# "另需 5 年以上数据中心经验" is a further requirement (counted); "学士另需 2 年" adds years to a degree path (not)
FURTHER = re.compile(r"(另需|另要求|此外)\s*(至少\s*)?$")
PART = re.compile(r"其中|含|包括")  # part of the main requirement
SOFT = re.compile(r"(?i)优先|加分|最好|理想|更佳|preferred|desirable")
SOFT_AFTER = re.compile(r"\s*以?上?\s*(?:[（(]\s*(优先|加分|最好|理想|更佳)(?:条件|考虑|项)?\s*(?:[）)]|[，,：:；;])|(优先|加分|最好|理想|更佳)(?!\s*为?\s*\d)"
                        r"(?![^，,；;。（(]*(?:经验|背景|行业|领域|岗位|职责)))")  # not "（理想为 10 年）", "（优先具有…经验）" (audit of 2027-01-01)
# a clause ending in a note that is only a preference ("（优先）", "（…，列为理想条件）", "（优先，非必需）") is a
# preference as a whole; "（…复杂硬件行业优先）" prefers an industry, not the years
SOFT_NOTE = re.compile(r"[（(](?:[^（()）]*[，,、；;])?\s*(?:列为|属于|均为|为|系)?\s*(?:优先|优选|加分项?|理想条件|优先条件)"
                       r"(?:[，,、]?\s*非必需)?\s*[）)]\s*$")
# another path to the post: a degree, or a level the clause starts with ("高级律师至少 10 年"; not "…AWS 高级知识")
PATH = re.compile(DEGREE.pattern + r"|^\s*(或|如为|若为|对于)?\s*(高级|资深|初级|(?i:senior|junior))|级别|职级|"
                  r"[（(]\s*(高级|资深|初级|(?i:senior|junior))[^（()）]{0,8}[）)]|"  # "5 年以上（高级分析师）"
                  r"[（(]\s*第?\s*\d+\s*级\s*[）)]")  # "至少 3 年（4 级）；至少 5 年（5 级）": one path per level
FURTHER_START = re.compile(r"^\s*(另|此外|同时|并需|并要求)")
# audit of 2027-01-01: "X 可替代 Y" between degrees is no substitute of years; a clause ending "为优先条件" is a preference
DEGREE_FOR_DEGREE = re.compile(r"(?:硕士|学士|本科|研究生)(?:学位)?\s*(?:可|亦可|也可)?\s*(?:替代|代替|取代)\s*(?:硕士|学士|博士|本科)(?:学位)?")
PREF_END = re.compile(r"(?:为|属|是)?优先(?:条件|考虑)\s*[。.]?\s*$|者优先\s*[。.]?\s*$")  # "另学士学位需 6 年…": an additional requirement
# 或 starts another path only before a number, a degree or "同等…" ("…，或学士加 4 年"); "云计算或 AI/ML 领域" lists fields
OR_PATH = re.compile(r"\s*(\d|学士|硕士|博士|本科|研究生|高级学位|第一级|一级学位|大专|专科|副学士|MBA|同等|相当|等同|"
                     r"具备|具有|拥有|持有|至少|不少于|无学位|需|(?i:bachelor|master|ph\.?d|diploma|associate))")
ADVANCED = re.compile(r"硕士|研究生|高级学位|MBA|(?i:master'?s\b)")
WINDOW_BEFORE = re.compile(r"(近|过去|最近|前)\s*$")  # "近五年内 2 年": a time window, not a requirement
WINDOW_AFTER = re.compile(r"\s*(以内|之内|内(?![部容勤控审训外销]))")  # not "5 年内部风险", "5 年内容制作"
# a later clause that is a preference ("优先：8 年…", "10 年以上为优选", "多数人具备 10 年…", "…者优先")
SOFT_ITEM = re.compile(r"(?i)^\s*[（(]?(优先|优选|加分|理想|preferred|desirable|nice)|更佳|为佳|越多越好|多数|大多|通常|"
                       r"非必需|理想条件|优选|优先\s*[。.]?\s*$")
SUBSTITUTE = re.compile(r"替代|代替|可抵|抵扣|取代")  # years that stand in for a degree
# a clause or sentence that is a preference as a whole ("优先：硕士加 6 年以上…", "另优先：…"), even when it names a degree
PREF_START = re.compile(r"(?i)^\s*[（(]?\s*另?\s*(优先|优选|加分|理想|preferred|desirable|nice to have)")
# a path only a doctorate opens ("或博士加 2 年"): the user does not count it (PhD-required posts go too), so it
# lowers nothing; "学士或硕士加 6 年" still counts
PHD_ONLY = re.compile(r"博士(?!后)")
LOWER_DEGREE = re.compile(r"硕士|学士|本科|研究生|高级学位|更高学位|大专|文凭|MBA|(?i:master'?s\b|bachelor)")
# "学士学位加 6 年，硕士学位加 4 年": degree paths listed with commas are alternatives too
DEGREE_LIST = re.compile(r"[，,、]\s*(?=(?:持有?|拥有)?(?:学士|硕士|博士|本科|研究生|高级学位|MBA))")
# a degree that takes years off the requirement ("博士可抵 3 年", "硕士学位可替代 2 年经验", "持学士学位者可减 2 年";
# not "可减至 3 年", which is another path): the user's rule of 2026-12-28, such a post counts at the lower figure
# (not "学士学位加 5 年学位后经验可替代硕士及 1 年经验": a package standing in for another, no years taken off)
REDUCE = re.compile(r"(硕士|研究生|高级学位|更高学位|(?<!博士)学位(?!后)|大学学历|本科学历|(?<!博士)学历|大学教育)[^；;。\d]*?"
                    r"(可抵扣?|抵扣|抵减|减免|折抵|抵免|可减少?|减少|可替代|可代替|替代|代替|抵|减)(?!至|到|(?<=减)为|(?<=少)为)"
                    r"(?:(?!硕士|学士|博士|学位)\D){0,8}?(\d+(?:\.\d+)?)\s*年(?!\s*[（(]\s*\d)")
# "至少 5 年（…；最多 3 年学习可折抵…）": years of study that count as experience take that much off (2026-12-31 audit)
STUDY_REDUCE = re.compile(r"(?:最多|至多)?\s*(\d+(?:\.\d+)?)\s*年\s*(?:的|相关)?\s*(?:学习|学业|学历|教育|研究生学习)\s*"
                          r"(?:可折抵|可抵|折抵|抵扣|可替代|替代|可计入)")
CHINA = re.compile(r"(?i)\b(China|Chinese|Beijing|Shanghai|Hong Kong|Macao|Macau)\b|中国|北京|上海|香港|澳门")
# posts open only to nationals of one country (the user's rule of 2026-12-28: unless China): UN national
# officers (NO-A…D, UNICEF's NO-1…4), UNDP / UN Women NPSA, FAO NPP, national consultants, "… nationals only"
NATIONAL_GRADE = re.compile(r"(?i)^\s*(NO-?[A-D1-5]|NO[A-D]|ISA-NO[A-D]|NPSA|NPP|National|Nationally Recruited|"
                            r"Local Consultancy)\b")
NATIONAL_GRADE_IN_TITLE = re.compile(r"\bNO-?[A-D1-4]\b|\bNO[A-D]\b|\bNPSA[- ]?\d")
NATIONAL_TITLE = re.compile(
    r"(?i)\bnationals?\b[^,;\])]{0,20}\bonly\b|\bonly\b[^,;]{0,30}\bnationals\b|\b(open|opened|local post)\s+(to|for)\s+"
    r"[\w\s'-]{0,30}\bnationals\b|\bfor\s+[\w-]+\s+nationals\b|\bnational\s+(position|post|only)\b|"
    r"\bnational\s+(consultants?|consultancy|experts?|coordinator|project|officer|intern|internship|specialist|"
    r"procurement|information)\b|\b(consultant|expert|coordinat\w*)(\(e\)|e)?(/rice)?\s+national\b|\bnational\(e\)|\(national\)")
# more national posts the 2026-12-31 audit found: "for vietnamese national", "National communications and external
# engagement consultant", "National Individual Consultancy", "Local Consultant", FAO's "National Operations Assistant"
NATIONAL_TITLE_MORE = re.compile(
    r"(?i)\b(?:for|to)\s+[\w-]+\s+national\b(?!\s+(?:level|scale|government|polic\w*|strateg\w*|plan|priorit\w*))|"
    r"^\s*national\s+(?!(?:international|referral|risk|action|adaptation|accounts?|statistic\w*|determined|strateg\w*|polic\w*|"
    r"plans?|health|security|parks?|census|dialogue|human\s+rights|data|disaster|emergency|biodiversity|climate)\b)"
    r"(?:[\w&,/-]+\s+){0,6}?consultan(?:t|cy|ts)\b|\blocal\s+(?:consultant|consultancy)\b|"
    r"^\s*national\s+(?:operations|administrative|admin|programme|program|project|finance|logistics|communications?)\s+"
    r"(?:assistant|associate|officer|clerk)\b")
NOT_FOR_NATIONALS = re.compile(r"(?i)\bnon[\s-]+(?:[\w'-]+\s+){0,2}[\w'-]+\s+nationals?\b|\bnot\s+(?:open\s+)?(?:to|for)\s+[\w\s'-]{0,30}?nationals?\b")
JPO = re.compile(r"(?i)\bJPO\b|junior professional officer|\bassociate expert\b")
# a stated restriction that a Chinese national meets: nationals of the organization's member states, where
# China is one (all but NON_CHINA_MEMBER and groups China is not in), "not a national of the duty station's
# country" away from China, "international staff only"
MEMBER = re.compile(r"(?i)成员国|会员国|成员|member")
NON_CHINA_MEMBER = {"OECD", "CEB", "BSTDB", "EIB", "IsDB", "Afreximbank", "OPEC Fund", "CAF", "ICC", "CERN", "ESA",
                    "EMBL", "OSCE", "NATO", "EU"}
NON_CHINA_GROUP = re.compile(r"(?i)OECD|CEB|BSTDB|欧盟|欧洲|\bEU\b|CSME|CARICOM|加勒比共同体|东盟|ASEAN|非盟|非洲联盟|"
                             r"伊斯兰|阿拉伯|海湾|GCC|英联邦|Commonwealth")
NOT_NATIONAL_OF = re.compile(r"不得为|不能为|不得是|不能是|非(任职|工作|所在|驻在|派驻)|仅限非|须非|必须非|应非|non-?national|not\s+(?:be\s+)?a\s+national")
# a stated restriction that also lets holders of a work permit apply is a right-to-work requirement, not a
# nationality restriction ("仅限加拿大公民（及永久居民、持工作许可者）"; 2026-12-31 audit)
WORK_PERMIT = re.compile(r"(?i)工作许可|工作签证|有权在[^；;。]{0,12}工作|work\s+(?:permit|authori[sz]ation|visa)|right\s+to\s+work")
INTERNATIONAL_ONLY = re.compile(r"国际人员|国际招聘|国际候选人")
# open only to the organization's own staff: UNDP's tiers (Tier 0 UNDP staff, 1 UN staff, 2 …; 3 = everyone
# else; the user's rule of 2026-12-28: tiers 0-2 only go) and "internal candidates / affected staff only"
TIERS = re.compile(r"\b[Tt]iers?\s*([0-4IV][\s,&/0-4IVand]*)")
INTERNAL = re.compile(r"(?i)\b(internal(ly)?|affected staff)\b[^\])]{0,40}\bonly\b|\bstaff (members )?only\b")


def senior_un(j: dict) -> bool:
    """Every UN grade the posting states (grade, else title) is P4, P5, D1 or D2."""
    if j.get("org") in OWN_P_SCALE or NON_STAFF.search((j.get("grade") or "") + " " + (j.get("title") or "")):
        return False
    if TOP_LEVEL.search(j.get("grade") or "") or TOP_LEVEL.search(j.get("title") or ""):
        return True
    levels = ({a.upper() + b for a, b in UN_LEVEL.findall(j.get("grade") or "")}
              or {a.upper() + b for a, b in UN_LEVEL.findall(j.get("title") or "")})
    return bool(levels) and levels <= DROP_LEVELS


def other_language_required(lang_req: str, location: str = "") -> bool:
    """lang_req (details.py: the required languages besides English, in Chinese, e.g. "法语和西班牙语或俄语")
    needs a language other than Chinese or German. "或" / "之一" are alternatives, "和" / "、" both, "以及" / "；"
    join groups that are each required ("德语，以及波兰语或罗马尼亚语之一" needs Polish or Romanian); a note in
    brackets may make a list a choice ("法语、西班牙语或德语（任一）"); "当地语言" counts as another language
    unless the duty station speaks Chinese or German."""
    raw = lang_req or ""
    s = re.sub(r"（[^）]*）|\([^)]*\)", "", raw).strip()
    if not s or re.search(r"籍(的)?(候选人|申请人)", s):  # asked only of candidates of some nationality
        return False
    notes = " ".join("".join(t) for t in re.findall(r"（([^）]*)）|\(([^)]*)\)", raw))  # the bracketed notes

    local_ok = bool(LOCAL_OK.search(location or ""))

    def ok(alt):
        return bool(LANG_OK.search(alt) or LANG_OPEN.search(alt) or (local_ok and LOCAL.search(alt)))

    def needs(group, one_of):
        if LANG_OPEN.search(group) and SEVERAL.search(group) and not ONE_OF.search(group):  # interpreters: "其他两种或以上联合国正式语言"
            return True
        if one_of or ONE_OF.search(group):
            return not any(ok(a) for a in re.split(r"[、，,或和/]|及", group))
        group = group.replace("和/或", "或").replace("及/或", "或")
        return any(c.strip() and not any(ok(a) for a in c.split("或"))
                   for c in re.split(r"和|及|、|，|,", group))
    groups = [g for g in re.split(r"以及|；|;", s) if g.strip(" ，,")]
    return any(needs(g, len(groups) == 1 and bool(ONE_OF.search(notes))) for g in groups)


def _zh_numbers(s: str) -> str:
    """'八年以上' -> '8年以上', '十二年' -> '12年' (Chinese numerals before 年)."""
    def num(m):
        t = m.group(1)
        if "十" in t:
            a, _, b = t.partition("十")
            return str(ZH_NUM.get(a, 1) * 10 + ZH_NUM.get(b, 0)) + m.group(2)
        return str(ZH_NUM[t]) + m.group(2)
    return re.sub(r"([一二两三四五六七八九]?十[一二三四五六七八九]?|[一二两三四五六七八九])(\s*个?\s*年)", num, s)


def _numbers(seg: str, extra_ok: bool = False) -> list:
    """The required numbers of years in one alternative of a clause, in order: not extra, partial, substitute,
    preferred or time-window years. extra_ok: count "另加 N 年" too (when nothing else is stated)."""
    if SOFT_NOTE.search(seg):
        return []
    out = []
    for m in YEARS.finditer(seg):
        n = float(m.group(1))
        before = seg[:m.start()]
        flat = re.sub(r"[（(][^（()）]*[）)]", "", before)  # closed brackets say nothing about this number
        ctx = re.split(r"[（(，,：:]", flat)[-1]
        opened = re.split(r"[）)]", before)[-1]
        inner = opened[max(opened.rfind("（"), opened.rfind("(")) + 1:] if re.search(r"[（(]", opened) else ""
        modifier = MODIFIER.search(ctx) and not (extra_ok and re.search(r"(额外|另加|需另加|再加)\s*(至少\s*)?$", ctx))
        if (n > 40 or modifier or PART.search(ctx) or SOFT.search(ctx) or SOFT.search(inner)
                or (FURTHER.search(ctx) and DEGREE.search(flat))
                or WINDOW_BEFORE.search(ctx) or WINDOW_AFTER.match(seg[m.end():])
                or SOFT_AFTER.match(seg[m.end():])):
            continue
        out.append(n)
    return out


def _years(seg: str):
    """The first required number of years in one clause of yoe."""
    found = _numbers(seg)
    return found[0] if found else None


def _alternatives(clause: str) -> list:
    """One clause of yoe split on 或 outside brackets ("学士加 4 年，或 8 年相关经验"), not on 和/或 or 或者."""
    out, depth, cur = [], 0, ""
    for k, ch in enumerate(clause):
        depth += (ch in "（(") - (ch in "）)")
        if (ch == "或" and depth == 0 and clause[k - 1:k] not in ("/", "／") and clause[k + 1:k + 2] != "者"
                and not re.fullmatch(r"\s*(?:拥有|持有|具有?)?\s*(?:硕士|学士|本科|研究生)(?:学位)?\s*", cur)
                and (OR_PATH.match(clause[k + 1:]) or clause[:k].rstrip()[-1:] in ("，", ","))):
            out.append(cur)
            cur = ""
        else:
            cur += ch
    return [a.strip(" ，,") for a in out + [cur] if a.strip(" ，,")]


def min_years(yoe: str):
    """Years of experience the posting requires, from details.py's yoe (clauses split by "；"). The first
    clause, and later ones that are another path to the post (another degree or level, or starting with 或),
    give the lowest path: "至少 5 年（硕士）；学士需 7 年" -> 5, "律师至少 6 年；高级律师至少 10 年" -> 6. Every
    other later clause is a further requirement, and the highest counts too: "管理经验 5 年以上；关键设施经验 10
    年以上" -> 10. Within a clause the lowest 或 alternative counts; extra, partial, substitute and preferred
    years don't, nor a clause that is a preference ("优先：硕士加 6 年"); a degree that takes years off ("硕士可抵
    2 年") lowers the path figure (the user's rule); a doctorate-only path ("或博士加 2 年", "博士可抵 3 年") does not,
    as PhD-required posts go anyway. "学士学位加 12 年" is 12. None if no requirement is stated."""
    text = _zh_numbers(yoe or "")
    got = _min_years(text, False)
    return got if got is not None else _min_years(text, True)  # "硕士需另加 6 年" with no other figure: 6


def _clauses(text: str) -> list:
    """yoe split on ；/。 outside brackets, and before "，且 / ，并具备 / ，并需 N 年" (both apply; audit of 2027-01-01)."""
    out, depth, cur = [], 0, ""
    for k, ch in enumerate(text):
        depth += (ch in "（(") - (ch in "）)")
        if ch in "；;。" and depth <= 0:
            out.append(cur)
            cur = ""
        elif ch in "，," and depth <= 0 and re.match(r"[，,]\s*(?:且|并具备|并需|并要求|同时具备)\s*(?:至少\s*)?\d", text[k:]) \
                and not re.search(DEGREE.pattern + r"|或|优先|最好|理想|加分", cur + re.split(r"[；;。]", text[k:])[0]):
            out.append(cur)
            cur = "同时"  # marks a further requirement (FURTHER_START)
        else:
            cur += ch
    return [c for c in out + [cur] if c.strip()]


def _min_years(text: str, extra_ok: bool):
    paths, further = [], None  # paths: (years, doctorate-only path)
    clauses = _clauses(text)
    graded = bool(re.match(r"\s*分级", text))  # "分级：2–4 年；1–4 年；至少 5 年": one path per grade of a roster
    # the first clause is a separate requirement when a later clause, not starting with 或, gives the path of an
    # advanced degree: "3 年以上构建 ML 模型经验；硕士需 6 年以上应用研究经验" -> 6
    first = _numbers(clauses[0], extra_ok) if clauses else []
    demote = bool(first) and not DEGREE.search(clauses[0]) and any(
        ADVANCED.search(c) and not re.match(r"\s*或", c) and any(n > first[0] for n in _numbers(c, extra_ok))
        for c in clauses[1:])
    for i, clause in enumerate(clauses):
        alt = bool(re.match(r"\s*(或|否则|无学位|没有学位|如无学位)", clause))  # "否则需 5 年": a fallback path (audit of 2027-01-01)
        if i and PREF_END.search(clause):
            continue  # "具硕士学位且有 3 年以上经验者为优先条件": a preference as a whole
        path = ((i == 0 and not demote) or alt or graded or bool(PATH.search(clause))) and not (i and FURTHER_START.search(clause))
        if SOFT_NOTE.search(clause) or PREF_START.search(clause) or (not path and SOFT_ITEM.search(clause)):
            continue  # a preference, not a requirement
        alts = [b for a in _alternatives(clause) for b in DEGREE_LIST.split(a) if b.strip(" ，,、")]
        alts = [a for a in alts if not SUBSTITUTE.search(DEGREE_FOR_DEGREE.sub("", re.sub(r"（[^）]*）|\([^)]*\)", "", a)))]
        if path:  # the main figure of each path
            found = [(ns[0], bool(PHD_ONLY.search(a) and not LOWER_DEGREE.search(a)))
                     for a in alts for ns in [_numbers(a, extra_ok)] if ns]
        else:  # every item of a further requirement counts ("4+ 年 KPI 分析、5+ 年主导…" -> 5)
            found = [(max(ns), False) for a in alts for ns in [_numbers(a, extra_ok)] if ns]
        if not found:
            continue
        if path:
            paths += found
        else:
            n = min(n for n, _ in found)
            further = n if further is None else max(further, n)
    if not paths:
        return further
    base = min([n for n, phd in paths if not phd] or [n for n, _ in paths])  # a doctorate-only path lowers nothing
    cut = [c for c in [float(m[2]) for m in REDUCE.findall(text)] + [float(m) for m in STUDY_REDUCE.findall(text)]
           if c < base]  # not "学位可替代为 11 年经验"; "有学士学位者减 2 年（5 年）" states the result, 5
    if cut:
        base = max(0.0, base - max(cut))
    return base if further is None else max(base, further)


# a title written in Spanish, French, Portuguese, Japanese or Korean (for postings Claude has not read yet;
# then details.py's posting_lang decides)
FOREIGN_WORDS = re.compile(
    r"(?i)\b(asistente|asociad[oa]s?|analista|especialista|t[eé]cnic[oa]|consultor[a]?|consultor[ií]a|oficial|"
    r"technicien\w*|d[ée]veloppeur\w*|ing[ée]nieur\w*|gerente|opera[cç][õo]es|"
    r"coordinador[a]?|gesti[oó]n|proyectos?|apoyo|nacional|associ[ée]e?|charg[ée]e?|sp[ée]cialiste|"
    r"coordinat(eur|rice)|conseill[eè]re?|projet|gestionnaire|administrat(eur|rice)|associado|assessor[a]?|"
    r"gest[ãa]o|projeto|apoio|d[ée]veloppement|suivi|stagiaire|pasant[ií]a|est[aá]gio|vagas?|"
    # 2027-01-02 (user: 「double check标题非英语的」): IBM Bromont's French CPI posts, IBM Italy, IRC's Spanish titles
    r"g[ée]nie|analyste|programmeur|chimique|unidad|m[oó]vil|psic[oó]log[oa]s?|enfants|neolaureati|professionisti|"
    r"categorie\s+protette)\b")
# a Romance-language accent in a title with no plain-English part ("CPI - Développement Test", "Psicólogo (a)");
# German umlauts are fine (German is one of the user's languages)
ROMANCE_ACCENT = re.compile(r"[éèêëàâçñóòôíìîáúùûãõÉÈÀÇÑÓÍÁÚ]")
# place names with accents don't make a title foreign ("Programme Assistant, GS5, FTA, Lomé, Togo")
ACCENT_PLACES = re.compile(r"(?i)s[ãa]o\s+paulo|bogot[áa]|m[ée]xico|montr[ée]al|qu[ée]bec|lom[ée]|medell[íi]n|bras[íi]lia|"
                           r"per[úu]|panam[áa]|c[óo]rdoba|m[áa]laga|gen[èe]ve|asunci[óo]n|quer[ée]taro|yaound[ée]|bel[ée]m|"
                           r"cura[çc]ao|r[ée]union|c[ôo]te\s+d.ivoire|san\s+jos[ée]|krak[óo]w|noum[ée]a")


def _accented(title: str, location: str) -> bool:
    t = ACCENT_PLACES.sub(" ", title)
    for w in set(re.findall(r"[^\W\d_]{3,}", location or "")):
        t = re.sub(r"\b" + re.escape(w) + r"\b", " ", t)
    return bool(ROMANCE_ACCENT.search(t))
FOREIGN_STOP = re.compile(r"(?i)\b(de|del|la|las|los|el|en|para|y|con|du|des|et|pour|le|les|au|aux|da|do|dos|das|em|"
                          r"ou)\b")
KANA_HANGUL = re.compile(r"[\u3040-\u30ff\uac00-\ud7af]")
# one side of a bilingual title, in plain English: two or more ASCII words naming a role ("Project Manager";
# not a note like "(Multi Duty Station)")
TITLE_PARTS = re.compile(r"\s*(?:/|\||\[|\]|\(|\)|\s[–-]\s)\s*")
ENGLISH_PART = re.compile(r"[A-Za-z][A-Za-z&,.']*(?:\s+[A-Za-z&,.'-]+)+")
ENGLISH_ROLE = re.compile(r"(?i)\b(officer|manager|specialist|assistant|associate|analyst|consultant|coordinator|director|"
                          r"advis[eo]r|expert|engineer|intern|lead|head|scientist|researcher|administrator|clerk|"
                          r"technician|representative|economist|chief|supervisor|architect|designer|developer|editor|"
                          r"writer|translator|interpreter|auditor|accountant|planner|strategist|executive|counsel|"
                          r"lawyer|nurse|physician|operator|trainee|fellow|volunteer|secretary|attorney|liaison|"
                          r"controller|treasurer|programmer|statistician|economist|librarian|archivist)s?\b")
LANG_SPLIT = re.compile(r"和|、|及|与|以及|/|,|，")


# a language named in the title ("(Japanese Speaking)", "Bilingual Spanish", "Italian/Dutch speaker"): checked before
# Claude reads the JD, and also when a source fails and the JD can't be read
SPOKEN = (r"(?:japanese|spanish|french|arabic|(?:brazilian\s+)?portuguese|russian|korean|italian|dutch|flemish|"
          r"turkish|hindi|polish|swedish|danish|norwegian|finnish|czech|slovak|hebrew|thai|vietnamese|indonesian|"
          r"malay|bahasa|greek|hungarian|romanian|ukrainian|tagalog|filipino|urdu|bengali|persian|farsi|swahili|"
          r"amharic|english|german|mandarin|cantonese|chinese)")
TITLE_LANG = re.compile(r"(?i)\(\s*" + SPOKEN + r"(?:\s*(?:/|&|,|\band\b|\bor\b)\s*" + SPOKEN + r")*(?:\s+language)?\s*\)|"
                        r"\bwith\s+" + SPOKEN + r"(?:\s+language)?\b|\b" + SPOKEN + r"\s+bilingual\b|"
                        r"\b" + SPOKEN + r"(?:\s*(?:/|&|,|\band\b|\bor\b)\s*" + SPOKEN + r")*[- ]?(?:speaking|speakers?)\b"
                        r"|\bbilingual\s*\(?" + SPOKEN + r"(?:\s*(?:/|&|\band\b)\s*" + SPOKEN + r")*")
SPOKEN_OK = re.compile(r"(?i)english|german|mandarin|cantonese|chinese")


def title_language(title: str) -> bool:
    """The title asks for a language other than English, Chinese or German (a choice of languages counts
    only when none of them is one of those)."""
    for m in TITLE_LANG.finditer(title or ""):
        span = m.group(0)
        langs = re.findall(SPOKEN, span, flags=re.I)
        other = [x for x in langs if not SPOKEN_OK.fullmatch(x)]
        if not other:
            continue
        choice = re.search(r"(?i)/|,|\bor\b", span) and not span.lower().startswith("bilingual")
        if not choice or not any(SPOKEN_OK.fullmatch(x) for x in langs):
            return True
    return False


def foreign_posting(j: dict) -> bool:
    """Written in a language other than English, Chinese or German (details.py's posting_lang; before Claude
    has read the JD, the title's language): such postings usually need that language (the user's rule of
    2026-12-28)."""
    lang = j.get("posting_lang") or ""
    title = j.get("title") or ""
    if lang:
        langs = [x for x in LANG_SPLIT.split(lang) if x.strip()] or [lang]
        if not LANG_OK.search(langs[0]):
            return True  # written mainly (named first) in another language: "法语和英语", "西班牙语和英语"
        if all(LANG_OK.search(x) for x in langs):
            return False
        # "英语和法语": English first, another language too; the title decides
    if KANA_HANGUL.search(title) or re.search(r"\b[HF]\s*/\s*[FH]\b|年卒|新卒", title):
        return True  # Japanese / Korean script; a French title's "H/F" (IBM France)
    if any(ENGLISH_PART.fullmatch(p.strip()) and ENGLISH_ROLE.search(p) and not FOREIGN_WORDS.search(p)
           and not FOREIGN_STOP.search(p) for p in TITLE_PARTS.split(title)):
        return False  # "Gerente de Proyecto / Project Manager": Claude reads the JD's language (posting_lang)
    words = len(FOREIGN_WORDS.findall(title))
    return (words >= 2 or (words >= 1 and bool(FOREIGN_STOP.search(title))) or _accented(title, j.get("location") or "")
            or len(FOREIGN_STOP.findall(title)) >= 3)  # "… et culturelle aupres des enfants … de tunis et de sidi bouzid"


def internal_only(title: str) -> bool:
    """Open only to the organization's own staff: UNDP tiers 0-2 without 3 ("[Open to Tier 0, 1 & 2 applicants]"),
    "internal candidates only", "[Open to affected staff and personnel only]"."""
    m = TIERS.search(title or "")
    if m:
        tiers = {{"I": "1", "II": "2", "III": "3", "IV": "4"}.get(t, t)
                 for t in re.findall(r"\b([0-4]|IV|I{1,3})\b", m.group(1))}
        if tiers and not tiers & {"3", "4"}:
            return True
    return bool(INTERNAL.search(title or ""))


def nationals_only(j: dict) -> bool:
    """Open only to nationals of one country other than China (the user's rule): a national post (grade or
    title) away from China, a JPO not sponsored by China, or a nationality restriction the JD states
    (details.py's nationality)."""
    title, grade = j.get("title") or "", j.get("grade") or ""
    if JPO.search(title) and not CHINA.search(title):
        return True
    stated = j.get("nationality") or ""
    if stated and not re.search(r"中国|中华人民共和国", stated):
        place = " ".join((j.get("location") or "", title))
        if WORK_PERMIT.search(stated) and not re.search(r"并须|并需|且须|且需|同时须|同时需|必须同时", stated):
            ok = True
        elif NOT_NATIONAL_OF.search(stated) or INTERNATIONAL_ONLY.search(stated):
            ok = not CHINA.search(place)
        elif MEMBER.search(stated):
            ok = j.get("org") not in NON_CHINA_MEMBER and not NON_CHINA_GROUP.search(stated)
        else:
            ok = False
        if not ok:
            return True
    plain = NOT_FOR_NATIONALS.sub(" ", title)  # "(Open to non-Afghan nationals)" opens a post, it doesn't restrict it
    national = (NATIONAL_GRADE.search(grade) or NATIONAL_GRADE_IN_TITLE.search(title) or NATIONAL_TITLE.search(plain)
                or NATIONAL_TITLE_MORE.search(plain))
    return bool(national) and not CHINA.search(" ".join((j.get("location") or "", title, j.get("unit") or "")))


def wanted(j: dict) -> bool:
    """Not a driver or security guard posting, not a UN DESA, UNESCO or UNDP internship or one based in Beijing, not based
    only in India, not a
    UN P4 / P5 / D1 / D2 post, not open only to staff (internal_only) or to nationals of a country other than
    China (nationals_only), no postdoc / PhD student title, not written in a language other than English,
    Chinese or German (foreign_posting), and (once Claude has read the JD) no required language besides
    English, Chinese and German, no PhD requirement and no requirement of MAX_YOE (5)+
    years of experience (the user's rules)."""
    desa_intern = (DESA.search(j.get("unit") or "")
                   and (INTERN.search(j.get("title") or "") or INTERN.search(j.get("grade") or "")))
    years = min_years(j.get("yoe") or "")
    intern = (INTERN.search(j.get("title") or "") or INTERN.search(j.get("grade") or "")
              or (j.get("org") == "UNDP" and (j.get("grade") or "").strip() == "IN"))  # UNDP's intern grade
    beijing_intern = intern and BEIJING.search(j.get("location") or "" if j.get("location") else j.get("title") or "")
    org_intern = intern and (j.get("org") in NO_INTERNS or NO_INTERN_UNIT.search(j.get("unit") or ""))
    nb1 = j.get("org") == "UNDP" and UNDP_NB1.match(j.get("grade") or "")
    pure_hr = HR_ROLE.search(j.get("title") or "") and not HR_MIXED.search(j.get("title") or "")
    pure_proc = PROC_ROLE.search(j.get("title") or "") and not PROC_MIXED.search(j.get("title") or "")
    pure_office = OFFICE_ROLE.search(j.get("title") or "") and not OFFICE_MIXED.search(j.get("title") or "")
    medical = MEDICAL_PRO.search(j.get("title") or "")
    pure_fin = FIN_ROLE.search(j.get("title") or "") and not FIN_MIXED.search(j.get("title") or "")
    return (not UNWANTED.search(j.get("title") or "") and not pure_hr and not pure_proc and not pure_office
            and not medical and not pure_fin and not STORES_ROLE.search(j.get("title") or "")
            and not (BUDGET_ROLE.search(j.get("title") or "") and not BUDGET_MIXED.search(j.get("title") or ""))
            and not (ADMIN_ROLE.search(j.get("title") or "") and not ADMIN_MIXED.search(j.get("title") or "")) and not desa_intern and not beijing_intern and not org_intern
            and not nb1
            and not internal_only(j.get("title") or "") and not nationals_only(j)
            and not PHD_TITLE.search(j.get("title") or "") and not phd_required(j.get("degree") or "")
            and not foreign_posting(j) and not title_language(j.get("title") or "")
            and not india_only(j.get("location") or "") and not myanmar_only(j.get("location") or "")
            and not senior_un(j)
            and not other_language_required(j.get("lang_req") or "", j.get("location") or "")
            and not (years is not None and years >= MAX_YOE))


def extras() -> list:
    """The hand-listed postings of EXTRA as jobs."""
    out = []
    for e in json.loads(EXTRA.read_text()) if EXTRA.exists() else []:
        j = job(e["org"], e["url"], e["title"], e["url"], location=e.get("location", ""),
                grade=e.get("grade", ""), deadline=e.get("deadline", ""), unit=e.get("unit", ""),
                deadline_at=e.get("deadline_at", ""))
        try:  # the page's text; ASP.NET / SharePoint pages wrap everything in one <form>, kept here
            j["description"] = html_text(re.sub(r"(?i)</?form\b[^>]*>", "", get(j["url"]).text))
        except Exception as err:
            print(f"extra {j['url']}: {err}")
        out.append(j)
    return out


def zone_deadline(j: dict) -> None:
    """A date-only deadline of an org whose module sets DEADLINE_TZ (the user's rule for orgs that
    state no closing time, e.g. UNHCR: Geneva; a dict maps units to zones) closes at 23:59 on that
    day in that zone. Also used for a deadline Claude read from the JD. deadline_assumed tells the
    site the time isn't stated."""
    tz = ZONES.get(j.get("org"))
    if isinstance(tz, dict):  # per unit, e.g. CGIAR's centers
        tz = tz.get(j.get("unit", ""))
    if tz and j.get("deadline") and not j.get("deadline_at"):
        j["deadline_at"] = local_instant(j["deadline"], "23:59", tz)
        j["deadline_assumed"] = bool(j["deadline_at"])


def closed_long_ago(j: dict, now: datetime) -> bool:
    """The deadline passed more than CLOSED_KEEP ago (as on the site: a date-only deadline counts as
    open until that day is over everywhere, UTC-12). Such postings are dropped from jobs.json, so the
    data and the details/zh caches don't keep growing; saved.html keeps its own copy of starred and
    marked ones. Same rule as aijobs/run.py."""
    at = j.get("deadline_at") or (j["deadline"] + "T23:59:59-12:00" if j.get("deadline") else "")
    if not at:
        return False
    try:
        t = datetime.fromisoformat(at.replace("Z", "+00:00"))
    except ValueError:
        return False
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return t + CLOSED_KEEP < now


DESCRIBERS = {}  # org -> the source module's describe(job), if it has one
STANDING_MONTHS = 2


def _add_months(day: str, months: int) -> str:
    d = date.fromisoformat(day)
    y, m = divmod(d.month - 1 + months, 12)
    y, m = d.year + y, m + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1])).isoformat()


def standing_deadline(j: dict) -> None:
    """Standing calls (expressions of interest, talent pools, rosters, ...: "standing", set by their
    modules) are kept and close two months after posting (the user's rule of 2026-12-27), or on the
    date first seen when no posting date is given; a stated earlier deadline stays."""
    if not j.get("standing"):
        return
    base = j.get("posted") or (j.get("first_seen") or "")[:10]
    if not re.match(r"\d{4}-\d\d-\d\d$", base):
        return
    due = _add_months(base, STANDING_MONTHS)
    if j.get("deadline") and j["deadline"] <= due:
        return
    j.update(deadline=due, deadline_at="", deadline_assumed=False, deadline_standing=True)


ZONES = {}      # org -> the source module's DEADLINE_TZ, if it has one (see zone_deadline)
MODS = {}       # module name -> module, or (ORG, error) when it does not import


def load(names):
    """Import every source module up front, so a run uses one snapshot of the code even if files
    change meanwhile; a module that fails to import counts as a failing source."""
    for name in names:
        try:
            MODS[name] = importlib.import_module(f"scraper.sources.{name}")
        except Exception as e:
            traceback.print_exc()
            src = (Path(sources.__path__[0]) / f"{name}.py").read_text()
            m = re.search(r'^ORG = "([^"]+)"', src, re.M)
            MODS[name] = (m.group(1) if m else name, f"import failed: {type(e).__name__}: {e}"[:300])


def register(mod):
    DESCRIBERS[mod.ORG] = getattr(mod, "describe", None)
    if getattr(mod, "DEADLINE_TZ", ""):
        ZONES[mod.ORG] = mod.DEADLINE_TZ


def org_of(name) -> str:
    mod = MODS[name]
    return mod[0] if isinstance(mod, tuple) else mod.ORG


def run_source(name):
    mod = MODS[name]
    if isinstance(mod, tuple):
        return name, mod[0], [], mod[1]
    register(mod)
    try:
        jobs = mod.fetch()
        return name, mod.ORG, jobs, None
    except Exception as e:  # one broken site must not break the rest
        traceback.print_exc()
        return name, mod.ORG, [], f"{type(e).__name__}: {e}"[:300]


def main(argv, only=None):
    """argv: module names to test (nothing is written). only: module names to re-run (scraper.retry);
    every other source keeps its postings, status and extras as they are."""
    names = argv or sorted(m.name for m in pkgutil.iter_modules(sources.__path__))
    load(names)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(run_source, [n for n in names if not only or n in only]))

    # rate limits (HTTP 429) and flaky WAFs often clear after a short pause
    failed = [i for i, r in enumerate(results) if r[3] is not None]
    if failed and not argv and not only:
        time.sleep(RETRY_PAUSE)
        for i in failed:
            print(f"retrying {results[i][0]}")
            results[i] = run_source(results[i][0])

    if argv:  # test mode
        for name, org, jobs, err in results:
            print(f"== {org} ({name}): {len(jobs)} jobs, error={err}")
            for j in jobs[:5]:
                j = dict(j, description=(j.get("description") or "")[:80])
                print("  ", json.dumps(j, ensure_ascii=False))
        return

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    old = json.loads(DATA.read_text()) if DATA.exists() else {"jobs": [], "sources": {}}
    prev = {j["id"]: j for j in old["jobs"]}
    prev_url = {j["url"]: j for j in old["jobs"]}  # a posting moved to another org keeps its URL

    jobs, status = [], {}
    if only:  # the sources not re-run stay as they are
        fresh_orgs = {org for _, org, _, _ in results}
        for name in names:
            org = org_of(name)
            if name in only or org in fresh_orgs:
                continue
            if not isinstance(MODS[name], tuple):
                register(MODS[name])
            if org in old["sources"]:
                status[org] = old["sources"][org]
            jobs += [j for j in old["jobs"] if j["org"] == org]
    for name, org, fetched, err in results:
        status[org] = {"ok": err is None, "error": err, "count": len(fetched),
                       "checked": now,
                       "last_ok": now if err is None else old["sources"].get(org, {}).get("last_ok")}
        if err is not None:
            # keep last known postings for a failing source instead of dropping them
            jobs += [j for j in old["jobs"] if j["org"] == org and wanted(j)]
            continue
        seen = set()
        for j in fetched:
            if j["id"] in seen or not wanted(j):
                continue
            seen.add(j["id"])
            seen_before = prev.get(j["id"]) or prev_url.get(j["url"]) or {}
            j["first_seen"] = seen_before.get("first_seen", now)
            jobs.append(j)
    ids = {j["id"] for j in jobs}  # a failing source's kept postings already hold its extras
    for j in extras():
        if j["id"] not in ids and wanted(j):
            j["first_seen"] = prev.get(j["id"], {}).get("first_seen", now)
            jobs.append(j)

    # long closed by the scraped deadline: dropped before Claude sees them, and from the caches too
    t = datetime.now(timezone.utc)
    n = len(jobs)
    for j in jobs:
        impossible_deadline(j)
        standing_deadline(j)
        zone_deadline(j)
    jobs = [j for j in jobs if not closed_long_ago(j, t)]
    jobs.sort(key=lambda j: j["first_seen"], reverse=True)
    DATA.parent.mkdir(parents=True, exist_ok=True)
    # a partial run (only=) reads and merges only the postings of the re-run sources that answered
    # (the others hold theirs; a still-failing source's posting pages would only fail again)
    back = {org for _, org, _, err in results if err is None}
    todo = [j for j in jobs if j["org"] in back] if only else jobs
    zh = translate.update((j["title"] for j in todo), prune=not only)  # a partial run keeps every entry
    extra = details.update(todo, DESCRIBERS, prune=not only)
    for j in todo:
        j["title_zh"] = zh.get(j["title"], "")
        details.merge(j, extra.get(j["id"], {}))
        standing_deadline(j)
        zone_deadline(j)
    # closed, only in India, too senior or a required language, by what only the JD states: their
    # cache entries stay, so they aren't read again
    jobs = [j for j in jobs if not closed_long_ago(j, t) and wanted(j)]
    print(f"{n - len(jobs)} postings closed more than {CLOSED_KEEP.days} days ago dropped")
    updated = old.get("updated", now) if only else now  # the time of the last full run
    DATA.write_text(json.dumps({"updated": updated, "sources": status, "jobs": jobs},
                               ensure_ascii=False, indent=1))
    print(f"{len(jobs)} jobs; failing: {[o for o, s in status.items() if not s['ok']]}")


if __name__ == "__main__":
    main(sys.argv[1:])
