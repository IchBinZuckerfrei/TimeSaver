"""Which postings count as AI jobs, minus software engineering, and how they are grouped.

aijobs/run.py calls select(org, jobs) on every source's fetch() result. A posting is kept when
  - its company is not in AI_ONLY, or the posting names AI in the title or team (AI); since
    2026-12-27 AI_ONLY is empty: big tech counts like the watch list (user's rule), and
  - it is not engineering (is_swe): titles saying Software / SDE / SWE / Developer / Programmer,
    or any other engineering role (ML, research, applied-AI and algorithm engineers included, and
    算法专家 / 算法研究员, ZH_ML_ENGINEER; user's rules), except customer-facing technical roles
    (SOLUTIONS_ENG), which get their own track, and
  - it is not a corporate support function (SUPPORT: finance, HR and people teams, recruiting,
    facilities, data-center build-out, IT ...), which AI labs post in large numbers, nor hardware,
  - it is not an internship (INTERN),
  - and it is not based only in India (india_only).
Each kept posting gets track (see TRACKS), kind ("program" for fellowships, residencies and
rotational programs, or "") and regions (see REGIONS).
Chinese titles (ByteDance China, Tencent) have their own patterns (ZH_*), applied to the role
named in the title without the team names around it (role()).
"""
import re

from scraper.boards import NOT_A_ROLE

# Every source's postings count, minus software engineering, support functions, hardware and
# internships: the watch list's (AI labs, AI startups, other tech companies; user's rule) and, since
# 2026-12-27, big tech's too (user's rule; until then AI_ONLY held them and kept only postings
# naming AI, AI / ORG_AI).
BIG_TECH = {"Google", "Microsoft", "Amazon", "Apple", "ByteDance", "TikTok", "Tencent"}
AI_ONLY = set()  # orgs that keep only postings naming AI

AI = re.compile(
    r"(?<![A-Za-z])(AI|ML(?!RO)|LLMs?|AGI|NLP|GenAI|AI/ML)(?![a-z])|"
    r"(?i:artificial intelligence|machine learning|deep learning|generative|language models?|"
    r"foundation models?|neural|computer vision|reinforcement learning|gemini|copilot|deepmind|"
    r"\bsiri\b|apple intelligence|bedrock|sagemaker|agentic|interpretability|"
    r"multi-?modal\w*|(research|applied) scientists?|\bresearchers?\b|research engineer)|"
    r"(?<![A-Za-z])(AIGC|RAG)(?![a-z])")
# a company's own AI lab, named as the team in its titles ("具身智能算法研究员 - Seed Model"), and
# its algorithm (= ML) job category
_BYTEDANCE = re.compile(r"(?<![A-Za-z])Seed(?![a-z])|R&D · Algorithm")
ORG_AI = {"ByteDance": _BYTEDANCE, "TikTok": _BYTEDANCE}

# "Developer Relations", "Curriculum Developer" etc. are not software development
DEV = (r"(?<!curriculum )(?<!business )(?<!content )developers?(?! (relations|advocate|experience|"
       r"marketing|community|education|success|ecosystem|productivity programs?|transformation))")
ENGINEER = re.compile(r"(?i)\b(engineers?|engineering|eng\b|engrs?|enginee?rs?|tech\s+lead|technical\s+lead(?:\s+manager)?|MTS|" + DEV + r"|programmers?|SDE|SWE|"
                      r"member of (the )?technical staff|architects?)\b")
# not "Sweden" / "Swedish" (SWE…), nor software as the customers' trade ("Independent Software Vendors",
# "Technology & Software Partnerships")
SOFTWARE = re.compile(r"(?i)\b((?<!independent )software(?! (vendors?|partner\w*|compan\w*|industry))|SREs?|site reliability|"
                      r"softwareentwicklung|app(?:lication)?\s+dev(?:elopment)?\s+eng\w*|compiler|QA\s+automation|test\s+automation|"
                      r"automation\s+tester|QA\s+tester|penetration\s+test\w*|threat\s+hunt\w*|security\s+technologists?|"
                      r"technology\s+support\s+I{1,3}|algorithms?\s+(?:tech\s+lead|expert)|recommendation\s+algo|"
                      r"SDE(-?T|s|-?I{1,3}|\d)?|SWE(s|\d)?|full[- ]?stack|front[- ]?end|back[- ]?end|"
                      r"programmers?|" + DEV + r")\b")
MTS = re.compile(r"(?i)\bmember of (the )?technical staff\b[\s,:–|-]*|^\s*MTS\b[\s,:–|-]*")
_ENG_END = r"[\w ,/&()+-]{0,30}\b(engineers?|engineering|architects?|architecture)\b"
# engineering titles that stay, in their own tracks: ML / AI / research engineering ...
ML_ENG = re.compile(r"(?i)\b(machine learning|ML|AI|research|applied AI|deep learning|LLMs?|NLP|"
                    r"computer vision|prompt|model\w*|algorithm\w*|RE/RS|reinforcement learning|RL|"
                    r"(pre|post)[- ]?training|training)\b" + _ENG_END +
                    r"|\b(research|ML|AI) (engineering )?(manager|lead)\b")
# ... and customer-facing technical roles (solutions architects, forward-deployed engineers)
# (also: AWS Professional Services delivery consultants, Enterprise Support account engineers, Harvey's legal
# engineers, product-marketing engineers)
SOLUTIONS_ENG = re.compile(r"(?i)\b(solutions?|sales|forward[- ]deployed|customer|field|"
                           r"deployment|partner|support|specialist|SA|account|legal|marketing)\b" + _ENG_END +
                           r"|\b(specialist )?SA\b|solutions? architect|\bFDE\b|applied AI architect|"
                           r"delivery consultant|\bproserve\b|\b(architects?|architecte|consultants?)\b.{0,80}\bprofessional services")
# ... except machine-learning and algorithm engineers (user's rule, 2026-12-23): "Machine Learning
# Engineer", "ML Systems Engineer", "Radar Algorithms Engineer", 算法工程师, and 算法专家 (user's rule,
# 2026-12-27); research engineers, 算法研究员 and titles that also name a scientist or researcher role stay
ML_ENGINEER = re.compile(r"(?i)\b(machine[- ]learning|ML|MLE|algorithms?)\b[\w ,/&()+-]{0,30}"
                         r"\bengineer(s|ing)?\b|\bMLE\b")
ZH_ML_ENGINEER = re.compile(r"(机器学习|算法)(?:(?!产品)[^-–]){0,8}(工程师|专家|研究员)")
# a non-engineering role named in an engineering title, e.g. "Software Engineer (AI Product Manager)"
OTHER_ROLE = re.compile(r"(?i)\b(product manager|program manager|project manager|program specialist|scientist|"
                        r"technical program manager|TPM|research associate|"
                        r"researcher|policy|counsel|designer|analyst)\b")
# chips, devices and physical engineering are not what this list is for
HARDWARE = re.compile(r"(?i)\b(silicon|ASIC|hardware|HW|HDE|PCBA?|RTL|SoC|firmware|mechanical|electrical|serdes|chip design|"
                      r"mixed-signal|ATE|failure analysis|"
                      r"thermal|photonics?|optical|packaging|manufacturing|UCIe|PHY|DFT|analog|"
                      r"physical design|circuit|validation engineer)\b")

# Chinese titles. Python's \b treats Chinese characters as word characters, so these patterns
# have none and are kept apart from the English ones.
ZH_AI = re.compile(r"人工智能|大模型|语言模型|基础模型|基座模型|世界模型|生成模型|生成式|多模态|"
                   r"机器学习|深度学习|强化学习|自然语言|计算机视觉|语音识别|语音合成|智能体|具身智能|"
                   r"预训练|后训练|模型(训练|评测|评估|推理|算法|优化|压缩|部署|服务|数据)|算法|"
                   r"豆包|扣子|即梦|混元|元宝|"
                   r"(?<![A-Za-z])(?i:doubao|coze|dreamina|trae|hunyuan|codebuddy)(?![a-z])")
# the role part of "微信搜索-AI Infra 工程师-大模型推理方向" or "用户运营-AI创新业务"
ZH_DASH = re.compile(r"\s+[-–]+\s+|(?<=[\u4e00-\u9fff）)」》])\s*[-–]+\s*|[-–]+(?=[\u4e00-\u9fff（(《])")
ZH_ROLE = re.compile(r"工程师|专家|经理|研究员|科学家|分析师|设计师|架构师|运营|负责人|(?i:leader)|"
                     r"实习生|主管|总监|顾问|策划|编辑|销售|BD|讲师|导演|HRBP")
ZH_SOFTWARE = re.compile(r"(?<!商务)(?<!市场)(?<!客户)(?<!业务)(?<!渠道)(?<!生态)开发(?!者)|前端|"
                         r"后端|后台|服务端|客户端|移动端|全栈|测试|运维|SRE|软件|嵌入式|Android|iOS|"
                         r"鸿蒙|HarmonyOS|DevOps")
ZH_ENGINEER = re.compile(r"工程师|架构师|技术专家|研发|技术负责人|(?i:tech lead|engineer)")
ZH_ML = re.compile(r"算法|模型|机器学习|深度学习|强化学习|多模态|视觉|语音|训练|推理|人工智能|智能体|"
                   r"具身|感知|评测|研究|(?<![A-Za-z])(AI|NLP|CV|LLM|RL|Agent|AIGC)(?![a-z])")
ZH_SOLUTIONS = r"解决方案|售前|业务架构|行业[^-–]{0,6}架构师|交付|实施|技术支持|客户成功|FDE|前线部署|现场部署|咨询架构师|(?i:forward[- ]deployed)"
ZH_OTHER_ROLE = re.compile(r"产品(经理|负责人|总监|专家|(?i:leader))|项目经理|科学家|研究员|分析师|"
                           r"设计师|策划|运营(?!开发)|销售|法务|律师|政策|" + ZH_SOLUTIONS)
# ByteDance's own categories: backend / frontend / client / QA / ops engineering
SWE_UNIT = re.compile(r"(研发|R&D) · (后端|前端|客户端|测试|运维|Backend|Frontend|Client|Testing|"
                      r"DevOps)$")
ZH_HARDWARE = re.compile(r"硬件|芯片|电路|射频|嵌入式|固件|光学|机械|结构(设计|工程)|减速|电机|传感器|"
                         r"模组|封装|量产|制造|PCB|SoC|服务器|网络设备")
