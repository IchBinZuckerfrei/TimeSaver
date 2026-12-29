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

from aijobs.roles import PHD_TITLE, india_only, phd_required  # same rules on both tabs
from scraper import details, sources, translate
from scraper.common import get, html_text, job, local_instant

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
                      r"\bagent(s)? de s[ée]curit[ée]|\bgardien|\bwatch(man|men)\b")
# nor UN DESA internships (UN Careers gives the department as unit; grade "Intern")
DESA = re.compile(r"(?i)\beconomic and social affairs\b|\bDESA\b")
INTERN = re.compile(r"(?i)\bintern(ship)?s?\b")
BEIJING = re.compile(r"(?i)\bBeijing\b|北京")  # no internships based there (the user's rule of 2026-12-28)
NO_INTERNS = {"UNESCO", "UNDP", "CTBTO"}  # organizations whose internships the user doesn't want (2026-12-28)
UNDP_NB1 = re.compile(r"(?i)^\s*NB-?\s*1\s*$")  # UNDP's NB-1 band (drivers, transport support): the user's rule
# The user's rules of 2026-12-27: no UN P4, P5, D1 or D2 posts; nothing that requires a
# language other than English, Chinese, French or German; nothing that requires MAX_YOE+ years of experience.
UN_LEVEL = re.compile(r"(?i)(?<![A-Z0-9])([PD])\s*-?\s*(\d)(?!\d)")  # P-4, P4, ISA-P4, D-2 ...
DROP_LEVELS = {"P4", "P5", "D1", "D2"}
OWN_P_SCALE = {"IsDB"}  # not UN; its P grades are its own scale
LANG_OK = re.compile(r"英语|中文|汉语|普通话|粤语|德语")  # French went on 2026-12-28 (user's rule)
# can be met with Chinese or German: another UN official language, an EU language, the office's
LANG_OPEN = re.compile(r"联合国(正式|官方|工作)?语言|欧盟|办事处官方语言|亚洲语言")
# "当地语言" (the local language) is fine where that is Chinese (the user's rule) or German
LOCAL = re.compile(r"当地|工作地|本地|所在国|所在地|所在省|驻地|驻在国")
LOCAL_OK = re.compile(r"(?i)\b(China|Beijing|Shanghai|Hong Kong|Macao|Macau|Taiwan|Taipei|"
                      r"Germany|Bonn|Berlin|Hamburg|Munich|Frankfurt|Austria|Vienna|"
                      r"Bern|Berne|Zurich|Luxembourg|Liechtenstein)\b|"
                      r"中国|北京|上海|香港|澳门|台湾")
ONE_OF = re.compile(r"之一|至少一种|其中一种|任一|任何一种|中的?一种")
MAX_YOE = 5  # 国际组织 (user's rules: 8 on 2026-12-27, 6 then 5 on 2026-12-28); Private Sector has its own
YEARS = re.compile(r"(\d+(?:\.\d+)?)\+?(?:\s*[–\-~至到/]\s*\d+(?:\.\d+)?)?\s*\+?\s*年")
ZH_NUM = dict(zip("一二三四五六七八九", range(1, 10)), 两=2)
DEGREE = re.compile(r"硕士|学士|博士|学位|高中|中学|研究生|本科|文凭|职业教育|减至|减为")  # another path
MODIFIER = re.compile(r"(额外|另加|另需|另要求|多|可抵|抵|加|再|减少|可减|减免|替代|代替)\s*(至少\s*)?$")  # extra / substitute years
PART = re.compile(r"其中|含|包括|另需|另要求|此外")  # part of the main requirement, or a further one
SOFT = re.compile(r"(?i)优先|加分|最好|理想|更佳|preferred|desirable")
SOFT_AFTER = re.compile(r"\s*以?上?\s*[（(]?\s*(优先|加分|最好|理想|更佳)")
# a clause ending in a note that is only a preference ("（优先）", "（…，列为理想条件）", "（优先，非必需）") is a
# preference as a whole; "（…复杂硬件行业优先）" prefers an industry, not the years
SOFT_NOTE = re.compile(r"[（(](?:[^（()）]*[，,、；;])?\s*(?:列为|属于|均为|为|系)?\s*(?:优先|优选|加分项?|理想条件|优先条件)"
                       r"(?:[，,、]?\s*非必需)?\s*[）)]\s*$")
PATH = re.compile(DEGREE.pattern + r"|高级|资深|初级|级别|职级|(?i:senior)")  # another path to the post (degree, level)
# a later clause that is a preference ("优先：8 年…", "10 年以上为优选", "多数人具备 10 年…", "…者优先")
SOFT_ITEM = re.compile(r"(?i)^\s*[（(]?(优先|优选|加分|理想|preferred|desirable|nice)|更佳|为佳|越多越好|多数|大多|通常|"
                       r"非必需|理想条件|优选|优先\s*[。.]?\s*$")
