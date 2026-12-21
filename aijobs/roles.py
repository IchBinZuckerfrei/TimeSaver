"""Which postings count as AI jobs, minus software engineering, and how they are grouped.

aijobs/run.py calls select(org, jobs) on every source's fetch() result. A posting is kept when
  - it is an AI role: a posting of an AI lab or AI-native company (AI_LABS, AI_NATIVE), or AI
    named in the title or team (AI), and
  - it is not software engineering (is_swe): titles saying Software / SDE / SWE / Developer /
    Programmer, or another engineering role, except ML / AI / research engineering (ML_ENG) and
    customer-facing technical roles (SOLUTIONS_ENG), which get their own tracks, and
  - it is not a corporate support function (SUPPORT: finance, HR, recruiting, facilities,
    data-center build-out, IT ...), which AI labs post in large numbers, nor hardware (HARDWARE).
Each kept posting gets track (see TRACKS), kind ("intern" or "") and regions (see REGIONS).
"""
import re

AI_LABS = {"Anthropic", "OpenAI", "Google DeepMind"}
# Watch-list AI labs and AI-native companies: every posting is an AI role (like AI_LABS).
# Other watch-list companies (fintech, general software, autonomy, GPU clouds, biotech) are
# not listed, so only postings naming AI in the title or team are kept there.
AI_NATIVE = {
    "AGI Inc", "AMI Labs", "Aaru", "Adaption Labs", "Aire", "Axiom Math", "Basecamp Research",
    "Baseten", "Bolt", "Cartesia", "Chai Discovery", "Cognition", "Cohere", "CuspAI",
    "Eka Robotics", "ElevenLabs", "Embo", "Engram", "Fireworks AI", "Forus", "Fundamental",
    "Generalist AI", "Genesis AI", "Goodfire", "H Company", "Hark", "Harmonic", "Harvey",
    "Higgsfield", "Humans&", "Imbue", "Ineffable Intelligence", "Inflection AI", "Inherent",
    "Isomorphic Labs", "Legora", "Lila Sciences", "Liquid AI", "Luma AI", "Mercor", "Midjourney",
    "Mind Robotics", "Mirendil", "Modal", "Nous Research", "Odyssey", "OpenArt", "Outset",
    "Peec AI", "Periodic Labs", "Perplexity", "Physical Intelligence",
    "Physical Superintelligence", "Pika", "Poetiq", "Poolside", "Prime Intellect",
    "Radical Numerics", "Recursive Superintelligence", "Reflection AI", "Reka", "Rhoda AI",
    "River AI", "Rogo", "Runway", "Sarvam AI", "Scale AI", "Scaled Cognition", "Serval", "Sierra",
    "Simile", "Stability AI", "Suno", "Surge AI", "Taste Labs", "Tessera Labs",
    "Thinking Machines Lab", "Together AI", "Typesafe", "Veeda AI", "Warp Sciences", "Wispr Flow",
    "World Labs", "Xaira Therapeutics", "Zyphra", "fal",
}

AI = re.compile(
    r"(?<![A-Za-z])(AI|ML|LLMs?|AGI|NLP|GenAI|AI/ML)(?![a-z])|"
    r"(?i:artificial intelligence|machine learning|deep learning|generative|language models?|"
    r"foundation models?|neural|computer vision|reinforcement learning|gemini|copilot|deepmind|"
    r"\bsiri\b|apple intelligence|bedrock|sagemaker|agentic|interpretability|"
    r"(research|applied) scientists?|\bresearchers?\b|research engineer)")

# "Developer Relations", "Curriculum Developer" etc. are not software development
DEV = (r"(?<!curriculum )(?<!business )(?<!content )developers?(?! (relations|advocate|experience|"
       r"marketing|community|education|success|ecosystem|productivity programs?))")
ENGINEER = re.compile(r"(?i)\b(engineers?|engineering|eng\b|" + DEV + r"|programmers?|SDE|SWE|"
                      r"member of (the )?technical staff|architects?)\b")
SOFTWARE = re.compile(r"(?i)\b(software|SDE\w*|SWE\w*|full[- ]?stack|front[- ]?end|back[- ]?end|"
                      r"programmers?|" + DEV + r")\b")
_ENG_END = r"[\w ,/&()+-]{0,30}\b(engineers?|engineering|architects?|architecture)\b"
# engineering titles that stay, in their own tracks: ML / AI / research engineering ...
ML_ENG = re.compile(r"(?i)\b(machine learning|ML|AI|research|applied AI|deep learning|LLMs?|NLP|"
                    r"computer vision|prompt|model\w*|RE/RS)\b" + _ENG_END +
                    r"|\b(research|ML|AI) (engineering )?(manager|lead)\b")