ZH_SUPPORT = re.compile(r"招聘|高招|猎头|HRBP|(?<![A-Za-z])HR(?![A-Za-z])|人力资源|人才发展|组织发展|员工关系|薪酬|福利|财务|会计|税务|审计|内审|内控|采购|行政|前台|"
                        r"IT支持|桌面支持|秘书|出纳|司库")
ZH_SUPPORT_UNIT = re.compile(r"(研发|R&D) · (硬件|Hardware)$|职能 / 支持 · (人力|财务|采购|IT支持|内审|"
                             r"行政|内控)$|Corporate Function / Support · (HR|Finance|Procurement|"
                             r"IT support|Facilities|Internal Approval)$|· (行政支持|人力资源|财务)( · |$)")

SUPPORT = re.compile(
    r"(?i)\b((?!recruitment program)recruit\w*|sourcer|"
    r"talent (acquisition|partner|sourcing|coordinator|operations|lead|strategy|management|"
    r"marketplace|specialist|associate|scout|advisor)|candidate (engagement|experience|sourcing)|head of talent|^talent$|strategic finance|"
    r"billing (manager|operations|specialist)|"
    r"people|HRBP|HRIS|HR|MHLS|MyHR|human resources|total rewards|benefits|payroll|compensation|"
    r"learning (and|&) development|L&D|employee (relations|experience)|internal mobility|"
    r"global mobility (lead|manager|partner|specialist)|immigration (specialist|partner|manager|lead)|"
    r"accounting|accountant|accounts (payable|receivable)|tax|treasury|"
    r"controller\w*|audit|FP&A|procurement|sourcing lead|order[- ]to[- ]cash|"
    r"revenue (accounting|operations)|facilities|workplace|real estate|realty|office manager|"
    r"executive assistant|administrative|receptionist|construction|electrician|"
    r"executive (business partner|operations)|(business|site) administrator|studio coordinator|"
    r"office (operations|coordinator|administrator)|creative assistant|casting assistant|staffing admin\w*|"
    r"workforce staffing|onboarding coordinator|travel (and|&) expense|"
    r"technician|IT (support|operations|systems|service)|help ?desk|"
    r"paralegal|legal operations|corporate development|deal desk|"
    r"rezeption\w*|relocation (?:services|specialist)|labou?r relations|LOA|leave of absence|ER investigator|human capital|"
    r"talent (?:strategist|program)|business assistant|meeting coordinator|travel operations?|VAT|auditors?|"
    r"payment administrator|invoice[\s-]to[\s-]pay|procure[\s-]to[\s-]pay|consolidation (?:manager|accountant)|"
    r"transaction (manager|principal))\b")
# the user keeps these (2026-12-27): data centres, supply chain / logistics, investor relations,
# also when the title names a trade the SUPPORT list drops ("Data Center Controls Engineer"); on-site technicians go (DC_TECH)
KEPT_FUNCTIONS = re.compile(r"(?i)\bdata ?cent(er|re)s?\b|\bsupply chain|\blogistic|\binvestor relations|"
                            r"数据中心|机房|IDC|供应链|物流|仓储|投资者关系")
TRADES = re.compile(r"(?i)\b(construction|electricians?|technicians?|facilit(y|ies)|workplace)\b")
SUPPORT_UNIT = re.compile(r"(?i)^(finance|strategic finance|people|people · .*|workplace|IT|"
                          r"scaling · hardware|hardware)$")

POLICY = (r"polic(y|ies)|governance|global affairs|government (affairs|relations)|"
          r"(external|public) affairs|regulat\w*|\blegal\b|counsel|ethic\w*|trust (&|and) safety|"
          r"safeguards|integrity|investigat\w*|threat intel\w*|compliance|public benefit")
# first matching track wins; None = matched by ML_ENG / SOLUTIONS_ENG
# (name, English, Chinese); Chinese titles are matched against both
TRACKS = [
    ("data", r"data scien\w*|economist|statistician|quantitative", r"数据科学|经济学家|统计|量化"),
    ("research", r"scientists?|researchers?|applied science|\bRE/RS\b", r"研究员|科学家"),
    ("solutions", SOLUTIONS_ENG, ZH_SOLUTIONS),
    ("product", r"product manag\w*|program manag\w*|\bTPM\b|\bPMT\b|\bPM\b|project manag\w*",
                r"产品经理|项目经理|项目管理|产品(负责人|总监|主管|专家|策划|架构师|(?i:leader))|PMO"),
    # no "eng" track since 2026-12-27: every engineering role but the customer-facing ones is left out
    ("product", r"product (lead|owner|director|operations)|head of product|designer|\bUX\b|"
                r"product\b", r"产品(?!运营)|设计|交互|体验|策划"),
    ("policy", POLICY, r"政策|治理|合规|法务|法律|律师|公共事务|政府事务|政府关系|伦理|隐私|信任与安全"),
    ("policy", r"safety|risk|security|responsible|incident|detection|abuse|red team\w*|fraud",
               r"安全|风控|风险|审核|反作弊|欺诈|黑产"),
    ("data", r"analyst|analytics|annotat\w*|labell?ing|data quality|model reinforcement|"
             r"reinforcement training", r"数据分析|分析师|商业分析|经营分析|(?<![A-Za-z])BI(?![a-z])"),
    ("research", r"research|fellow\w*|residen\w*|postdoc\w*", r"研究|博士后"),
    ("business", r"sales|account|customer|solutions?|partner\w*|business|strateg\w*|operations|"
                 r"marketing|communications?|go[- ]to[- ]market|\bGTM\b|success|specialist|"
                 r"consult\w*|\bcons\b|delivery|deploy\w*|enablement|education|community|"
                 r"developer relations|growth|evangelist|advocate|ads\b|advisor|executive|"
                 r"copywriter|writer|content|brand|creative|editor|events|social media|"
                 r"head of|director|lead|manager",
                 r"运营|销售|商务|BD|市场|营销|战略|投资|客户|渠道|增长|品牌|公关|内容|编辑|生态|合作|"
                 r"咨询|顾问|讲师|培训|招商|行业|商业化|经理|负责人|总监|专家|主管|(?i:leader)|导演|"
                 r"创作|制片|主播|达人"),
]
TRACKS = [(name, rx if not isinstance(rx, str) else re.compile(r"(?i)\b(" + rx + r")"),
           re.compile((rx.pattern if not isinstance(rx, str) else r"(?i:\b(" + rx + r"))") + "|" + zh))
          for name, rx, zh in TRACKS]

# Internships are left out (user's rule); fixed-term programs (fellowships, residencies,
# rotational and trainee programs) stay, as kind "program".
INTERN = re.compile(r"(?i)\b(interns?|internships?|students?|summer\s+(?:associate|analyst)s?|co-?op|apprentice\w*|praktik(um|ant\w*)|werkstudent\w*|"
                    r"auszubildende\w*|ausbildung|duales studium|stagiaire|alternan(ce|t|te)|pasant[ea]s?|pasant[ií]a|"
                    r"becari[oa]s?|est[aá]gio|estagi[aá]ri[oa]|tirocinio|stagista)\b|インターン|实习")
# a PhD or postdoc required by the title (the user's rule of 2026-12-28, both tabs; the JD's degree is read by Claude)
PHD_TITLE = re.compile(r"(?i)post-?doc|postdoctoral|博士后|\bph\.?\s?d\.?\s+(students?|candidates?|fellows?|positions?|"
                       r"researchers?)\b|\bdoctoral\s+(students?|candidates?|fellows?|researchers?|positions?)\b")
# a U.S. security clearance in the title: only citizens can hold one (the user's nationality rule, 2026-12-28)
CLEARANCE = re.compile(r"(?i)\b(TS/SCI|top secret|secret clearance|security clearance|active clearance|"
                       r"clearance required|CTJ|U\.?S\.? citizens?(hip)?)\b")
PHARMACIST = re.compile(r"(?i)\bpharmacists?\b")  # the user's rule of 2026-12-28 ("Pharmacist in Charge")
# Roles that need long medical training or a clinical licence (the user's rule of 2026-12-31: 「护士或者需要医学培训的不要」,
# 「Healthcare Advocate这种可以，但是那种明显需要培训的不要」): nurses / nurse practitioners, physicians, psychiatrists,
# therapists, medical directors / fellows (MD), pharmacy managers (pharmacists in charge), certified pharmacy technicians,
# Amazon's onsite medical representatives (EMT / medic first responders). Patient advocates, care coordinators, customer
# care, medical coders and clinical-trial operations stay.
MEDICAL = re.compile(r"(?i)\bnurs(?:e|es|ing)\b|\bphysicians?\b|\bpsychiatrists?\b|\btherapists?\b|\bdoctors?\b(?!al)|"
                     r"\bsurgeons?\b|\bdentists?\b|\bmidwi(?:fe|ves)\b|\bparamedics?\b|\bEMTs?\b|\bphlebotomists?\b|"
                     r"\bmedical\s+(?:director|fellow|representative|doctor|officer)s?\b|\bpharmacy\s+manager\b|"
                     r"\bpharm(?:acy)?\.?\s+tech\w*|\b(?:MRI|CT|radiologic|imaging)\s+technologists?\b|护士|医生|医师|药剂师")
# Roles that do only finance (the user's rule of 2026-12-31: 「纯财务的不要」, "Senior Financial Analyst, Cloud Product
# Finance"): financial analysts, finance managers / associates / leads, product / sales / production finance, FP&A.
# Finance and strategy, structured finance, financing products, finance-industry sales and solutions, pricing, risk,
# counsel and consultants who implement finance software stay.
PURE_FIN = re.compile(r"(?i)\b(?:financial\s+(?:analyst|reporting|planning)|finance\s+(?:analyst|manager|associate|director|"
                      r"lead|business\s+partner\w*|executive|data\s+analyst|systems|rotational|hire|operations|controller)|"
                      r"(?:sales|product|production|program|central|corporate|cloud\s+billed|gtm)\s+finance\b|FP&A|"
                      r"(?:director|manager|vp|head),?\s+(?:of\s+)?finance\b|financial\s+systems|finance\s+officer|"
                      r"finance\s*(?:&|and)\s*business\s+management|\bG?F&BM\b|product\s+control)")
# Roles that need a law licence (the user's rule of 2026-12-31: 「需要法律执照的不要」): counsel / attorneys / lawyers by
# title ("Outside Counsel Management" is not one), and, by the JD's degree text, any role whose required qualification
# is admission to a bar (「律师执业资格（必需）」: Harvey's and Legora's licensed legal engineers, TikTok's eDiscovery lead).
LAW_TITLE = re.compile(r"(?i)\b(?:counsel|attorneys?|lawyers?|solicitors?|barristers?)\b(?!\s+(?:management|general))|律师")
LAW_LICENCE = re.compile(r"律师执照|律师资格|律师执业|执业律师|律师协会|须为律师|合格律师|"
                         r"(?=[^；;]*(?:律师|法律|法学|JD|J\.D|bar))[^；;]*执业(?:资格|执照)")
