// The user's filter rules, shown at the top of each job page in <div id="rules" data-tab="un|ai">:
// that tab's rules plus the shared ones (the user's wish: each page shows only its own). Keep in step with scraper/run.py wanted() / CLOSED_KEEP,
// aijobs/roles.py and aijobs/run.py, and the DEADLINE_TZ of scraper/sources/*.py.
(function () {
  // Each page shows its own sections, then the shared ones. An item is [rule, note]: the rule in a few
  // words, the details in a smaller line under it.
  const YEARS = ["硬性要求 5 年及以上工作经验",
    "按要求最低的学历 / 职级路径算（只有博士能走的路径不算），硕士、学士可抵减年限的按抵减后算；同时要求几种经验的，取其中最高的年限；「优先」「理想」这类不算"];
  const SECTIONS = {
    un: [
      ["岗位类型", [
        ["司机、保安等体力岗", "含木工、杂工、清洁、厨师、水管工、电工、焊工、机修工、园丁、仓库搬运等"],
        ["部分实习", "联合国 DESA（经社部）、UNESCO、UNDP、UNFPA、CTBTO（全面禁核试条约组织）、WRI（世界资源研究所）、GIZ（德国国际合作机构，含法律见习 Referendar 和职业学徒 Ausbildung）、UNFCCC（联合国气候变化框架公约秘书处）、WFP（世界粮食计划署）、IUCN（世界自然保护联盟）、OECD（经合组织）的实习；工作地在北京的实习（含西语 Pasante、法语 Stagiaire 等写法）"],
        ["单纯做人力资源的岗位", "HR 官员 / 助理 / 经理 / 实习（Human Resources、HR）、People and Culture、人才发展与招聘（Talent Development、Recruiter）、薪酬福利、HR 数据分析、员工敬业度项目（如 WIPO Culture and Engagement Fellowship）；同时兼管行政、财务、采购、项目或后勤的综合岗保留"],
        ["单纯做采购的岗位", "标题只写采购（Procurement、Purchasing、Sourcing、Buyer、Contract Officer、Tender、采购 / 招标等），不带行政、财务、人力、物流 / 供应链、项目、运营、法务、审计、赠款、工程等其他职能的；如 Procurement Officer、Procurement Assistant、Intern-Procurement。混合岗（如 Finance, Administration and Procurement Assistant）保留"],
        ["单纯管预算的岗位", "Budget Officer / Associate Budget Officer、Budget Control Associate、以预算监控为职能的财务助理（如 Finance Associate (Budget Monitoring and Reporting)）等；标题同时带项目官员、赠款、数据、能力建设、行政、采购、人力、审计的混合岗保留"],
        ["单纯做办公室杂务的岗位", "Office Assistant、Administrative Assistant / Associate、Team Assistant、Executive / Personal Assistant、Receptionist、General Services、Registry / Mail Clerk、Workplace and Accessibility Assistant、行政支持储备库等；标题同时带财务、预算、采购、项目 / 规划、人力、物流、研究、传播、数据、IT、法务、赠款的混合岗保留，管行政的 Administrative Officer 保留"],
        ["单纯做财务的岗位", "标题只写财务 / 会计 / 资金（Treasury）/ 薪资 / 付款的岗位，如 Finance Assistant / Associate / Officer、Accountant、Accounts Assistant、Financial Reporting、Financial Control 和 Treasury 实习；财务与行政、人力、采购、预算、赠款的组合也去掉（Finance and Administration Officer、Finance Officer (Grants)）。财务作为业务领域的保留：气候 / 生物多样性 / 混合 / 地方融资、金融部门、市场、投资、金融犯罪；带项目 / 规划、风险、审计、数据 / IT / 系统、经济、政策的，以及 Operations Associate 这类运营综合岗保留"],
        ["单纯做日常行政的岗位", "标题写 Administration / Administrative / Admin / 行政 而不带财务 / 会计、项目 / 规划、物流、研究、传播、数据、IT / 系统、法务、赠款的岗位，如 Administration Associate、INTERN - ADMINISTRATION、PSP Assistant (Admin)、HR 行政实习；CRM / 应用系统管理员、Programme Administrator 保留。行政与人力 / 采购 / 预算 / 财务的组合也去掉"],
        ["仓库收货 / 库管岗", "Receiving and Inspection Assistant（到货验收）、Property Management Assistant（财产管理助理）、Warehouse / Stores Assistant、Storekeeper、Inventory Clerk 等"],
        ["需要长期医学训练的临床岗", "护士及护士助理、助产士、医生 / Medical Officer、外科医生、药剂师、牙医、精神科医生、临床心理师、理疗师、放射技师、麻醉师、急救员、医学检验技师、兽医；公共卫生岗（Health Officer、流行病学、营养）和诊所的医务助理（接待、档案）保留"],
        ["只对内部人员开放的", "UNDP 只招 Tier 0 / 1 / 2 的（写了 Tier 3 的保留）；写明只招内部或受影响员工的"],
      ]],
      ["职级", [
        ["联合国 P3、P4、P5、D1、D2 及以上", "含 P6、ASG / USG（如 WFP 助理执行干事）；P2/P3 这类区间保留；IsDB、WEF 自己的 P 级不算；顾问岗把费率写成 P 级的不算（如 UNIDO ISA-P3、International Consultant P4、WFP CST），临时任用（TA）的 P3 仍算"],
        ["UNDP 的 NB-1", "司机、交通支持这类最低一档的本地岗位"],
      ]],
      ["经验与学历", [
        YEARS,
        ["明确要求博士或博士后", "标题是博士后、博士生的；职位描述写明博士为必需、没有硕士 / 学士或同等经验替代的（法律博士 JD、医学博士 MD 不算博士）"],
      ]],
      ["语言", [
        ["必需英语、中文、德语以外的语言（法语也算）",
          "只写「当地语言」的也算，除非工作地说中文或德语；「另一种联合国正式语言」这类可用中文满足的保留；口译要「其他两种或以上联合国正式语言」的去掉"],
        ["职位描述不是用英语、中文或德语写的", "西语、法语、葡语等发布的岗位通常要求会这种语言；职位描述用两种语言写的，以主要语言为准；双语标题（如「Gerente de Proyecto / Project Manager」）先读职位描述再定；还没读到职位描述时，标题是西语、法语、葡语、意大利语等的也去掉（德语标题保留）"],
        ["标题写明要其他语言的", "如「(Japanese Speaking)」「Bilingual Spanish」；几种语言任选一种且含英语、中文或德语的保留"],
      ]],
      ["国籍", [
        ["限制国籍（中国籍除外）",
          "国家干事（NO-A～D）、NPSA、国家顾问（National … Consultant、Local Consultant）、写明只招某国公民的、非中国资助的 JPO、职位描述写明限国籍的；工作地在中国的本国岗位保留，「须非派驻国国籍」、持工作许可也可申请的保留"],
      ]],
      ["地点", [
        ["只在印度工作的", "同时列了印度以外地点的保留"],
        ["只在缅甸工作的", "同时列了缅甸以外地点的保留"],
      ]],
    ],
    ai: [
      ["岗位类型", [
        ["工程师岗", "所有工程师 / 架构师 / 开发岗：软件、机器学习 / 算法、研究工程师、应用 AI 工程师、数据工程师、工程经理、只写「Member of Technical Staff」的；中文的研发、算法工程师、算法专家、算法研究员。面向客户的保留：解决方案工程师 / 架构师、FDE、面向客户部门的应用 AI 工程师（Applied AI Engineer：OpenAI Go To Market、Anthropic Applied AI、Mistral Solutions、Cognition 客户工程、Baseten FDE 团队）、AWS 专业服务（ProServe）架构师和顾问、客户技术经理、法律工程师（Legal Engineer）、产品营销工程师；工程项目经理（Engineering Project / Program Manager）也保留"],
        ["职能支持岗", "财务、会计、税务、审计、HR（含 Amazon 员工 HR 热线顾问 MHLS Advisor）、招聘、薪酬福利、培训发展、员工关系、采购、行政 / 助理、前台、IT 支持 / 运维、办公场地与房地产（含 Amazon Global Realty 的资产经理等）、职场健康安全（EHS / WHS / HSE，如 EHS Specialist、Health & Safety Manager、德语 Arbeitssicherheit；做这方面的律师保留）、施工、电工、技术员、法务助理、法务运营、企业发展 / 交易等，以及 Finance / People / Workplace / IT 部门的岗位。科学家、研究员做这些领域的保留；数据中心、供应链 / 物流、投资者关系保留（但其中的采购、财务岗不保留；数据中心现场技术员、体力岗见下）"],
        ["硬件岗", "芯片、硬件、固件、电路、光学、机械、电气、热设计、制造、封装、验证等，以及 Hardware 部门的岗位；面向制造业客户的销售、解决方案、市场岗保留"],
        ["技术型研究岗", "研究员 / 科学家岗里核心工作偏技术的：设计算法，训练、后训练或改进模型（含强化学习、多模态 / 图像 / 语音生成模型），搭训练、推理、评测系统，机器人与控制，用代码建的优化 / 预测模型，安全漏洞挖掘与检测，实验室或计算型的自然科学研究（如 OpenAI、DeepMind、Anthropic 的对齐 / 安全研究员也在内）。按职位描述的核心职能判断，不看标题；政策研究、社科 / 经济影响研究、用户 / 市场 / 行业研究、预测与战略、评测与基准设计、研究运营等 general research 保留"],
        ["中国大陆的非 AI 岗位", "工作地点只在中国大陆、标题或团队里没有 AI 的岗位（AI、大模型、算法、机器学习、多模态、智能体、豆包、Seed 等算 AI）；香港、澳门、台湾不算大陆，同时开放其他地点的保留"],
        ["按小时计薪的岗位", "薪资写的是时薪的（如「$18.65–$25.96/小时」「17.32 欧元/小时」，多为 Amazon 的一线和小时工岗位）；先写年薪、括号里另注时薪的保留"],
        ["无薪岗位", "职位描述写明无薪 / 无报酬的岗位（志愿者岗位等；有津贴 stipend 的不算无薪），以及标题写明 Unpaid、(Volunteer)、Volunteer Mentor 之类的；管理志愿者的带薪岗位（Volunteer Coordinator 等）保留"],
        ["药剂师和需要医学训练 / 执照的岗位", "Pharmacist（含 Pharmacist in Charge）、药房经理、持证药房技术员（Certified Pharm Tech）、护士 / 执业护士（Nurse Practitioner）、医生（Physician、Psychiatrist、Medical Director、Medical Fellow）、心理治疗师（Therapist）、Amazon 现场急救员（Onsite Medical Representative）；Healthcare Advocate、患者服务、医疗编码、临床试验运营保留"],
        ["需要律师执照的岗位", "法务顾问 / 律师（Counsel、Attorney、Lawyer、Solicitor），以及职位描述写明必须持律师执业资格的（如持证的 Legal Engineer、eDiscovery Lead）；律师资格只是「优先」的保留，管理外部律所的（Outside Counsel Management）保留"],
        ["单纯做法务的岗位", "合同管理（Contracts Manager / Administrator / Specialist）、法务分析师、法务项目经理、法务见习（Legal Trainee / Rechtsreferendar）、法务负责人（Head of Legal）、eDiscovery、IP Rights Manager；Legal Engineer、法律数据岗、法律 AI 产品经理、投标 / 提案、合规岗保留"],
        ["单纯做平面 / 品牌 / 动效设计的岗位", "按职位描述判断：品牌设计师、视觉设计师、动效设计师、美术指导（Art Director）、技术插画、图形制作（Graphics Producer）、做营销视觉的 Designer、中文的品牌视觉 / 视觉设计（做营销物料的）；做产品界面 / 交互 / 设计系统的视觉和动效设计、产品 / UX / UI 设计师、网页设计师、内容设计师保留。剪辑师、视频编辑和视频制作此前已去掉"],
        ["单纯做财务的岗位", "财务分析师（Financial Analyst、Finance Analyst）、财务经理 / 专员、产品 / 销售 / 制片财务、FP&A、Amazon 财务轮岗项目；财务与战略（Finance & Strategy）、结构化融资、消费金融 / 商户融资产品、面向金融业客户的销售和解决方案岗、定价、风控、法务、实施财务软件的顾问保留"],
        ["超小创业公司", "最新一轮经公告或新闻确认仍是种子轮或 A 轮、且金额不到 1 亿美元的公司：Adaption Labs（种子轮 $50M（2026-02））、Dream Labs（种子轮 $90M（2026-10））、Edison Scientific（种子轮 $70M（2025-12））、Elorian（种子轮 $55M（2026-04））、Fundamental Research Labs（A 轮 $33M（2025-08））、Inception Labs（种子轮 $50M（2025-11））、Inherent（种子轮 $50M（2026-05））、Physical Superintelligence（种子轮 $58M（2026-09））、Poetiq（种子轮 $45.8M（2026-01））、Radical Numerics（种子轮 $50M（2026-06））、Subquadratic（种子轮 $29M（2026-05））、Veeda AI（种子轮约 $90M（2026-08））、Taste Labs（种子轮 $18.5M（2026-06））、Typesafe（种子轮 $40M（2026-09））、Gray Swan AI（A 轮 $40M（2026-05））、Peec AI（A 轮 $21M（2025-11））、Aaru（A 轮 $50–80M（2025-12））、Tessera Labs（A 轮 $60M（2026-05））、LatchBio（A 轮 $28M（2022-06））、Retell AI（种子轮 $4.6M（2024-08））。上亿美元的超大种子轮 / A 轮（如 Thinking Machines、AMI Labs、Humans&、Hark）、轮次或是否完成未确认的（如 AfterQuery、OpenArt、Cartesia）和自筹资金的（Midjourney、Surge AI）保留（2026-12-31 查）"],
        ["不分行业的通用销售", "标题是 Account Executive、SDR / BDR、Sales Representative / Manager / Director、Head of Sales、Commercial / SMB / Mid-Market / Enterprise Account Manager、销售，只写客户规模（Enterprise、Mid-Market、SMB、Commercial、Strategic、Startups、Digital Natives）、地区或语言的；标题、团队或职位描述写明行业的（医疗、金融服务、公共部门、制造、能源、媒体娱乐、游戏、零售品类、律所 / 法律、Tech 行业等）保留，Harvey、Legora、Rogo、Forus 这类只做一个行业的公司的销售保留，专做一种技术的销售专家（GenAI、安全、数据、加密货币）和售前、销售运营、赋能、合作伙伴、客户成功岗保留"],
        ["单纯做招聘的岗位", "按职位描述判断：主要工作是寻找、联络、面试和招聘候选人的（Recruiter、Sourcer、Talent Acquisition / Specialist / Associate、Candidate Engagement、高招专家、猎头），含标题不写招聘但职位描述是招聘的；带团队并招自己团队成员的经理、给平台招募商家 / 达人 / 创作者 / 合作伙伴 / 专家的业务岗、做招聘系统或产品的保留"],
        ["物流 / 供应链的非经理岗", "按职位描述判断：管备件库房、收发货、库存、运输和配送异常、跟进第三方物流（3PL）、货场调车，以及做物流网络优化、S&OP、需求 / 库存计划的专员、助理、协调员、分析师、计划员（如 Apple 的 Logistics Services Specialist 和 Supply Demand Planner、Amazon 的 Last Mile Coordinator、Returns Coordinator、Network Optimization Analyst、Last Mile S&OP Specialist、数据中心 Logistics Specialist、Transportation Specialist / Associate、TikTok 履约中心运营岗）；物流 / 供应链经理、项目经理、工程师、科学家，以及物流合作伙伴拓展、商务、培训、监管事务和系统配置岗保留，算力 / 数据中心容量规划保留"],
        ["承运商和运输执行经理", "按职位描述判断：管承运商日常表现和合规（如 3PL Carrier Execution Manager、Carrier Manager、Carrier Compliance）、干线 / 中程调度、配送站和配送合作伙伴（DSP）、区域车队、站点运输团队，以及物流 / 订单履约运营的经理；物流项目经理、产品经理、S&OP 和产能规划、供应商 / 合作伙伴 / 结算 / 系统方案经理保留，Apple 的无线运营商（Carrier）客户经理也保留"],
        ["数据中心运营班组经理和现场工程师", "按职位描述判断：管数据中心现场运营、设施、上架交付和技术员班组的经理（白班、夜班、小夜班都算，如 Overnight Data Center Operations Manager、Data Center Operations Manager - Swing Shift、Data Center Manager、Infrastructure Delivery Manager、Facility Manager），以及现场装修服务器的 Data Center Operations Field Engineer；数据中心的项目 / 项目群经理、建设、安保、选址、预测、容量和社区关系岗保留"],
        ["应急响应岗", "电商和信任安全的紧急事件响应岗（如 TikTok Shop - Emergency Response Management Operations Manager、Trust & Safety 的 Emergency Response Specialist）；危机管理和网络安全事件响应岗保留"],
        ["内部行政支持岗", "按职位描述判断：主要工作是行政支持、办公室日常运营、给高管管日程和差旅的（如 CPI 的 Senior Associate, Global Operations、Executive Business Partner、Office Coordinator、Business / Site Administrator、工作室协调员、部门助理），以及招聘入职行政（Staffing Admin、Onboarding Coordinator）、差旅报销专员；Strategy & Operations、活动 / 制片协调、研究运营保留"],
        ["点名不要的岗位", "Shipping Specialist（发货专员）、Shipping and Freight Coordinator（发货与货运协调员）、Shipping & Receiving（收发货岗，如 Anduril）、HelpLine（Apple IS&T 内部 IT 热线，如 HelpLine Supervisor）、光纤网络建设岗（Fiber Deployment、Global Connectivity Infrastructure 等）、报关清关专员（Customs Brokerage Specialist、Customs Specialist）、受限方筛查专员（Amazon 的 Sanctions Risk Specialist / Risk Specialist - Chinese, Denied Party Screening）、Amazon 仓库的防损安保专员（Security and Loss Prevention Specialist / Expert，德语 Spezialist Sicherheit und Verlustprävention；防损经理保留）、Amazon 仓库 / 配送站的现场主管和站点运营经理（Area Manager、Shift Manager、带班主管 Operations Supervisor / 德语 Gruppenleiter Logistik、Operations Manager 及 Sr. / Transportation / MBA Pathways 运营经理、德语 Betriebsleiter，含 AMXL、Graduate 岗、德语 Schichtleiter / Bereichsleiter / Abteilungsleiter:in in der Logistik、运输场站、ICQA、生鲜、航空货站、药房仓；JD 都是带一个班次的小时工、管安全质量出勤和产量。维修 RME、数据中心、调试、建设 DCCM、物理安保、NOC、运量计划，以及营销、销售、贸易合规等运营经理，工作内容不同的保留）、Amazon 运营现场工程的工程项目经理（Engineering Program Manager, NA Field Engineering 等）、AWS 迁移方向的 Delivery Consultant（Delivery Consultant - Migration(s)）、Amazon Connect 的 Applied AI Solutions Architect、Apple 基础模型（AFM）和 Personal Intelligence & Experiences 团队的 AIML Resident（其他 AIML Resident 保留）、Amazon 图书风控的季节性协调员（Risk Management Coordinator Seasonal, Books Risk Management）、AWS ProServe 的全部交付顾问（Delivery Consultant：迁移、应用现代化、存储、AI/ML、安全、DevOps、数据、应用开发、Connect and Lex 等，含 Associate；标题只写 Professional Services II - AMZ… 而 JD 是给客户实施 AWS 方案的也算）和 ProServe 的 AI/ML 顾问（Engagement Manager、Practice Manager、ProServe 销售和 Ripple 的财资系统实施顾问保留）、以写作 / 编辑为主的岗位（刊物编辑、Technical Writer、Content Writer / Editor、Copywriter、Writer；UX Content Designer、内容策略、音乐编辑、抖音编辑等保留）、动手拍剪视频的岗位（Social Video Producer、Videographer、Video Editor、YouTube Producer & Editor、剪辑师；管制作 / 活动 / 设计团队的 Producer 保留）、Amazon 德国的 Graduate / Junior Logistik Manager 和 Bereichsleitung / Logistikleitung（带一个班次最多 100 名员工，同仓库现场主管）、抖音生活服务的本地商户销售（CM、游玩小组负责人、大客户销售等）、字节 CQC 的版权治理岗（版权数据支持等）"],
        ["体力岗", "仓库 / 配送中心现场岗（Warehouse Associate、Fulfillment Associate、Process Assistant）、叉车、物料搬运、Logistics Technician、咖啡师、厨师、保洁、水管工、木工、电工、焊工、机加工 / 生产操作工、设备维修技工（Mechatronics Tech、Mech & Robotics Tech、德语 Instandhaltungstechniker 等）、司机、数据中心物料岗（Data Center Material Associate）"],
        ["数据中心现场技术员", "在机房现场装机、修服务器、布网线、维护电力 / 制冷设备的技术员（Data Center Technician、DCO Tech、Installation Technician、Controls / Facilities Technician 等，含夜班、学员岗和招聘会），以及 Apple 的机房设施监控值班员（Critical Facilities Operations Center Operator）；数据中心经理、工程师、培训师、项目经理和字节的 IDC 专家岗保留"],
        ["门店店员", "Apple 零售店的全部门店岗位（如 SA-Genius Admin、TR - Specialist、Technical Specialist、门店经理），Apple 派驻合作门店的 Store Advisor 和 Community Specialist（渠道零售），Amazon 门店的 Retail Lead Associate，JPMorgan Chase 支行的柜台与网点岗（Associate / Relationship / Private Client Banker、Teller、Branch Manager、Branch Operations Lead、兼职网点岗和支行招聘会，含 Assistant Branch Manager 和全职 / 兼职 Associate Banker；财富顾问、房贷顾问、商业银行家保留），DoorDash 自营便利仓 DashMart 的 Shift Lead、站点 / 区域 / 厨房经理，以及各家的店员、收银员"],
        ["实习", "含学生岗、Co-op、学徒，以及德语 Praktikum、Werkstudent、Ausbildung、Duales Studium，法语 Stagiaire、Alternance，西语 Pasante 等；Fellowship、Residency、轮岗、管培项目保留"],
        ["不是具体岗位的条目", "意向登记（Expression of Interest）、人才库（Talent pool）、通用申请（General / Open application）"],
      ]],
      ["经验与学历", [
        ["硬性要求 4 年及以上工作经验", YEARS[1]],
        ["明确要求博士或博士后", "标题是博士后的；职位描述写明博士学位或博士后经历为必需、没有替代条件的"],
      ]],
      ["语言", [
        ["必需英语、中文、德语以外的语言"],
        ["职位描述不是用英语、中文或德语写的", "日语、西语、葡语、法语等；用两种语言写的以主要语言为准（如「法语和英语」不要，「英语和韩语」看标题）；标题是西语、法语、葡语、意大利语等的也去掉（如 IBM 魁北克的「CPI génie …」、IRC 的「Psicólogo (a)」），德语标题保留"],
        ["标题写明要其他语言的", "如「(French Speaking)」「Turkish Speaker」「Bilingual Spanish」；德语、普通话、粤语保留，几种语言任选一种且含德语的保留"],
      ]],
      ["国籍", [
        ["限制国籍（中国籍除外）", "包括要求美国安全许可的（TS/SCI、Top Secret、Clearance）"],
        ["只在美国工作、职位描述明确说不提供签证担保的", "如「unable to sponsor」「without sponsorship」「no visa sponsorship」「must not require sponsorship」；同时开放美国以外地点的保留，只是申请表问「是否需要担保」的不算"],
      ]],
      ["地点", [
        ["只在以下国家工作的", "巴西、墨西哥、马来西亚、波兰、罗马尼亚、印度、印尼、泰国、埃及、菲律宾、以色列、越南、哈萨克斯坦、南非、缅甸；同时列了其他国家地点的保留"],
      ]],
    ],
    shared: [
      ["时间", [
        ["截止超过 7 天的"],
      ]],
    ],
  };
  const NOTES = {
    un: [
      "常年开放的条目（意向登记、人才库、自荐投递、WHO 的 General Profile、CGIAR、ICAO 和 UNITAR 的专家库 Roster、AIIB 的 Future Opportunity、BSTDB 的实习征集、MIT FutureTech 的意向登记表）保留，标「常年开放」；截止日期按发布后两个月算（没写发布日期的按首次抓到的日期，写了更早截止日期的按写的），到期超过 7 天后和其他岗位一样移除",
      "截止时间只写日期、没写时区时：UNHCR 按日内瓦、AIIB 按北京时间、IWMI 按印度标准时间（IST）、EBRD 按伦敦时间，都算当天 23:59",
      "AfDB 一直、IFAD 和 UNFCCC 在官网挡脚本时，从 UNJobNet 的转载读取，链接到 UNJobNet 的岗位页（页上的 Apply 跳到官网）",
    ],
    ai: [
      "抓取范围：字节跳动只抓全球站和国内社招，不抓校招；腾讯只抓国内社招；Tripo 只抓社招门户；EvolutionaryScale 已并入 Biohub，只看 Biohub 的 AI 部门",
    ],
  };
  const KEY = "rulesOpen";

  const box = document.getElementById("rules");
  if (!box) return;
  const tab = box.dataset.tab;
  const esc = s => s.replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const sections = (SECTIONS[tab] || []).concat(SECTIONS.shared);  // this page's, then shared

  const style = document.createElement("style");
  style.textContent = `
.rules { margin: 14px 0 4px; background: var(--panel); border: 1px solid var(--line); border-radius: 12px;
  font-size: 13.5px; color: var(--text-2); }
.rules > summary { list-style: none; cursor: pointer; display: flex; align-items: center; gap: 8px;
  padding: 10px 14px; font-weight: 600; color: var(--text); }
.rules > summary::-webkit-details-marker { display: none; }
.rules > summary::before { content: ""; width: 7px; height: 7px; border: solid var(--muted);
  border-width: 0 1.6px 1.6px 0; transform: rotate(-45deg); transition: transform .15s; margin: 0 2px 0 1px; }
.rules[open] > summary::before { transform: rotate(45deg); }
.rules > summary span { font-weight: 400; color: var(--muted); }
.rules-body { padding: 0 14px 12px; border-top: 1px solid var(--line); }
.rules-cols { columns: 300px 3; column-gap: 28px; }
/* Both tabs (国际组织 too since 2026-12-31, the user's 「国际组织过滤规则调整间距」): long notes, so two wide columns
   (one on a phone) inside the page column, aligned with the rest of the page; a section may continue in the next
   column so the two stay level instead of leaving gaps under the shorter columns */
.rules-cols.wide { columns: 380px 2; column-gap: 36px; }
.rules-cols.wide section { break-inside: auto; -webkit-column-break-inside: auto; page-break-inside: auto; }
.rules-cols.wide li { break-inside: avoid; -webkit-column-break-inside: avoid; }
.rules-cols.wide h3 { break-after: avoid; -webkit-column-break-after: avoid; }
.rules-cols section { break-inside: avoid; -webkit-column-break-inside: avoid; page-break-inside: avoid;
  padding-top: 2px; }
.rules h3 { margin: 10px 0 4px; font-size: 12.5px; font-weight: 600; color: var(--accent-strong); }
.rules ul { margin: 0; padding-left: 17px; }
.rules li { margin: 4px 0; line-height: 1.45; color: var(--text); }
.rules li small { display: block; font-size: 12px; color: var(--muted); line-height: 1.45; }
.rules .notes { margin: 8px 0 0; padding: 8px 0 0 17px; border-top: 1px dashed var(--line);
  color: var(--muted); font-size: 12.5px; }
.rules .notes li { color: var(--muted); }
`;
  document.head.appendChild(style);

  const open = localStorage.getItem(KEY) !== "0";
  box.innerHTML =
    `<details class="rules wide"${open ? " open" : ""}><summary>过滤规则<span>以下岗位不会出现在列表里</span></summary>` +
    `<div class="rules-body"><div class="rules-cols wide">` +
    sections.map(([title, items]) => `<section><h3>${esc(title)}</h3><ul>` +
      items.map(([rule, note]) => `<li>${esc(rule)}${note ? `<small>${esc(note)}</small>` : ""}</li>`).join("") +
      `</ul></section>`).join("") + `</div>` +
    (NOTES[tab] ? `<ul class="notes">${NOTES[tab].map(n => `<li>${esc(n)}</li>`).join("")}</ul>` : "") +
    `</div></details>`;
  box.querySelector("details").addEventListener("toggle", e => localStorage.setItem(KEY, e.target.open ? "1" : "0"));
})();