# ... and customer-facing technical roles (solutions architects, forward-deployed engineers)
SOLUTIONS_ENG = re.compile(r"(?i)\b(solutions?|sales|forward[- ]deployed|customer|field|"
                           r"deployment|partner|support|specialist|SA)\b" + _ENG_END +
                           r"|\b(specialist )?SA\b|solutions? architect|\bFDE\b|applied AI architect")
# a non-engineering role named in an engineering title, e.g. "Software Engineer (AI Product Manager)"
OTHER_ROLE = re.compile(r"(?i)\b(product manager|program manager|scientist|researcher|"
                        r"policy|counsel|designer|analyst)\b")
# chips, devices and physical engineering are not what this list is for
HARDWARE = re.compile(r"(?i)\b(silicon|ASIC|hardware|HW|PCBA?|RTL|SoC|firmware|mechanical|electrical|"
                      r"thermal|photonics?|optical|packaging|manufacturing|UCIe|PHY|DFT|analog|"
                      r"physical design|circuit|validation engineer)\b")

SUPPORT = re.compile(
    r"(?i)\b(recruit\w*|sourcer|talent (acquisition|partner|sourcing)|people (partner|operations|"
    r"business)|HRBP|HR|human resources|total rewards|benefits|payroll|compensation|"
    r"employee relations|accounting|accountant|accounts (payable|receivable)|tax|treasury|"
    r"controller\w*|audit|FP&A|procurement|sourcing lead|order[- ]to[- ]cash|"
    r"revenue (accounting|operations)|facilities|workplace|real estate|office manager|"
    r"executive assistant|administrative|receptionist|data ?cent(er|re)|construction|electrician|"
    r"technician|supply chain|logistics|IT (support|operations|systems|service)|help ?desk|"
    r"paralegal|legal operations|investor relations|corporate development|deal desk|"
    r"transaction (manager|principal))\b")
SUPPORT_UNIT = re.compile(r"(?i)^(finance|strategic finance|people|people · .*|workplace|IT|"
                          r"scaling · hardware|hardware)$")

POLICY = (r"polic(y|ies)|governance|global affairs|government (affairs|relations)|"
          r"(external|public) affairs|regulat\w*|\blegal\b|counsel|ethic\w*|trust (&|and) safety|"
          r"safeguards|integrity|investigat\w*|threat intel\w*|compliance|public benefit")
# first matching track wins; None = matched by ML_ENG / SOLUTIONS_ENG
TRACKS = [
    ("data", r"data scien\w*|economist|statistician|quantitative"),
    ("research", r"scientists?|researchers?|applied science|\bRE/RS\b"),
    ("solutions", SOLUTIONS_ENG),
    ("product", r"product manag\w*|program manag\w*|\bTPM\b|\bPMT\b|\bPM\b|project manag\w*"),
    ("eng", ML_ENG),
    ("product", r"product (lead|owner|director|operations)|head of product|designer|\bUX\b|"
                r"product\b"),
    ("policy", POLICY),
    ("policy", r"safety|risk|security|responsible|incident|detection|abuse|red team\w*|fraud"),
    ("data", r"analyst|analytics"),
    ("research", r"research|fellow\w*|residen\w*|postdoc\w*"),
    ("business", r"sales|account|customer|solutions?|partner\w*|business|strateg\w*|operations|"
                 r"marketing|communications?|go[- ]to[- ]market|\bGTM\b|success|specialist|"
                 r"consult\w*|\bcons\b|delivery|deploy\w*|enablement|education|community|"
                 r"developer relations|growth|evangelist|advocate|ads\b|advisor|executive|"
                 r"copywriter|writer|content|brand|creative|editor|events|social media|"
                 r"head of|director|lead|manager"),
]
TRACKS = [(name, rx if not isinstance(rx, str) else re.compile(r"(?i)\b(" + rx + r")"))
          for name, rx in TRACKS]

INTERN = re.compile(r"(?i)\b(interns?|internship|student|co-?op|apprentice\w*|residen(t|cy)|"
                    r"fellows?(hip)?|rotational)\b|Intern & Apprentice")

US_STATES = ("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV "
             "NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY").split()