NOT_REQUIRED = re.compile(r"优先|加分|期望|理想|无需|不需|不要求|preferred", re.I)


def law_licence(j: dict) -> bool:
    return any(LAW_LICENCE.search(c) and not NOT_REQUIRED.search(c)
               for c in re.split(r"[；;]", j.get("degree") or ""))


# Roles that do only legal work (the user's rule of 2026-12-31: 「纯法务也不要」): contracts managers / administrators /
# specialists, legal analysts / programme managers / trainees, heads of legal, eDiscovery, IP rights. Legal engineers,
# legal-data and legal-AI product roles, proposals and compliance stay.
PURE_LEGAL = re.compile(r"(?i)(?<!site )(?<!utility )(?<!clinical )(?<!campus )(?<!construction )\bcontracts?\s+(?:manager|administrator|specialist|negotiator|analyst)\b|"
                        r"\blegal\s+(?:trainee|analyst|program\s+manager|operations|specialist|assistant|coordinator|director)\b|"
                        r"\bhead\s+of\s+legal\b|\be-?discovery\b|\b(?:IP|intellectual\s+property)\s+rights\s+(?:manager|specialist)\b|"
                        r"\bcontract\s+lifecycle\s+management\b|\boutside\s+counsel\s+management\b|rechtsreferendar|法务(?!AI|产品)")
LEGAL_KEEP = re.compile(r"(?i)proposal|engineer|product|\bdata\b|sales|solutions")
# Pure graphic / brand / motion design (the user's rule of 2026-12-31: 「纯图片设计，视频剪辑不要」; video editors were already
# named): such titles go unless the summary's first sentence is about a product's interface (UI, interaction, design
# system, design language, a model), judged in named_by_jd. Product / UX / UI, web, interactive and content designers stay.
GRAPHIC_TITLE = re.compile(r"(?i)\b(?:brand|visual|motion|graphic|marketing|creative)\s+designers?\b|"
                           r"^\s*(?:senior\s+|sr\.?\s+|lead\s+|junior\s+|founding\s+)?designer\b(?!\s*,\s*web)|\bart\s+director\b|"
                           r"\bgraphics?\s+(?:associate\s+)?producer\b|\b(?:technical\s+)?illustrators?\b|\bproduction\s+designer\b|"
                           r"\bmarketing\W+designer\b|视觉设计|美术设计|平面设计|品牌设计|品牌视觉|原画")
UI_JD = re.compile(r"界面|UI|交互|用户体验|数字体验|产品体验|设计系统|设计语言|工程团队|(?<!大)模型")


def graphic_by_jd(j: dict) -> bool:
    first = re.split(r"[。！]", j.get("summary") or "", maxsplit=1)[0]
    return bool(GRAPHIC_TITLE.search(j.get("title") or "") and first and not UI_JD.search(first))


FIN_KEEP = re.compile(r"(?i)finance\s+(?:and|&)\s+strategy|engineer|product\s+manag\w*|account\s+(?:executive|manager)|risk|"
                      r"financing|financial\s+services?|financial\s+institutions|counsel|legal|pricing|structured|consultant")
# single roles the user named (2026-12-28): Apple's "Shipping Specialist" and its IS&T HelpLine (internal IT help desk)
NAMED = re.compile(r"(?i)\bshipping specialists?\b|\bhelp ?line\b|"
                   r"\bshipping\s*(?:&|and|/)\s*(?:receiving\b|freight coordinators?\b)|"
                   # fiber network build-out (2026-12-29: "Infrastructure Technical Program Manager, ... Fiber Deployment")
                   r"\bfib(?:er|re)\b|\bglobal connectivity infrastructure\b|"
                   # customs clearance desk work (2026-12-29: "Customs Brokerage Specialist, ACT Destination Operations")
                   r"\bcustoms\s+(?:brokerage\s+)?specialists?\b|"
                   # Amazon's sanctions-list screening desk (2026-12-31: "Sanctions Risk Specialist (Chinese), GBS -
                   # Denied Party Screening"); its scientists and sanctions counsel stay
                   r"\brisk specialists?\b.*\bdenied party screening\b|"
                   # Amazon's site loss-prevention staff (2026-12-31: "Security and Loss Prevention Specialist, NA");
                   # their managers stay
                   r"^(?!.*\b(?:manager|leiter\w*)\b).*(?:\bloss prevention\s+(?:specialists?|experts?)\b|"
                   r"\bspezialist\w*\s+sicherheit\s+und\s+verlustpr[äa]vention)|"
                   # Amazon XL (bulky items) floor managers (2026-12-31: "Area Manager II, AMXL"); XLDS / XLFC are its sites
                   r"\barea manager\b.*\b(?:AMXL|XLDS|XLFC)\b|"
                   # 2026-12-31: Amazon's operations field-engineering project / program managers ("Engineering Program
                   # Manager, NA Field Engineering"), migration delivery consultants ("Delivery Consultant - Migration,
                   # Cloud Platform and Migrations") and Amazon Connect applied-AI solutions architects
                   r"^(?=.*\b(?:engineering\s+(?:program|project)\s+manager|project\s+engineering\s+manager)\b)(?=.*\bfield\s+engineering\b)|"
                   r"\bdelivery consultant\b\s*[-–,]?\s*(?:mainframe\s+)?migrations?\b|"
                   r"\bapplied ai solutions architect\b.*\bamazon connect\b|"
                   # 2026-12-31: Apple's AIML residencies on the Apple Foundation Model team ("AIML Resident - Apple
                   # Foundation Model (AFM)") and Personal Intelligence & Experiences; the other AIML residencies stay
                   r"\baiml resident\b.*\b(?:apple foundation models?|AFM|personal intelligence)\b|"
                   # 2026-12-31: Amazon Books' seasonal risk-management coordinators ("Risk Management Coordinator
                   # Seasonal, Books Risk Management [A]", Costa Rica)
                   r"\bbooks risk management\b|"
                   # 2026-12-31, judged by the JD (hands-on implementation of AWS solutions for customers): every AWS
                   # ProServe delivery consultant after "Delivery Consultant - Application Modernization" and "Delivery
                   # Consultant, Storage" (AI/ML, security, DevOps, data, app dev, Connect and Lex, associates too) and
                   # ProServe's AI/ML consultants; engagement / practice managers, ProServe sales and Ripple's treasury
                   # implementation consultants stay (Amazon's opaque "Professional Services II - AMZ…" titles: run.excluded)
                   r"\b(?:delivery\s+cons(?:ultant)?s?|deliverycons)\b|\bai/?ml consultant\b.*\bprofessional services\b|"
                   r"^consultant\s*-\s*machine learning\b.*\bproserve\b|"
                   # 2026-12-31 ("Senior Editor & Technical Writer", CAIS): writing and editing as the job - editors of
                   # publications, technical writers, content writers / editors, copywriters, writers; UX content
                   # designers, content strategists, music editors and 编辑 (moderation, author relations) stay
                   r"\btechnical (?:content\s+)?writers?\b|\bcopywriters?\b|\bcontent (?:writer|editor)s?\b|"
                   r"\b(?:senior|managing|staff|transparency)\s+editor\b|^\s*(?:senior\s+|staff\s+)?writer\s*$|"
                   r"\bcreative lead,\s*writer\b|编剧|\bcreative,\s*copy\b|"
                   r"\bconsultant,?\s+migrations?\b.*\bprofessional services\b|后期(?:特效|制作|剪辑|(?i:leader))|视效艺术家|"
                   # 2026-12-31 ("Social Video Producer", Epoch AI): making videos hands-on (shoot, edit, motion graphics);
                   # producers who manage productions, events or design teams stay
                   r"\bvideo\s+(?:producer|editor)s?\b|\bvideographers?\b|\beditor\s*\+\s*motion graphics\b|"
                   r"\byoutube producer\b|\bcreative video lead\b|\bcreative lead\s*\(video\)|剪辑师|"
                   # 2026-12-31 ("CM-抖音生活服务（陕西）", "游玩小组负责人（低星酒店）-抖音生活服务"): selling to local merchants in
                   # 抖音生活服务 (city / client managers, sales team leads, key-account sales, hotel agent sales); its analysts,
                   # operations, product and channel (服务商) roles stay
                   r"^(?:CM\b|游玩小组负责人|大客户销售|城市经理|酒店代理管理销售).*生活服务|"
                   # 2026-12-31 ("版权数据支持（番茄小说）-CQC"): ByteDance CQC's copyright monitoring and governance desk
                   r"版权.*CQC")
# occupational health and safety (EHS / WHS / HSE; user's rule of 2026-12-29: "不要 EHS Specialist"); lawyers who
# advise on it stay, and so do AI safety, trust & safety, product / aviation / robotics safety
EHS = re.compile(r"(?-i:\b(?:EHS|HSE|EH&S|WHS|HSSE)\b)|(?i:\benvironment(?:al)?,?\s+health,?\s*(?:&|and)\s*safety\b|"
                 r"\bhealth\s*(?:&|and)\s*safety\b|\boccupational\s+(?:health|safety)\b|\bworkplace\s+(?:health|safety)\b|"
                 r"arbeitssicherheit|\bergonomists?\b|\bgraduate safety specialists?\b|\bindustrial hygien\w*|\binjury prevention\b|"
                 r"\bsafety training\s+(?:manager|specialist|coordinator|lead)\b)")