SUBSTITUTE = re.compile(r"替代|代替|可抵|抵扣|取代")  # years that stand in for a degree
# a degree that takes years off the requirement ("博士可抵 3 年", "硕士学位可替代 2 年经验", "持学士学位者可减 2 年";
# not "可减至 3 年", which is another path): the user's rule of 2026-12-28, such a post counts at the lower figure
REDUCE = re.compile(r"(硕士|博士|研究生|高级学位|更高学位|学位)[^；;。]*?(可抵扣?|抵扣|抵减|减免|折抵|抵免|可减少?|减少|"
                    r"可替代|可代替|替代|代替|抵)(?!至|为|到)\D{0,8}?(\d+(?:\.\d+)?)\s*年")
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
    r"procurement|information)\b|\b(consultant|expert|coordinat\w*)(\(e\)|e)?(/rice)?\s+national|national\(e\)|\(national\)")
JPO = re.compile(r"(?i)\bJPO\b|junior professional officer|\bassociate expert\b")
# a stated restriction that a Chinese national meets: nationals of the organization's member states, where
# China is one (all but NON_CHINA_MEMBER and groups China is not in), "not a national of the duty station's
# country" away from China, "international staff only"
MEMBER = re.compile(r"(?i)成员国|会员国|成员|member")
NON_CHINA_MEMBER = {"OECD", "CEB", "BSTDB", "EIB", "IsDB", "Afreximbank", "OPEC Fund", "CAF", "ICC", "CERN", "ESA",
                    "EMBL", "OSCE", "NATO", "EU"}
NON_CHINA_GROUP = re.compile(r"(?i)OECD|CEB|BSTDB|欧盟|欧洲|\bEU\b|CSME|CARICOM|加勒比共同体|东盟|ASEAN|非盟|非洲联盟|"
                             r"伊斯兰|阿拉伯|海湾|GCC|英联邦|Commonwealth")
NOT_NATIONAL_OF = re.compile(r"不得为|不能为|不得是|不能是|非(任职|工作|所在|驻在)|仅限非")
INTERNATIONAL_ONLY = re.compile(r"国际人员|国际招聘|国际候选人")
# open only to the organization's own staff: UNDP's tiers (Tier 0 UNDP staff, 1 UN staff, 2 …; 3 = everyone
# else; the user's rule of 2026-12-28: tiers 0-2 only go) and "internal candidates / affected staff only"
TIERS = re.compile(r"\b[Tt]iers?\s*([0-4IV][\s,&/0-4IVand]*)")
INTERNAL = re.compile(r"(?i)\b(internal(ly)?|affected staff)\b[^\])]{0,40}\bonly\b|\bstaff (members )?only\b")


def senior_un(j: dict) -> bool:
    """Every UN grade the posting states (grade, else title) is P4, P5, D1 or D2."""
    if j.get("org") in OWN_P_SCALE:
        return False
    levels = ({a.upper() + b for a, b in UN_LEVEL.findall(j.get("grade") or "")}
              or {a.upper() + b for a, b in UN_LEVEL.findall(j.get("title") or "")})
    return bool(levels) and levels <= DROP_LEVELS


def other_language_required(lang_req: str, location: str = "") -> bool:
    """lang_req (details.py: the required languages besides English, in Chinese, e.g. "法语和西班牙语或俄语")
    needs a language other than Chinese, French or German. "或" / "之一" are alternatives, "和" / "、" both;
    "当地语言" counts as another language unless the duty station speaks Chinese, French or German."""
    s = re.sub(r"（[^）]*）|\([^)]*\)", "", lang_req or "").strip()
    if not s or re.search(r"籍(的)?(候选人|申请人)", s):  # asked only of candidates of some nationality
        return False

    local_ok = bool(LOCAL_OK.search(location or ""))

    def ok(alt):
        return bool(LANG_OK.search(alt) or LANG_OPEN.search(alt) or (local_ok and LOCAL.search(alt)))
    if ONE_OF.search(s):
        return not any(ok(a) for a in re.split(r"[、，,或和/]|及", s))
    s = s.replace("和/或", "或").replace("及/或", "或")
    return any(c.strip() and not any(ok(a) for a in c.split("或"))
               for c in re.split(r"以及|和|及|、|，|,|；|;", s))


def _zh_numbers(s: str) -> str:
    """'八年以上' -> '8年以上', '十二年' -> '12年' (Chinese numerals before 年)."""
    def num(m):
        t = m.group(1)
        if "十" in t:
            a, _, b = t.partition("十")
            return str(ZH_NUM.get(a, 1) * 10 + ZH_NUM.get(b, 0)) + m.group(2)
        return str(ZH_NUM[t]) + m.group(2)
    return re.sub(r"([一二两三四五六七八九]?十[一二三四五六七八九]?|[一二两三四五六七八九])(\s*个?\s*年)", num, s)