REGIONS = [
    ("us", r"\bUSA?\b|United States|\bU\.S\.|\b(%s)\b(?!\w)|San Francisco|Seattle|New York|NYC|"
           r"Mountain View|Sunnyvale|Cupertino|Redmond|Bellevue|Boston|Cambridge, MA|Austin|"
           r"Washington|Los Angeles|Chicago|Atlanta|Pittsburgh|Palo Alto|San Diego|San Jose|"
           r"Bay Area|Denver|Boulder|Kirkland|Arlington|Herndon|Reston" % "|".join(US_STATES)),
    ("europe", r"\bUK\b|United Kingdom|England|London|Cambridge, UK|Dublin|Ireland|Zurich|"
               r"Z(ü|u)rich|Switzerland|Paris|France|Germany|Munich|M(ü|u)nchen|Berlin|Amsterdam|"
               r"Netherlands|Spain|Madrid|Barcelona|Italy|Milan|Poland|Warsaw|Krak(ó|o)w|Sweden|"
               r"Stockholm|Denmark|Copenhagen|Belgium|Brussels|Austria|Vienna|Czech|Prague|"
               r"Finland|Helsinki|Norway|Oslo|Portugal|Lisbon|Luxembourg|Romania|Bucharest|"
               r"Greece|Athens|Hungary|Budapest|Edinburgh|Aachen|Gdansk|Iasi|Bulgaria|Sofia|EMEA"),
    ("china", r"China|Beijing|Shanghai|Shenzhen|Hangzhou|Guangzhou|Hong Kong|Taiwan|Taipei|"
              r"Hsinchu|Macau"),
    ("apac", r"Singapore|Japan|Tokyo|Osaka|Korea|Seoul|India|Bengaluru|Bangalore|Hyderabad|Pune|"
             r"Chennai|Mumbai|Gurgaon|Gurugram|Delhi|Noida|Australia|Sydney|Melbourne|"
             r"New Zealand|Auckland|Indonesia|Jakarta|Malaysia|Kuala Lumpur|Philippines|Manila|"
             r"Vietnam|Thailand|Bangkok|APAC"),
]
REGIONS = [(name, re.compile(rx)) for name, rx in REGIONS]


def is_ai(org: str, j: dict) -> bool:
    return org in AI_LABS or org in AI_NATIVE or bool(AI.search(j["title"]) or AI.search(j.get("unit") or ""))


def is_swe(title: str) -> bool:
    if OTHER_ROLE.search(title) and not re.search(r"(?i)(engineering|software) manager", title):
        return False  # "Software Engineer (AI Solutions Product Manager)"
    if SOFTWARE.search(title):
        return True
    return bool(ENGINEER.search(title)) and not (ML_ENG.search(title) or SOLUTIONS_ENG.search(title))


def is_support(j: dict) -> bool:
    return bool(SUPPORT.search(j["title"]) or HARDWARE.search(j["title"])
                or SUPPORT_UNIT.match(j.get("unit") or ""))


def track(title: str) -> str:
    return next((name for name, rx in TRACKS if rx.search(title)), "other")


# Hard PhD requirement, read from the Chinese `degree` text that aijobs/details.py extracts from the
# JD ("…博士（必需）；…硕士（优先）"). A clause counts when it names a doctorate, is not marked as
# preferred, and offers no alternative (a Master's / Bachelor's, or equivalent experience).
PHD_ALT = re.compile(r"硕士|学士|本科|大专|研究生|其他学位|或相当|或.{0,12}经验|"
                     r"同等[^，；]{0,4}(经验|学历|教育|资历)")
PHD_SOFT = re.compile(r"优先|加分|理想|欢迎|未明确|方向性|非必需|不要求")
NOT_PHD = re.compile(r"法学博士|医学博士|博士后|\bJ\.?D\.?\b|\bM\.?D\.?\b")


def _clauses(degree: str) -> list:
    out = []
    for c in re.split(r"[；;]", degree or ""):
        c = c.strip()
        if out and re.match(r"(或|另)", c):
            out[-1] += "；" + c  # "博士；或硕士加 4 年经验" is one requirement
        elif c:
            out.append(c)
    return out


def phd_required(degree: str) -> bool:
    """True when the JD requires a PhD (or being a PhD student) with no alternative."""
    return any("博士" in NOT_PHD.sub("", c) and not PHD_SOFT.search(c) and not PHD_ALT.search(c)
               for c in _clauses(degree))


def regions(location: str) -> list:
    return [name for name, rx in REGIONS if rx.search(location or "")] or ["other"]


def select(org: str, jobs: list) -> list:
    out = []
    for j in jobs:
        if not is_ai(org, j) or is_swe(j["title"]) or is_support(j):
            continue
        j["track"] = track(j["title"])
        j["kind"] = "intern" if INTERN.search(j["title"] + " " + j.get("grade", "")) else ""
        j["regions"] = regions(j.get("location", ""))
        j.setdefault("salary", "")  # scraper.common.job() has no pay field; see aijobs/boards.py
        out.append(j)
    return out