COUNSEL = re.compile(r"(?i)\bcounsel\b|\battorney\b|\blawyer\b")
# manual labour (user's rule of 2026-12-29, "明显体力活的都去掉"): warehouse / fulfilment floor, forklift, material
# handling, food service, cleaning, building trades, machine shop, maintenance trades, drivers; data-centre
# technicians are DC_TECH below
PHYSICAL = re.compile(
    r"(?i)\bground handlers?\b|\brobot(?:ics)?\s+(?:operators?|pilots?)\b|\bteleoperation\s+tech\w*|\bdata collection operators?\b|"
    r"(?<!flight )\btest operators?\b|\bshop foreman\b|\bfield superintendent\b|\bloading dock\b|\binsertion/personalization\b|\bdata entry\b|"
    r"\bsystem services? representatives?\b|\bservice support rep\b|\brobotics maintenance specialist\b|"
    r"\b(?:site ops|operations control) supervisor\b.*\bsort cent(?:er|re)\b|"
    r"\bwarehouse\s*(?:(?:&|and)\s*inventory\s+)?associates?\b|\binventory\s*(?:&|and)\s*warehouse\s+associates?\b|"
    r"\bmaterials?\s+associates?,?\s+warehouse\b|\bdata\s*cent(?:er|re)\s+materials?\s+associates?\b|\bforklift\b|\bmaterials?\s+handlers?\b|\blogistics\s*(?:/\s*warehouse\s+)?technicians?\b|"
    r"\b(?:lead\s+)?fulfil+ment\s+(?:operations\s+)?associates?\b|\bon-?site[^)]*warehouse\b|\bprocess assistants?\b|"
    r"\bfc associates?\b|^\s*technician(?:\s+[ivx]+)?(?:\s*-\s*nights)?,\s*re:cycle\b|"
    r"\bbaristas?\b|\b(?:sous\s+)?chefs?\b(?!\s+of\s+staff)|\bchef de partie\b|\bwaitstaff\b|\bcaterings?\s+supervisor\b|\b(?:prep|line)\s+cooks?\b|\bcooks?\b|\bdishwashers?\b|\bjanitor\w*|\bcustodian\w*|\bcleaners?\b|\bhousekeep\w*|"
    r"\bplumbers?\b|\bcarpenters?\b|\belectricians?\b|\bwelders?\b|\bmachinists?\b|\bpainters?\b|\bcnc\b|"
    r"\b(?:machine|machine fabrication|press brake|production)\s+operators?\b|\bfabrication lead\b|\blabou?rers?\b|"
    r"\bmech(?:atronics?)?\s*(?:&\s*robotics\s*)?tech(?:nicians?)?\b(?!\s*(?:trainer|learning))|\bmechatroniker\w*|\b(?:industrie)?elektroniker\w*|\belektriker\w*|"
    r"\b(?:industrie)?mechaniker\w*|\bservicetechniker\w*|\binstandhaltungstechniker\w*|\bvorarbeiter\w*|"
    r"\btechnicien\.?\w*\s+de\s+maintenance\b|\btechnik údržby\b|\belektromekanisk tekniker\b|"
    r"\b(?:delivery|truck|van|bus|shuttle|tap)\s+drivers?\b|\bdrivers?\s+(?:trainer|helper)s?\b|\bcouriers?\b|^\s*drivers?\s*(?:$|[&/,(–-]|and\b)|\bmovers?\b")
# on-site data-centre technicians (user's rule of 2026-12-29, "去掉"): server / network / facilities / controls
# technicians, installers, the facilities operations-centre operators, their trainees and hiring events; data-centre
# managers, engineers, trainers, programme managers and the IDC specialists stay (KEPT_FUNCTIONS)
DC_PLACE = (r"(?:data\s*cent(?:er|re)s?|datacent(?:er|re)s?|\bDC[OC]\b|\binfra(?:structure)?\s+delivery\b|"
            r"\bcritical\s+facilit(?:y|ies)\b|\bnw\s+deployment\b|centre\s+de\s+donn[ée]es|数据中心|机房)")
DC_TECH = re.compile(r"(?i)^(?=.*" + DC_PLACE + r")"
                     r"(?=.*(?:\btech(?:nicians?|s)?\b(?!\s+lead)|\btechnicien\w*|\boperators?\b|\btrainees?\b|\bhiring event\b|技术员))"
                     r"(?!.*\b(?:manager|mgr|director|engineer|engr|trainer|training)\b)")
# Amazon's warehouse / delivery-station floor managers (the user's rule of 2026-12-31, "去掉，只要jd差不多":
# every Area / Shift Manager whose JD is the AMXL one, leading hourly associates through a shift for safety,
# quality, attendance and output; Graduate / German Schichtleiter and Bereichsleiter, transport yards, ICQA,
# grocery, air, pharmacy floors). Other JDs stay: maintenance (RME, Instandhaltung), data centres,
# commissioning, construction (DCCM), physical security, the NOC, volume planning, Nexus scheduling.
FLOOR_MANAGER = re.compile(
    r"(?i)^(?!.*(?:\bRME\b|instandhaltung|maintenance|wartung|data\s*cent|\bDCCM\b|commissioning|"
    r"physical\s+security|\bNOC\b|planning|technical\s+area\s+manager|\bnexus\b))"
    r"(?=.*(?:\b(?:area|shift|schicht)[\s-]*manager(?::?in(?:nen)?)?\b|\bschichtleiter\w*|\bbereichsleiter\w*|"
    # 2026-12-31 ("Graduate Logistik Manager:in - Graben"): German graduate / junior logistics managers lead up to
    # 100 associates on a shift, as do Bereichsleitung / Logistikleitung; "Senior Operations Leadership" leads them
    r"\b(?:graduate|junior)?\s*logistik[\s-]*manager(?::?in(?:nen)?)?\b|\blogistikleitung\b|\bbereichsleitung\b|"
    r"\bsenior operations leadership\b|"
    # 2026-12-31 evening: the Operations Supervisors a level below (German Gruppenleiter Logistik), the same shift JD
    r"\boperations\s+supervisor\b|\bgruppenleiter\w*\s+logistik\b|"
    # audit of 2027-01-01: German Abteilungsleiter in Logistik, site / station managers and leads, ICQA managers,
    # fulfilment-centre, line-haul and logistics supervisors, assistant general managers of a site
    r"\babteilungsleiter\w*(?::in)?\s+in\s+(?:der\s+)?logistik\b|\bsite\s+manager,?\s+operations\b|^\s*manager\s+I{1,3},?\s+operations\b|\bsite\s+lead(?:er)?\b|"
    r"\b(?:senior\s+)?station\s+manager\b|\bICQA\b.*\bmanager\b|\bfulfil+ment\s+cent(?:er|re)\s+supervisor\b|"
    r"\bline\s*haul\s+supervisor\b|\blogistics\s+supervisor\b|\bassistant\s+general\s+manager\b|"
    r"^\s*(?:sr\.?|senior)\s+manager,?\s+operations\b|"
    r"\boperations\s+(?:shift\s+manager|manager\b.*\bshift)\b))")


# ... and the operations managers over them (2026-12-31, "Operations Manager - Commerce City, CO": the same JD a level
# up, leading area managers and hourly associates through the shifts of a site; senior, transportation, ICQA, RSR,
# MBA Pathways and German Betriebsleiter included). Operations managers of data centres, the NOC, marketing, sales,
# trade compliance, partners, research and strategy have other JDs and stay.
SITE_OPS_MANAGER = re.compile(
    r"(?i)^(?!.*(?:data\s*cent|marketing|sales|\btrade\b|partner|research|strategy|support\s+engineering|\bNOC\b|"
    r"network\s+operations|\bleo\b|\bEU\s+quality\b|\bAWS\b|financ|\bprogram\s+manager|product|vendor|seller|"
    r"\bretail\b|content|customer|security|compliance|incident|authori[sz]ation|investigat|secure facility|\bELM\b))"
    r"(?=.*(?:\boperations\s+manager\b|\bbetriebsleiter))")


# Amazon's opaque "Professional Services II - AMZ27295.3" titles: by the JD summary, the ones that implement AWS
# solutions for customers are delivery consultants (NAMED, 2026-12-31); the Amazon Ads analytics ones stay.
PROSERVE_OPAQUE = re.compile(r"(?i)^professional services i{1,3}\b")
AWS_DELIVERY = re.compile(r"AWS")


# Internal administrative support (the user's rule of 2026-12-31: 「这种行政的不要Senior Associate, Global Operations」,
# CPI's office-operations role), judged by the JD summary's first sentence: it says the role gives administrative
# support, runs an office's day-to-day operations or manages someone's calendar and travel. Titles that say so go in
# roles.SUPPORT (executive business partners, office coordinators, business / site administrators, …).
ADMIN_JD = re.compile(r"(提供|负责|承担)[^。；]{0,20}(行政支持|行政运营支持|行政与运营支持|运营与行政支持|日常行政)|"
                      r"协调行政、|(?<!新闻)办公室(的)?日常运营|办公室后勤|管理(高管|领导)?(的)?日程[^。；]{0,10}差旅|"
                      r"日程管理[^。；]{0,10}差旅")


def admin_by_jd(j: dict) -> bool:
    first = re.split(r"[。！，,；]", j.get("summary") or "", maxsplit=1)[0]  # its first clause: what the role mainly does
    # "为客户提供…客户服务、运营、营销和行政支持" (JPMorgan's Private Client Investment Associates): admin is one of several
    return bool(ADMIN_JD.search(first)) and not re.search(r"客户服务|营销|销售|投资|交易", first)


# Recruiting by the JD (the user's rule of 2026-12-31, 「纯纯recruiter岗位不要」): the summary's first clause is about
# finding, engaging or hiring candidates; not managers who hire their own team, nor recruiting merchants, creators,
# partners, suppliers, experts or participants for the business, nor building recruiting systems or products
RECRUIT_JD = re.compile(r"招聘(?!欺诈)|人才(搜寻|寻访|获取|招募)|(识别|吸引|寻找|招募)[^，。；]{0,6}人才|"
                        r"候选人(拓展|获取|搜寻|外联)|联络候选人")
RECRUIT_NOT = re.compile(r"团队|培养|培训|商家|达人|创作者|主播|专家|合作伙伴|代理|供应商|志愿者|参与者|讲者|用户|"
                         r"系统|工具|平台|产品|项目")


# Logistics and supply-chain staff below manager level (the user's rules of 2026-12-31, judged by function:
# 「Logistics Services Specialist (12-month Contract) 不要」, then Last Mile / Returns Coordinator, Network Optimization
# Analyst, Last Mile S&OP Specialist): specialists, associates, coordinators, analysts and planners who run or plan
# day-to-day logistics: spare-parts rooms, shipping and receiving, inventory, transport and delivery exceptions, 3PL
# follow-up, yard moves, network optimisation, S&OP and demand planning. Managers, programme managers, engineers,
# scientists and logistics partnership, business-development, training, regulatory and systems roles stay, and so
# do compute / data-centre capacity planners (no logistics word).
LOGISTICS_WORD = re.compile(r"(?i)\b(logistics?|shipping|freight|fulfil+ment|warehouse|inventory|spare parts?|parts|"
                            r"materials?|transportation|receiving|dispatch|RMA|supply chain|last[\s-]mile|returns|"
                            r"network (optimi[sz]ation|planning)|S&OP|demand plann\w*|supply[\s/]*demand|supply plann\w*|"
                            r"demand\s*(?:&|and)\s*supply|stock control|inventory control|factory plann\w*|middle mile|load planning|"
                            r"sales\s*(?:&|and)\s*operations planning)\b|"
                            r"物流|仓储|仓库|配送|备件|供应链")