def _years(seg: str):
    """The first required number of years in one clause of yoe."""
    if SOFT_NOTE.search(seg):
        return None
    for m in YEARS.finditer(seg):
        n = float(m.group(1))
        ctx = re.split(r"[（(，,：:]", seg[:m.start()])[-1]
        if (n > 40 or MODIFIER.search(ctx) or PART.search(ctx) or SOFT.search(ctx)
                or SOFT_AFTER.match(seg[m.end():])):
            continue
        return n
    return None


def _alternatives(clause: str) -> list:
    """One clause of yoe split on 或 outside brackets ("学士加 4 年，或 8 年相关经验"), not on 和/或 or 或者."""
    out, depth, cur = [], 0, ""
    for k, ch in enumerate(clause):
        depth += (ch in "（(") - (ch in "）)")
        if ch == "或" and depth == 0 and clause[k - 1:k] not in ("/", "／") and clause[k + 1:k + 2] != "者":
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
    years don't; a degree that takes years off ("博士可抵 3 年") lowers the path figure (the user's rule).
    None if no requirement is stated."""
    base = further = None
    clauses = [x for x in re.split(r"[；;]", _zh_numbers(yoe or "")) if x.strip()]
    for i, clause in enumerate(clauses):
        alt = bool(re.match(r"\s*或", clause))
        path = i == 0 or alt or bool(PATH.search(clause))
        if SOFT_NOTE.search(clause) or (not path and SOFT_ITEM.search(clause)):
            continue  # a preference, not a requirement
        found = [n for n in (_years(a) for a in _alternatives(clause)
                                  if not SUBSTITUTE.search(re.sub(r"（[^）]*）|\([^)]*\)", "", a))) if n is not None]
        if not found:
            continue
        n = min(found)
        if path:
            base = n if base is None else min(base, n)
        else:
            further = n if further is None else max(further, n)
    if base is None:
        return further
    cut = [float(m[2]) for m in REDUCE.findall(_zh_numbers(yoe or ""))]
    if cut:
        base = max(0.0, base - max(cut))
    return base if further is None else max(base, further)


# a title written in Spanish, French, Portuguese, Japanese or Korean (for postings Claude has not read yet;
# then details.py's posting_lang decides)
FOREIGN_WORDS = re.compile(
    r"(?i)\b(asistente|asociad[oa]s?|analista|especialista|t[eé]cnic[oa]|consultor[a]?|consultor[ií]a|oficial|"
    r"coordinador[a]?|gesti[oó]n|proyectos?|apoyo|nacional|associ[ée]e?|charg[ée]e?|sp[ée]cialiste|"
    r"coordinat(eur|rice)|conseill[eè]re?|projet|gestionnaire|administrat(eur|rice)|associado|assessor[a]?|"
    r"gest[ãa]o|projeto|apoio|d[ée]veloppement|suivi|stagiaire|pasant[ií]a|est[aá]gio|vagas?)\b")
FOREIGN_STOP = re.compile(r"(?i)\b(de|del|la|las|los|el|en|para|y|con|du|des|et|pour|le|les|au|aux|da|do|dos|das|em|"
                          r"ou)\b")
KANA_HANGUL = re.compile(r"[\u3040-\u30ff\uac00-\ud7af]")


def foreign_posting(j: dict) -> bool:
    """Written in a language other than English, Chinese or German (details.py's posting_lang; before Claude
    has read the JD, the title's language): such postings usually need that language (the user's rule of
    2026-12-28)."""
    lang = j.get("posting_lang") or ""
    if lang:
        return not LANG_OK.search(lang)
    title = j.get("title") or ""
    if KANA_HANGUL.search(title):
        return True
    words = len(FOREIGN_WORDS.findall(title))
    return words >= 2 or (words >= 1 and bool(FOREIGN_STOP.search(title)))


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
        if NOT_NATIONAL_OF.search(stated) or INTERNATIONAL_ONLY.search(stated):
            ok = not CHINA.search(place)
        elif MEMBER.search(stated):
            ok = j.get("org") not in NON_CHINA_MEMBER and not NON_CHINA_GROUP.search(stated)
        else:
            ok = False
        if not ok:
            return True
    national = NATIONAL_GRADE.search(grade) or NATIONAL_GRADE_IN_TITLE.search(title) or NATIONAL_TITLE.search(title)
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
    org_intern = intern and j.get("org") in NO_INTERNS
    nb1 = j.get("org") == "UNDP" and UNDP_NB1.match(j.get("grade") or "")
    return (not UNWANTED.search(j.get("title") or "") and not desa_intern and not beijing_intern and not org_intern
            and not nb1
            and not internal_only(j.get("title") or "") and not nationals_only(j)
            and not PHD_TITLE.search(j.get("title") or "") and not phd_required(j.get("degree") or "")
            and not foreign_posting(j)
            and not india_only(j.get("location") or "") and not senior_un(j)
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