LOGISTICS_LEVEL = re.compile(r"(?i)\b(specialist|associate|coordinator|assistant|clerk|technician|agent|administrator|supervisor|scheduler|officer|"
                             r"representative|operator|controller|analyst|planner)\b|专员|助理|管理员|分析师")
LOGISTICS_KEEP = re.compile(r"(?i)manager|program|engineer|scientist|architect|director|head|strateg|"
                            r"product|sales|account|business develop|solutions|consultant|lead\b|counsel|leiter|"
                            r"partnership|learning|training|configuration|regulatory|communications|经理|主管|"
                            r"systems?\s+analyst|business\s+systems?|\bERP\b|\bSAP\b|application|insurance|compliance|security|risk")


def logistics_desk(title: str) -> bool:
    return bool(LOGISTICS_WORD.search(title) and LOGISTICS_LEVEL.search(title) and not LOGISTICS_KEEP.search(title))


# Data-centre operations crews' managers and field engineers (the user's rules of 2026-12-31: 「不要 Data Center Operations
# Field Engineer」, 「不要 Overnight Data Center Operations Manager」, 「不要 Data Center Operations Manager - Swing Shift」,
# judged by function): managers of the on-site operations, facilities, infrastructure-delivery and technician crews (day,
# night or swing shift) and field engineers who install and repair servers on site. Data-centre programme / project,
# construction, security, acquisition, forecasting, capacity and community roles stay.
DC_OPS = re.compile(r"(?i)^(?:(?:senior|sr\.?|regional|overnight)\s+)*data cent(?:er|re)\s+(?:operations\s+|ops\s+|nights?\s+|"
                    r"area\s+|facilit(?:y|ies)\s+(?:operations\s+)?|infrastructure delivery\s+|(?:critical environment\s+|"
                    r"inventory & asset\s+)?technician\s+|engineering facility\s+)?manager\b|"
                    r"data cent(?:er|re) operations field engineer")
# Carrier and transport execution managers (the user's rule of 2026-12-31: 「不要 3PL Carrier Execution Manager, 3PL
# Transportation」, judged by function): managers of carriers' day-to-day performance and compliance, linehaul /
# middle-mile dispatch, delivery stations and delivery partners (DSPs), regional fleets, site transportation teams and
# logistics / order-fulfilment operations. Logistics programme and product managers, S&OP / capacity planning,
# supplier, partnership, settlement and system-solution managers stay, and so do wireless-carrier account managers.
CARRIER_OPS = re.compile(r"(?i)^(?!.*\b(?:program|account manager|integration)\b).*\b3PL\b|\bcarrier (?:execution|manager|management|compliance|health)\b|"
                         r"\blinehaul (?:operations|management)\b|\bmiddle mile dispatch\b|\bdispatch manager\b|"
                         r"\bdeliver(?:y|ty) station manager\b|\bdeliver(?:y|ty) (?:service )?partner manag\w*\b(?!.*\b(?:FDE|services)\b)|"
                         r"\bon the road manager\b|"
                         r"\bregional fleet manager\b|^\s*sr\.?\s+transportation manager\s*$|\blogistics operations manager\b|"
                         r"\blogistics executive\b|\bmanager, operations\b.*\btransportation services\b|"
                         r"\bglobal transportation and logistics\b|\border fulfil+ment manager\b")
# Emergency-escalation response desks (the user's rule of 2026-12-31: 「不要 TikTok Shop - Emergency Response Management
# Operations Manager」): e-commerce and trust-and-safety emergency response; crisis-management and security incident
# response roles stay.
EMERGENCY_OPS = re.compile(r"(?i)\bemergency response\b|应急响应")

# Very small startups (the user's rule of 2026-12-31: 「还在a轮的创业公司不要，或者seed轮的」, 「主要是筛掉超小公司」,
# 「没有明确确认种子轮就不卡,可以宽松一些」): companies whose latest round, as an announcement or a news report confirms,
# is a seed or Series A under $100M. Mega seeds / A rounds (Thinking Machines, AMI Labs, Humans&, Hark …), rounds
# whose name or close is unconfirmed (AfterQuery, OpenArt, Engram, Isara, Cartesia, Ndea, AGI Inc, Baba) and
# self-funded companies (Midjourney, Surge AI) stay. Checked 2026-12-31; a company that raises a Series B or a round
# of $100M+ comes off this list.
EARLY_STAGE = {
    "Adaption Labs": "种子轮 $50M（2026-02）", "Dream Labs": "种子轮 $90M（2026-10）",
    "Edison Scientific": "种子轮 $70M（2025-12）", "Elorian": "种子轮 $55M（2026-04）",
    "Fundamental Research Labs": "A 轮 $33M（2025-08）", "Inception Labs": "种子轮 $50M（2025-11）",
    "Inherent": "种子轮 $50M（2026-05）", "Physical Superintelligence": "种子轮 $58M（2026-09）",
    "Poetiq": "种子轮 $45.8M（2026-01）", "Radical Numerics": "种子轮 $50M（2026-06）",
    "Subquadratic": "种子轮 $29M（2026-05）", "Veeda AI": "种子轮约 $90M（2026-08）",
    "Taste Labs": "种子轮 $18.5M（2026-06）", "Typesafe": "种子轮 $40M（2026-09）",
    "Gray Swan AI": "A 轮 $40M（2026-05）", "Peec AI": "A 轮 $21M（2025-11）", "Aaru": "A 轮 $50–80M（2025-12）",
    "Tessera Labs": "A 轮 $60M（2026-05）", "LatchBio": "A 轮 $28M（2022-06）", "Retell AI": "种子轮 $4.6M（2024-08）",
}


def recruit_by_jd(j: dict) -> bool:
    first = re.split(r"[。；，,]", re.sub(r"（[^）]*）|\([^)]*\)", "", j.get("summary") or ""))[0]
    return bool(RECRUIT_JD.search(first) and not RECRUIT_NOT.search(first) and not first.startswith("该"))


# Generalist sales (the user's rule of 2026-12-31, 「纯纯generalist销售不要，垂直领域的可以」): quota-carrying sales
# titles (account executives, SDRs / BDRs, sales representatives / executives / managers / directors, heads of sales,
# key / commercial / SMB / mid-market / enterprise account managers, 销售) that name no industry vertical; a segment
# (enterprise, mid-market, SMB, commercial, strategic, startups, digital natives), a region or a language doesn't
# make one. Kept: an industry named in the title, team or the summary's first clause (healthcare, financial services,
# public sector, manufacturing, media, gaming, retail categories, 金融 / 医疗 / 汽车 …), sales specialists for one
# technology (GenAI, security, data), and sales engineering, operations, enablement, partnerships and customer success.
GEN_SALES = re.compile(
    r"(?i)\baccount executive|\bAEs?\b|\bsales\b|\bSDRs?\b|\bBDRs?\b|business development rep\w*|"
    r"\b(key|commercial|smb|mid[\s-]?market|enterprise|strategic|growth|named|territory|corporate|startup|digital native)"
    r"\s+account manager|account manager\s*[|,-]\s*(commercial|smb|mid[\s-]?market|enterprise|growth|startups?)|"
    r"client (partner|executive)|销售")
NOT_SALES = re.compile(
    r"(?i)sales\s*(engineer|enablement|operations?|ops\b|strateg|analyst|analytics|planning|compensation|incentive|"
    r"training|programs?|productivity|excellence|systems|tools|technology|insights|intelligence|data|science|finance|"
    r"recruit|support|admin|coordinator|and operations planning|& operations planning|S&OP|effectiveness|process|"
    r"readiness|content|marketing|deal desk|desk)|after[\s-]sales|program manager|events?\b|analytic\w*|measurement|enablement|planning|S&OP|solutions?\s*(engineer|architect|consultant)|engineer|"
    r"architect|marketing|product (manager|management|marketing|lead|owner|designer)|产品|scientist|counsel|legal|"
    r"technical account manager|customer success|partner(ship)?s? (manager|development|lead)|alliances?|"
    r"销售运营|销售支持|售前|培训|销售策略|销售分析|seller|recruiter")
VERTICAL_SPECIFIC = (
    r"health|life sciences?|pharma|biotech|medic|clinical|hospital|payer|provider|financial services|\bFSI?\b|"
    r"fintech|banking|\bbanks?\b|insurance|capital markets|asset manage|wealth|private equity|"
    r"public sector|government|\bgov\b|federal|\bfed\b|state (and|&) local|\bSLED\b|civilian|defen[cs]e|\bDoD\b|"
    r"national security|intelligence community|education|higher ed|edtech|\bK-?12\b|universit|academic|nonprofit|"
    r"non-profit|\bNGOs?\b|manufactur|industrials|automotive|\bauto\b|mobility|energy|resources|utilit|oil|\bgas\b|"
    r"mining|telco|telecom|carrier|media|entertainment|\bM&E\b|gaming|games|sports|retail|\bCPG\b|consumer (goods|packaged|"
    r"products?|brands?)|consumables|e-?commerce|travel|leisure|hospitality|restaurants?|food|beverage|\bF&B\b|dine|"
    r"local services|real estate|propert|construction|law firms?|legal (industry|vertical)|logistics|transportation|"
    r"supply chain|agricultur|aerospace|aviation|airlines?|semiconductor|hi-?tech|high tech|\bISVs?\b|independent software|"
    r"theatrical|film|studios?|music|publish|hedge funds?|\bQSR\b|\bconsumer\b|distribution|warehouse|robotics|"
    r"agenc(y|ies)|video production|\bSaaS\b|\btech(nology)?\b|"
    r"fashion|beauty|collectibles|jewel|luxury|home|electronics|books|toys|pets?\b|outdoor|apparel|lifestyle|"
    r"fragrance|hardlines|twitch|streaming|\bshop\b|commerce|residential|treasury|"
    r"金融|银行|保险|证券|私募|资产管理|财富管理|医疗|医药|医院|医生|诊所|药|健康|汽车|车企|教育|学校|高校|大学|政府|政企|政务|"
    r"公共部门|公共事业|非营利|公益|能源|电力|油气|采矿|矿业|制造|工业|半导体|零售|快消|消费品|消费电子|游戏|文旅|旅游|"
    r"航空|电商|地产|房产|建筑|本地生活|餐饮|酒店|酒旅|传媒|媒体|娱乐|影视|电影|影院|发行商|通信|电信|运营商|物流|法律|律所|"
    r"律师|法务|农业|美妆|住宅|财资")
VERTICAL = re.compile(r"(?i)" + VERTICAL_SPECIFIC + r"|vertical|industr(y|ies)|行业")
VERTICAL_SUMMARY = re.compile(r"(?i)" + VERTICAL_SPECIFIC)
TECH_SPECIALIST = re.compile(r"(?i)\bspecialists?\b|\b(gen\s?ai|ai|ml|machine learning|security|cyber\w*|data|"
                             r"analytics|database|inference|compute|gpu|copilot|black\s+belt)\b|\bproduct\s*[-–]|account executive product|crypto|stablecoins?|人工智能|AI|大模型|安全|数据")


# companies whose product is for one industry, so every seller there sells into it (legal, finance, healthcare AI)
VERTICAL_ORGS = {"Harvey", "Legora", "Rogo", "Forus"}


def generalist_sales(j: dict) -> bool:
    t = j.get("title") or ""
    if j.get("org") in VERTICAL_ORGS or not GEN_SALES.search(t) or NOT_SALES.search(t):
        return False
    first = re.split(r"[。；]", j.get("summary") or "")[0]
    return not (VERTICAL.search(t) or VERTICAL.search(j.get("unit") or "") or VERTICAL_SUMMARY.search(first)
                or TECH_SPECIALIST.search(t))


def named_by_jd(j: dict) -> bool:
    """Named roles whose title says nothing (judged by the Claude summary, so after the details merge)."""
    return bool(PROSERVE_OPAQUE.search(j.get("title") or "") and AWS_DELIVERY.search(j.get("summary") or "")
                or admin_by_jd(j) or law_licence(j) or graphic_by_jd(j) or recruit_by_jd(j))


def floor_manager(org: str, j: dict) -> bool:
    title = j.get("title") or ""
    return org == "Amazon" and bool(FLOOR_MANAGER.search(title) or SITE_OPS_MANAGER.search(title))


# store staff (the user's rule of 2026-12-28, "SA-Genius Admin", "TR - Specialist"): every Apple Retail
# store role, Apple's advisors in partner stores, and store clerks anywhere
STORE_STAFF = re.compile(r"(?i)\bstore advisor\b|\bstore associate\b|\bretail (?:lead )?associate\b|\bcashier\b|"
                         r"\bretail customer advisor\b|\bturbotax store\b|"
                         r"店员|营业员")  # not 导购 (e-commerce shopping-guide products) or Google's "Sales Associate"


APPLE_CHANNEL = re.compile(r"(?i)\bcommunity specialist\b")  # Apple's in-store staff at partner retailers
# Chase's bank-branch staff (JPMorgan Chase, added 2026-12-31): the branch counterpart of store staff - associate,
# relationship and private client bankers, tellers, branch managers and branch operations leads, part-time branch
# roles and branch hiring events. Wealth advisors, home-lending advisors and commercial / business bankers stay.
CHASE_BRANCH = re.compile(r"(?i)^(?:part[\s-]*time\b.*)?(?:(?:senior\s+)?associate\s+(?:relationship\s+)?banker|relationship banker|"
                          r"private client banker|tellers?|branch\s+(?:manager|operations\s+lead)|lead\s+teller)\b|"
                          r"\bhiring event\b|\bpart[\s-]*time\b.*\b(?:banker|teller|branch)\b|"
                          # audit of 2027-01-01: "Full Time (40 Hours) Associate Banker", "PT (20 Hours) …", assistant branch
                          # managers, branch operation(s) leads, "Senior Private Client Banker … Branch", "Relationship Banke"
                          r"\bassociate\s+banker\b|\bassistant\s+branch\s+manager\b|\bbranch\s+op(?:eration)?s?\s+lead\b|"
                          r"\bprivate\s+client\s+banker\b|\brelationship\s+banke\b|^\s*PT\s*\(")
# DoorDash's DashMart stores (audit of 2027-01-01): shift leads of its order-fulfilment floor and the site, district
# and kitchen managers over them
DASHMART = re.compile(r"(?i)^(?:(?:assistant\s+)?site|district|kitchen)\s+manager\b|\bshift\s+lead\b")


def store_staff(org: str, j: dict) -> bool:
    title = j.get("title") or ""
    return ((org == "Apple" and ((j.get("unit") or "") == "Apple Retail" or bool(APPLE_CHANNEL.search(title))))
            or (org == "JPMorgan Chase" and bool(CHASE_BRANCH.search(title)))
            or (org == "DoorDash" and "Order Fulfillment" in (j.get("unit") or "") and bool(DASHMART.search(title)))
            or bool(STORE_STAFF.search(title)))
PROGRAM = re.compile(r"(?i)\b(residen(t|cy)|fellows?(hip)?|rotational|trainee)\b|管培")

US_STATES = ("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV "
             "NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY").split()
REGIONS = [
    ("us", r"\bUSA?\b|United States|\bU\.S\.|\b(%s)\b(?!\w)|San Francisco|Seattle|New York|NYC|"
           r"Mountain View|Sunnyvale|Cupertino|Redmond|Bellevue|Boston|Cambridge, MA|Austin|"
           r"Washington|Los Angeles|Chicago|Atlanta|Pittsburgh|Palo Alto|San Diego|San Jose|"
           r"Bay Area|Denver|Boulder|Kirkland|Arlington|Herndon|Reston|"
           r"美国|帕罗奥多|洛杉矶|西雅图|贝尔维尤|尔湾|圣何塞|旧金山|纽约|硅谷|山景城|圣地亚哥|"
           r"奥斯汀|波士顿|芝加哥" % "|".join(US_STATES)),
    ("europe", r"\bUK\b|United Kingdom|England|London|Cambridge, UK|Dublin|Ireland|Zurich|"
               r"Z(ü|u)rich|Switzerland|Paris|France|Germany|Munich|M(ü|u)nchen|Berlin|Amsterdam|"
               r"Netherlands|Spain|Madrid|Barcelona|Italy|Milan|Poland|Warsaw|Krak(ó|o)w|Sweden|"
               r"Stockholm|Denmark|Copenhagen|Belgium|Brussels|Austria|Vienna|Czech|Prague|"
               r"Finland|Helsinki|Norway|Oslo|Portugal|Lisbon|Luxembourg|Romania|Bucharest|"
               r"Greece|Athens|Hungary|Budapest|Edinburgh|Aachen|Gdansk|Iasi|Bulgaria|Sofia|EMEA|"
               r"英国|伦敦|爱尔兰|都柏林|荷兰|阿姆斯特丹|德国|法兰克福|慕尼黑|柏林|法国|巴黎|"
               r"西班牙|马德里|意大利|米兰|波兰|华沙|瑞典|瑞士|苏黎世|比利时|芬兰|挪威|丹麦|葡萄牙"),
    ("china", r"China|Beijing|Shanghai|Shenzhen|Hangzhou|Guangzhou|Hong Kong|Taiwan|Taipei|"
              r"Hsinchu|Macau|"
              r"(?<!发展)中国|北京|上海|深圳|杭州|广州|成都|西安|重庆|武汉|珠海|南京|济南|郑州|青岛|沈阳|合肥|宜春|"
              r"长沙|厦门|福州|昆明|南昌|贵阳|天津|石家庄|大同|长春|太原|南宁|苏州|丽水|兰州|"
              r"呼和浩特|三亚|哈尔滨|临沂|乌兰察布|乌鲁木齐|澄迈|泉州|鄂尔多斯|无锡|宁波|东莞|"
              r"佛山|大连|香港|澳门|台北"),
    ("apac", r"Singapore|Japan|Tokyo|Osaka|Korea|Seoul|India|Bengaluru|Bangalore|Hyderabad|Pune|"
             r"Chennai|Mumbai|Gurgaon|Gurugram|Delhi|Noida|Australia|Sydney|Melbourne|"
             r"New Zealand|Auckland|Indonesia|Jakarta|Malaysia|Kuala Lumpur|Philippines|Manila|"
             r"Vietnam|Ho Chi Minh|Hanoi|Thailand|Bangkok|Taguig|Makati|APAC|"
             r"新加坡|日本|东京|大阪|韩国|首尔|马来西亚|吉隆坡|印度|雅加达|泰国|曼谷|越南|胡志明|"
             r"菲律宾|马尼拉|澳大利亚|悉尼|墨尔本|新西兰"),
]
REGIONS = [(name, re.compile(rx)) for name, rx in REGIONS]

# Postings based only in India are left out (user's rule, 2026-12-23); one open in India and
# elsewhere stays. Amazon writes India as "IND" ("Andhra Pradesh, IND").
INDIA = re.compile(r"(?i)\bIndia\b|\bIND\b|Bengaluru|Bangalore|Hyderabad|\bPune\b|Chennai|Mumbai|"
                   r"Gurgaon|Gurugram|\bDelhi\b|Noida|Kolkata|Ahmedabad|Kochi|Thiruvananthapuram|"
                   r"Coimbatore|Jaipur|Chandigarh|Indore|Mysuru|Mysore|Karnataka|Telangana|Shimla|Himachal|"
                   r"Maharashtra|Tamil Nadu|Haryana|Kerala|Andhra Pradesh|Uttar Pradesh|"
                   r"印度|班加罗尔|海得拉巴|孟买|新德里")
PLACES = re.compile(r"\s*(?:;|\||/|\n| or | and |、)\s*")


def india_only(location: str) -> bool:
    """Every place named is in India ("Bengaluru; Hyderabad", "Remote; India"); a bare "Remote"
    names no place."""
    parts = [p for p in PLACES.split(location or "")
             if p.strip() and not re.fullmatch(r"(?i)\s*remote\s*", p)]
    return bool(parts) and all(INDIA.search(p) for p in parts)


# Nor postings based only in Myanmar (user's rule of 2026-12-31: 「不要缅甸的岗位」; both tabs, like india_only)
MYANMAR = re.compile(r"(?i)\bMyanmar\b|\bBurma\b|\bMMR\b|Yangon|Rangoon|Nay ?Pyi ?Taw|Naypyidaw|Mandalay|Sittwe|Lashio|"
                     r"Myitkyina|Taunggyi|Mawlamyine|Pathein|Kachin|Rakhine|Shan State|Kayin State|Chin State|Mon State|"
                     r"Sagaing|Ayeyarwady|Tanintharyi|缅甸|仰光|内比都|曼德勒")


def myanmar_only(location: str) -> bool:
    """Every place named is in Myanmar; one also open elsewhere stays."""
    parts = [p for p in PLACES.split(location or "")
             if p.strip() and not re.fullmatch(r"(?i)\s*remote\s*", p)]
    return bool(parts) and all(MYANMAR.search(p) for p in parts)


# Nor postings based only in these countries (user's rules of 2026-12-28; Private Sector only): Brazil,
# Mexico, Malaysia, Poland, Romania, Indonesia, Thailand, Egypt, the Philippines, Israel, Vietnam,
# Kazakhstan, South Africa.
SKIP_COUNTRIES = re.compile(
    r"(?i)\bBrazil\b|\bBrasil\b|\bBRA\b|S[aã]o Paulo|Rio de Janeiro|Belo Horizonte|Curitiba|Porto Alegre|"
    r"Campinas|Recife|Bras[ií]lia|Florian[oó]polis|Cajamar|Extrema|"
    r"(?<!New )\bM[eé]xico\b|\bMEX\b|Guadalajara|Monterrey|Quer[eé]taro|Tijuana|Puebla|Le[oó]n, Gu|CDMX|"
    r"\bMalaysia\b|\bMYS\b|-MY\b|Kuala Lumpur|Klang|Kulai|Penang|Pulau Pinang|Johor|Cyberjaya|Petaling Jaya|"
    r"Selangor|Shah Alam|Puchong|巴西|圣保罗|墨西哥|马来西亚|吉隆坡|"
    r"\bPoland\b|\bPolska\b|\bPOL\b|Warsaw|Warszawa|Krak[oó]w|Wroc[lł]aw|Gda[nń]sk|Pozna[nń]|[ŁL][oó]d[zź]|Katowice|波兰|华沙|"
    r"\bRomania\b|\bROU\b|Bucharest|Bucure[sș]ti|Ia[sș]i\b|Cluj|Timi[sș]oara|Bra[sș]ov|罗马尼亚|布加勒斯特|"
    r"\bIndonesia\b|\bIDN\b|Jakarta|Surabaya|Bandung|\bBali\b|Batam|印度尼西亚|印尼|雅加达|"
    r"\bThailand\b|\bTHA\b|Bangkok|Chiang Mai|Phuket|泰国|曼谷|"
    r"\bEgypt\b|\bEGY\b|Cairo|Alexandria, Egypt|\bGiza\b|埃及|开罗|"
    r"\bPhilippines\b|\bPHL\b|Manila|Taguig|Makati|\bCebu\b|Pasig|Quezon|菲律宾|马尼拉|"
    r"\bIsrael\b|\bISR\b|Tel Aviv|Haifa|Jerusalem|Herzliya|Petah Tikva|Ra.?anana|以色列|特拉维夫|"
    r"\bViet ?Nam\b|\bVNM\b|Hanoi|Ha Noi|Ho Chi Minh|Saigon|Da Nang|越南|河内|胡志明|"
    r"\bKazakhstan\b|\bKAZ\b|Almaty|Astana|哈萨克斯坦|阿拉木图|"
    r"South Africa|\bZAF\b|Johannesburg|Cape Town|Durban|Pretoria|南非|约翰内斯堡|开普敦")


def only_in_skipped_countries(location: str) -> bool:
    """Every place named is in one of SKIP_COUNTRIES; one also open elsewhere stays."""
    parts = [p for p in PLACES.split(location or "")
             if p.strip() and not re.fullmatch(r"(?i)\s*remote\s*", p)]
    return bool(parts) and all(SKIP_COUNTRIES.search(p) for p in parts)


# Nor postings based only in mainland China that are not AI roles (user's rule of 2026-12-31: 「去掉所有base中国大陆的
# 非ai岗位」): AI is named in the title or team (AI / ZH_AI / ORG_AI, the test big tech used until 2026-12-27).
# Hong Kong, Macau and Taiwan are not mainland; a posting also open elsewhere stays.
MAINLAND = re.compile(dict(REGIONS)["china"].pattern + r"|\bCHN\b|Ningbo|Suzhou|Chengdu|Wuhan|Xi'?an\b|Nanjing|"
                      r"Tianjin|Chongqing|Xiamen|Dalian|Qingdao|Shenyang|Changsha|Hefei|Zhuhai|Dongguan|Foshan|"
                      r"Wuxi|Kunming|Fuzhou|Jinan|Zhengzhou|Harbin|Taiyuan|Changchun|Nanning|Guiyang|Haikou|Sanya")
NOT_MAINLAND = re.compile(r"(?i)Hong Kong|\bHKG?\b|Taiwan|\bTWN\b|Taipei|Taoyuan|Hsinchu|Taichung|Kaohsiung|Macau|"
                          r"香港|澳门|台北|台湾|新竹")


def mainland_only(location: str) -> bool:
    """Every place named is in mainland China ("北京; 上海", "Shanghai, CHN; CHN")."""
    parts = [p for p in PLACES.split(location or "")
             if p.strip() and not re.fullmatch(r"(?i)\s*remote\s*", p)]
    return bool(parts) and all(MAINLAND.search(p) and not NOT_MAINLAND.search(p) for p in parts)


# In Chinese titles more words name AI (audit of 2027-01-01: 「Agent产品经理」, 「模型运营」, 「智能客服」, HiAgent, 「具身系统」,
# 火山方舟 and 「ai 创作工具」 had gone as non-AI): agents, models (not a game's 3D / scene / character models or 模型师),
# 智能 (not smart cockpits, hardware or homes), data annotation. Only for Chinese titles: an English "Agent" may be a
# customer-service or customs agent.
ZH_AI_MORE = re.compile(r"(?i:(?<![a-z])(?:hi|data|voice|ad|cyber)?agents?(?![a-z]))|(?<![A-Za-z])(?i:ai)(?![A-Za-z])|"
                        r"(?<!3D)(?<!3D )(?<!场景)(?<!角色)(?<!枪械)(?<!游戏)模型(?!师|设计师)|"
                        r"智能(?!座舱|硬件|家居|制造|汽车|终端|穿戴|门锁|电视)|具身|火山方舟|数据标注|模型标注")


def names_ai(org: str, j: dict) -> bool:
    text = j["title"] + "\n" + (j.get("unit") or "")
    return bool(AI.search(text) or ZH_AI.search(text) or (org in ORG_AI and ORG_AI[org].search(text))
                or (is_zh(j["title"]) and ZH_AI_MORE.search(text)))


def is_zh(title: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", title))


def role(title: str) -> str:
    """The role in a Chinese title, without the team names around it:
    "微信搜索-AI Infra 工程师-大模型推理方向" -> "AI Infra 工程师". Other titles are returned as is."""
    if not is_zh(title):
        return title
    return next((p for p in ZH_DASH.split(title) if ZH_ROLE.search(p)), title)


def bare(text: str) -> str:
    """Without the parenthetical: "AI研发工程师（客服业务架构方向）" -> "AI研发工程师"."""
    return re.sub(r"[（(][^（()）]*[）)]", "", text).strip() or text


def is_ai(org: str, j: dict) -> bool:
    if org not in AI_ONLY:
        return True
    text = j["title"] + "\n" + (j.get("unit") or "")
    return bool(AI.search(text) or ZH_AI.search(text) or (org in ORG_AI and ORG_AI[org].search(text)))


def as_engineer(title: str) -> str:
    """"Member of Technical Staff, Training" -> "Training engineer": a technical-staff title is
    judged by its specialty (is_swe, track). A bare one stays as it is (engineering); one naming
    its own engineering role is judged by that ("MTS - Data Platform Engineer, Frontier AI")."""
    rest = MTS.sub("", title, 1).strip(" ,-–:|()")
    if not rest or rest == title.strip(" ,-–:|()"):
        return title
    return rest if ENGINEER.search(rest) else rest + " engineer"


ZH_RD_ENG = re.compile(r"算法|推理|算子|异构计算|(?i:infra)|规控|(?i:agent)\s*负责人|技术\s*(?i:leader)")
# customer-facing titles that also say ML / algorithm engineer stay (checked before ML_ENGINEER)
CUSTOMER_FIRST = re.compile(r"(?i)forward[- ]deployed|\bFDE\b|solutions?\s+(?:engineer|architect)|delivery consultant|\bproserve\b")
# applied-AI engineers in a customer-facing unit stay (user's answer of 2027-01-02 「1不删」): OpenAI's Go To Market ·
# Technical Success and OpenAI for Gov, Anthropic's Applied AI, Mistral's Solutions, Cognition's Customer Engineering,
# Baseten's Forward Deployed Engineering. Product teams' applied-AI engineers (Apple, Microsoft, Ramp …) still go.
APPLIED_AI_ENG = re.compile(r"(?i)\bapplied\s+AI\s+engineer")
CUSTOMER_UNIT = re.compile(r"(?i)go to market|\bGTM\b|technical success|OpenAI for Gov|^applied ai$|^solutions\b|"
                           r"customer engineering|forward[- ]deployed|field engineering|professional services")


def is_swe(title: str, unit: str = "") -> bool:
    if is_zh(title):
        r = role(title)
        if re.search(ZH_SOLUTIONS, title):
            return False  # customer-facing: "大模型算法交付工程师", "AI前线部署工程师" (audit of 2027-01-01)
        if ZH_ML_ENGINEER.search(r):
            return True  # 算法工程师 / 算法专家 / 算法研究员 (before the other roles: 研究员 is one)
        if ZH_OTHER_ROLE.search(bare(r)):
            return False  # "客户端产品经理", "AI应用交付架构师"
        # ByteDance's R&D categories 算法 / 机器学习, and R&D titles about inference, operators, heterogeneous compute,
        # infra or algorithms (audit of 2027-01-01: 「大模型推理引擎专家」, 「资深大模型算法（LLM方向）」, 「Agent算法负责人」)
        if re.search(r"(研发|R&D) · (算法|机器学习|Algorithm|Machine Learning)$", unit) or \
                (re.match(r"(研发|R&D)$", unit) and ZH_RD_ENG.search(r)):
            return True
        sw = re.sub(r"运维", "", r) if KEPT_FUNCTIONS.search(r) else r  # 数据中心运维: facility operations
        return bool(ZH_SOFTWARE.search(sw) or SWE_UNIT.search(unit) or ZH_ENGINEER.search(r))
    title = as_engineer(title)
    # Goldman's corporate levels ("Software Engineer - FCO Technology Team - Analyst") name no other role
    leveled = re.sub(r"(?i)\s+-\s+(?:analyst|associate|vice president|vp)\b", " ", title)
    leveled = re.sub(r"(?i)behaviou?r policy|policy fabric|policy ML", " ", leveled)
    title = re.sub(r"(?i)G&A Solutions Engineering", "G&A", title)
    if OTHER_ROLE.search(leveled) and not re.search(r"(?i)(engineering|software) manager", leveled):
        return False  # "Software Engineer (AI Solutions Product Manager)"
    if SOFTWARE.search(title) or SWE_UNIT.search(unit):
        return True
    if CUSTOMER_FIRST.search(title) or APPLIED_AI_ENG.search(title) and CUSTOMER_UNIT.search(unit):
        return False  # "Forward Deployed Machine Learning Engineer", "ML & AI Technical Solutions Engineer" (audit of 2027-01-01)
    if ML_ENGINEER.search(title) and not re.search(r"(?i)\bresearch engineer", title):
        return True
    return bool(ENGINEER.search(title)) and not SOLUTIONS_ENG.search(title)


# a customer-facing role that serves an industry ("Account Manager - Manufacturing", "制造行业大客户销售经理"):
# the industry named is not hardware work
SELLS_TO = re.compile(r"(?i)\b(sales|account (manager|executive|exec)|business (development|dev)|pre-?sales|"
                      r"solutions? (architect|manager)|customer solutions|partner sales|marketing|industry specialists?)\b|"
                      r"销售|营销|市场|客户|商务|解决方案")
INDUSTRY = re.compile(r"(?i)\bmanufacturing\b|制造")


def is_support(j: dict) -> bool:
    t, unit = j["title"], j.get("unit") or ""
    # ML and research roles stay when they work on a support domain ("Applied Scientist, Supply Chain")
    ml = re.search(r"(?i)\b(scientists?|researchers?|(machine learning|ML|AI|algorithm|research) "
                   r"engineers?)\b", t)
    if KEPT_FUNCTIONS.search(t):  # judge the rest of the title: "Accountant, Supply Chain" still goes
        t = TRADES.sub("", KEPT_FUNCTIONS.sub("", t))
    hw = t if not SELLS_TO.search(t) else INDUSTRY.sub("", t)
    return bool(SUPPORT.search(t) and not ml or HARDWARE.search(hw) or SUPPORT_UNIT.match(unit)
                or ZH_SUPPORT_UNIT.search(unit)
                or is_zh(t) and (ZH_SUPPORT.search(t) or ZH_HARDWARE.search(hw)))


def track(title: str) -> str:
    if not is_zh(title):
        title = as_engineer(title)
        return next((name for name, en, _ in TRACKS if en.search(title)), "other")
    r = role(title)  # the role itself decides; "方向" in parentheses only if it names none
    for text in (bare(r), r):
        name = next((name for name, _, both in TRACKS if both.search(text)), None)
        if name:
            return name
    return "other"


# Hard PhD requirement, read from the Chinese `degree` text that aijobs/details.py extracts from the
# JD ("…博士（必需）；…硕士（优先）"). A clause counts when it names a doctorate, is not marked as
# preferred, and offers no alternative (a Master's / Bachelor's, or equivalent experience).
PHD_ALT = re.compile(r"硕士|学士|本科|大专|研究生|其他学位|或相当|或.{0,24}经验|"
                     r"同等[^，；]{0,20}(经验|学历|教育|资历)")
PHD_SOFT = re.compile(r"优先|优选|优势|加分|更佳|为佳|理想|欢迎|未明确|方向性|非必需|不要求|(?i:preferred)")
NOT_PHD = re.compile(r"法学博士|法律博士|医学博士|\bJ\.?D\.?\b|\bM\.?D\.?\b")  # 博士后 counts since 2026-12-28 (user's rule)


def _clauses(degree: str) -> list:
    out = []
    for c in re.split(r"[；;]", degree or ""):
        c = c.strip()
        if out and re.match(r"(或|另)", c):
            out[-1] += "；" + c  # "博士；或硕士加 4 年经验" is one requirement
        elif c:
            out.append(c)
    return out


# another clause that opens the post to a lower degree: "博士且 1 年；硕士且 5 年；学士且 7 年", "硕士加 5 年可视为等同"
LOWER_PATH = re.compile(r"(硕士|学士|本科).{0,40}(\d\s*年|等同|等效|替代|代替|视为|亦可|也可)")
# Amazon's boilerplate "minimum education" line ("最低学历：学士或同等经验", "（最低要求）") is no alternative to a PhD
BOILERPLATE = re.compile(r"最低学历|最低要求|(?i:logistics)")


# a PhD asked only of some roles of a pool or call ("研究岗位需博士学位或在读博士", IIASA's talent pool)
SOME_ROLES = re.compile(r"^(?:申请)?[^，,（(；;]{0,8}(?:岗位|职位|角色)者?(?:需|须|要求|应)|部分(?:岗位|职位)|某些(?:岗位|职位)")


def phd_required(degree: str) -> bool:
    """True when the JD requires a PhD (or being a PhD student) with no alternative."""
    clauses = _clauses(degree)
    if any(LOWER_PATH.search(c) and not PHD_SOFT.search(c) and not BOILERPLATE.search(c) for c in clauses):
        return False
    others = lambda c: any("博士" not in o and re.search(r"学位|学历|经验", o) for o in clauses if o is not c)
    return any("博士" in NOT_PHD.sub("", c) and not PHD_SOFT.search(c)
               and not PHD_ALT.search(BOILERPLATE.split(c)[0])
               and not (SOME_ROLES.search(c) and others(c)) for c in clauses)


# The JD says plainly that the company won't sponsor a visa (the user's rule of 2026-12-31, Private Sector only:
# 「base 美国的岗位明确说不sponsor的不要」); run.excluded drops such postings when every place is in the US. Read from the
# description with a regex (no Claude call): at each scrape for boards that list descriptions, and once when details.py
# reads a posting (cached as no_sponsor).
NO_SPONSOR = re.compile(
    r"(?i)\b(?:unable|not\s+able)\s+to\s+(?:offer\s+|provide\s+|support\s+|consider\s+)?(?:\w+\s+){0,3}?sponsor|"
    r"\b(?:cannot|can\s*not|can't|won't|will\s+not|do\s+not|don't|does\s+not|doesn't|are\s+not|is\s+not)\s+"
    r"(?:currently\s+)?(?:be\s+)?(?:able\s+to\s+)?(?:offer|provide|support|sponsor)\w*\s+(?:\w+\s+){0,3}?(?:sponsor\w*|visas?)\b|"
    r"\b(?:cannot|can\s*not|can't|won't|will\s+not|do\s+not|does\s+not)\s+sponsor\b|"
    r"\bno\s+(?:visa\s+|immigration\s+|employment\s+)?sponsorship\b|"
    r"\bwithout\s+(?:the\s+need\s+for\s+|requiring\s+|needing\s+)?(?:current\s+or\s+future\s+|future\s+|any\s+|company\s+)?"
    r"(?:visa\s+|employer\s+|immigration\s+|employment\s+|work\s+)*sponsorship|"
    r"\bsponsorship\s+(?:is|will)\s+not\s+(?:be\s+)?(?:available|offered|provided|possible|considered)|"
    r"\bnot\s+eligible\s+for\s+(?:visa\s+|immigration\s+)?sponsorship|"
    r"\b(?:visa|immigration)\s+sponsorship\s+(?:is\s+)?not\s+(?:available|offered|provided)|"
    r"\b(?:must|should|will)\s+not\s+(?:now\s+or\s+in\s+the\s+future\s+)?(?:require|need)\s+(?:\w+\s+){0,4}?sponsorship")


def no_sponsorship(text: str) -> bool:
    return bool(NO_SPONSOR.search(text or ""))


def regions(location: str) -> list:
    return [name for name, rx in REGIONS if rx.search(location or "")] or ["other"]


# audit of 2027-01-01: talent networks / pipelines / reserves, "Don't See Your Role?", conference application forms,
# interest posts, spontaneous / general applications, "Opportunistic", test and template postings
NOT_A_ROLE_MORE = re.compile(r"(?i)\btalent\s+(?:network|pipeline|reserve|community)\b|\bdon'?t\s+see\s+(?:your|the)\s+(?:role|job)|"
                             r"\bcan'?t\s+find\s+the\s+(?:exact|right)\s+(?:job|role)|\bjob\s+application\s*$|\binterest\s+post\b|"
                             r"\bspontaneous\s+application|\bgeneral\s+applications?\b|^\s*opportunistic\s*$|insert-job|"
                             r"\[\s*title\s+here\s*\]|^\s*template\s*\[|_test\d|\bfull-time opportunities\s*-\s*.*conference\b|"
                             r"\bjob fair\b|\btalk\s*-|^\s*assessment\s*$")


def select(org: str, jobs: list) -> list:
    if org in EARLY_STAGE:
        return []  # very small startups (seed / Series A under $100M; user's rule of 2026-12-31)
    out = []
    for j in jobs:
        kind = j["title"] + " " + j.get("grade", "")
        if not is_ai(org, j) or is_swe(j["title"], j.get("unit") or "") or is_support(j) \
                or INTERN.search(kind) or india_only(j.get("location") or "") or myanmar_only(j.get("location") or "") \
                or only_in_skipped_countries(j.get("location") or "") \
                or mainland_only(j.get("location") or "") and not names_ai(org, j) \
                or NOT_A_ROLE.search(j["title"]) or NOT_A_ROLE_MORE.search(j["title"]) \
                or PHD_TITLE.search(j["title"]) or CLEARANCE.search(j["title"]) or PHARMACIST.search(j["title"]) \
                or MEDICAL.search(j["title"]) or PURE_FIN.search(j["title"]) and not FIN_KEEP.search(j["title"]) \
                or LAW_TITLE.search(j["title"]) or PURE_LEGAL.search(j["title"]) and not LEGAL_KEEP.search(j["title"]) \
                or NAMED.search(j["title"]) or PHYSICAL.search(j["title"]) or DC_TECH.search(j["title"]) \
                or logistics_desk(j["title"]) or DC_OPS.search(j["title"]) or EMERGENCY_OPS.search(j["title"]) \
                or CARRIER_OPS.search(j["title"]) \
                or floor_manager(org, j) or store_staff(org, j) \
                or EHS.search(j["title"]) and not COUNSEL.search(j["title"]):
            # EOIs / talent pools (also for boards without roles()); postdocs; cleared roles; pharmacists; named roles; manual labour; data-centre technicians; Amazon floor / site operations managers; store staff
            continue
        j["track"] = track(j["title"])
        j["kind"] = "program" if PROGRAM.search(kind) else ""
        j["regions"] = regions(j.get("location", ""))
        j.setdefault("salary", "")  # scraper.common.job() has no pay field; see aijobs/boards.py
        out.append(j)
    return out
