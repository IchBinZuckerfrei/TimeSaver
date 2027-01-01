// Shared by index.html (all open jobs) and saved.html (starred / applied / archived), see <body data-view>.
const $ = id => document.getElementById(id);
const VIEW = document.body.dataset.view || "main";
const ORG_ZH = {
  "Plan International": "国际计划",
  "Bridgespan": "Bridgespan（布里奇斯潘咨询）",
  "OpenAI": "OpenAI", "Anthropic": "Anthropic", "Google DeepMind": "谷歌 DeepMind",
  "Google": "谷歌", "Microsoft": "微软", "Amazon": "亚马逊（含 AWS）", "Apple": "苹果",
  "ByteDance": "字节跳动（含国内社招）", "TikTok": "TikTok", "Tencent": "腾讯",
  "Longrun": "Longrun（原 Magic）", "doubleAI": "doubleAI（AAI，AA-I Technologies）",
  "EvolutionaryScale": "EvolutionaryScale（已并入 Biohub）", "Superhuman": "Superhuman（原 Grammarly）",
  "METR": "METR（Model Evaluation & Threat Research，非营利 AI 评测机构）",
  "FAR.AI": "FAR.AI（AI 安全研究非营利机构）",
  "Epoch AI": "Epoch AI（AI 趋势研究机构）", "CAIS": "CAIS（Center for AI Safety，AI 安全中心）", "UK AISI": "UK AISI（英国 AI 安全研究所）",
  "Ember": "Ember（能源智库）", "ClimateWorks": "ClimateWorks（气候工作基金会）",
  "GovAI": "GovAI（AI 治理中心）", "Apollo Research": "Apollo Research（AI 安全）", "RMI": "RMI（落基山研究所）", "CPI": "CPI（气候政策倡议）",
  "ISA": "ISA（国际太阳能联盟）", "Gavi": "Gavi（全球疫苗免疫联盟）",
  "Global Fund": "Global Fund（全球抗击艾滋病、结核病和疟疾基金）", "GPE": "GPE（全球教育伙伴关系）",
  "Rockefeller Foundation": "洛克菲勒基金会", "Urban Institute": "Urban Institute（城市研究所）",
  "NVIDIA": "英伟达", "IBM": "IBM", "Goldman Sachs": "高盛", "JPMorgan Chase": "摩根大通（不含 Chase 支行柜台岗）",
  "PCG": "PCG（Public Consulting Group）", "ERS": "ERS（Education Resource Strategies）",
  "HESA": "HESA（Higher Education Strategy Associates）", "NCEE": "NCEE（全国教育与经济中心）",
  "JFF": "JFF（Jobs for the Future）", "Guild": "Guild（Guild Education）", "IPA": "IPA（Innovations for Poverty Action）",
  "3ie": "3ie（国际影响评估倡议）", "IRC": "IRC（国际救援委员会）", "Save the Children": "救助儿童会（Save the Children）",
  "PPI": "PPI（Progressive Policy Institute）", "ITHAKA": "ITHAKA（含 Ithaka S+R）", "Ford Foundation": "福特基金会",
  "Hewlett Foundation": "休利特基金会", "Chan Zuckerberg Initiative": "陈-扎克伯格倡议（CZI）",
  "Higher Ed Policy Jobs": "Higher Ed Policy is Hiring（招聘板）", "PIE Network": "PIE Network（招聘板）",
  "Subquadratic": "Subquadratic（SubQ）", "Tripo AI": "Tripo AI（VAST）",
};
const GROUPS = [
  ["AI 实验室", ["OpenAI", "Anthropic", "Google DeepMind"]],
  ["新兴 AI 实验室", [
    "Adaption Labs", "AI21 Labs", "Aire", "AMI Labs", "Applied Compute", "Arcee AI", "Axiom Math",
    "Basecamp Research", "Cartesia", "Chai Discovery", "Cohere", "CuspAI", "DiscoveryLoop",
    "doubleAI", "Dream Labs", "Edison Scientific", "Eka Robotics", "Elorian", "Embo", "Emulate",
    "Engram", "EvolutionaryScale", "Fundamental", "Fundamental Research Labs", "General Intuition",
    "Generalist AI", "Genesis AI", "Goodfire", "H Company", "Hark", "Harmonic", "Humans&", "Imbue",
    "Inception Labs", "Ineffable Intelligence", "Inflection AI", "Inherent", "Isara",
    "Isomorphic Labs", "Kyutai", "Lila Sciences", "Liquid AI", "Longrun", "Luma AI",
    "Mind Robotics", "Mirendil", "Mistral AI", "Ndea", "Nous Research", "Odyssey", "Periodic Labs",
    "Physical Intelligence", "Physical Superintelligence", "Poetiq", "Poolside", "Prime Intellect",
    "Radical Numerics", "Recursive Superintelligence", "Reflection AI", "Reka", "Rhoda AI",
    "River AI", "Sakana AI", "Sarvam AI", "Scaled Cognition", "Skild AI", "SSI", "Stability AI",
    "Subquadratic", "Thinking Machines Lab", "Veeda AI", "Warp Sciences", "World Labs",
    "Xaira Therapeutics", "Zyphra"
  ]],
  ["AI 创业公司", [
    "Aaru", "AfterQuery", "AGI Inc", "Baseten", "Bolt", "Cognition", "ElevenLabs", "fal",
    "Fireworks AI", "Forus", "Genspark", "Gradium", "Gray Swan AI", "Harvey", "Higgsfield",
    "Legora", "Mercor", "Midjourney", "Modal", "Modular", "OpenArt", "OpenEvidence", "Outset",
    "Peec AI", "Perplexity", "Pika", "Retell AI", "Rogo", "Runway", "Scale AI", "Serval", "Sierra",
    "Simile", "Suno", "Surge AI", "Taste Labs", "Tessera Labs", "Together AI", "Tripo AI",
    "Typesafe", "Unconventional AI", "Wispr Flow"
  ]],
  ["AI 安全研究", ["METR", "FAR.AI", "CAIS", "Epoch AI", "UK AISI", "GovAI", "Apollo Research"]],
  ["能源与气候", ["Ember", "ClimateWorks", "RMI", "CPI", "ISA", "Energy for Growth Hub", "Sequoia Climate Foundation",
    "One Tree Planted"]],
  ["国际发展与全球卫生", ["Gavi", "Global Fund", "GPE", "IPA", "J-PAL", "3ie", "IRC", "Save the Children", "Plan International", "EdTech Hub"]],
  ["慈善基金会", ["Rockefeller Foundation", "Chan Zuckerberg Initiative", "Ford Foundation", "Hewlett Foundation",
    "Arnold Ventures", "Schusterman Family Philanthropies", "Spencer Foundation", "Overdeck Family Foundation",
    "Wallace Foundation", "Russell Sage Foundation", "Walton Family Foundation", "William T. Grant Foundation"]],
  ["教育研究与政策", ["Urban Institute", "RAND", "AIR", "MDRC", "NBER", "Abt Global", "Child Trends",
    "Learning Policy Institute", "Education Northwest", "Marzano Research", "National Academy of Education",
    "Research for Action", "NWEA"]],
  ["大学研究中心", ["Harvard CEPR", "Strategic Data Project", "Achievement Gap Initiative", "Harvard PEPG",
    "Center on the Developing Child", "Stanford CEPA", "Stanford PACE", "Gardner Center", "Annenberg Institute",
    "UChicago Consortium", "CCRC", "Research Alliance for NYC Schools", "CRPE", "California Policy Lab",
    "Georgetown CEW", "Center on Education Policy", "CASTL", "EdPolicyWorks", "Youth-Nex", "Nudge4 Solutions Lab",
    "ERA New Orleans", "CBCSE", "CEDR", "District Leadership Design Lab", "Wheelock Educational Policy Center",
    "Youth Policy Lab"]],
  ["智库", ["Bridgespan", "Third Way", "ITHAKA", "Manhattan Institute", "New America", "Niskanen Center", "ExcelinEd", "PPI",
    "Rennie Center", "Fordham Institute", "D.C. Policy Center", "California Competes"]],
  ["教育咨询与教育机构", ["Bellwether", "College Board", "Education Analytics", "Education First", "ERS",
    "Education Strategy Group", "Eduventures", "District Management Group", "HESA", "K12 Coalition", "NCEE",
    "OMNI Institute", "Project Evident", "PCG", "Public Impact", "Curriculum Associates", "EdTrust", "JFF", "Guild"]],
  ["招聘平台", ["Higher Ed Policy Jobs", "PIE Network"]],
  ["金融 / FinTech", ["Goldman Sachs", "JPMorgan Chase", "Robinhood", "PayPal", "Coinbase"]],
  ["出行 / 本地生活", ["Uber", "Lyft", "DoorDash", "WeRide"]],
  ["科技大厂", ["Google", "Microsoft", "Amazon", "Apple", "ByteDance", "TikTok", "Tencent"]],
  ["其他科技公司", [
    "Anduril", "Applied Intuition", "Baba", "Canva", "ClickHouse", "Crusoe", "Databricks", "Deel",
    "Discord", "Erebor", "Fluidstack", "LatchBio", "Merge Labs", "NewLimit", "Notion", "Nscale",
    "Panthalassa", "Ramp", "Ripple", "Rippling", "Rystad Energy", "Stripe", "Superhuman",
    "TensorWave", "VAST Data", "Verda", "Waymo",
    "Adobe", "Salesforce", "NVIDIA", "IBM", "Intuit", "Snowflake", "Palantir", "Pinterest", "Dropbox", "Duolingo",
    "Neuralink"
  ]],
];
// tracks are assigned by scraper/roles.py; software-engineering titles are not in the data at all
const TRACK_ZH = { research: "研究", eng: "工程（旧）", solutions: "解决方案", product: "产品·项目",
  policy: "政策·安全", data: "数据", business: "商务·运营", other: "其他" };
const STATUS_ZH = { applied: "已申请", archived: "已归档" };
const TAB_ZH = { starred: "星标", ...STATUS_ZH };  // tabs of saved.html
const KINDS = ["all", "full", "program"];  // internships are not in the data (aijobs/roles.py)
const kindOf = j => j.kind === "program" ? "program" : "full";
// localStorage is shared by every page on the same github.io origin (e.g. the job-tracker site), so keys are prefixed
const NS = "ai:";
const PAGE = 150;
const DAY = 864e5;
const state = { jobs: [], live: new Set(), orgs: new Set(), newSince: null, rows: [], shown: 0,
  kind: "all", track: "all", tab: "applied", quick: "", starred: {} };
const TZ = Intl.DateTimeFormat().resolvedOptions().timeZone;
const fmt = o => new Intl.DateTimeFormat("zh-CN", o);
const fMonthDay = fmt({ month: "long", day: "numeric" });
const fWeekday = fmt({ weekday: "short" });
const fTime = fmt({ hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
const fUtcMonthDay = fmt({ month: "long", day: "numeric", timeZone: "UTC" });
const fUtcWeekday = fmt({ weekday: "short", timeZone: "UTC" });
const fUtcFull = fmt({ year: "numeric", month: "long", day: "numeric", timeZone: "UTC" });
const fMark = fmt({ year: "numeric", month: "numeric", day: "numeric" });
const num = n => n.toLocaleString("zh-CN");
const fmtOrgLocal = at => {
  // "2026-12-25T23:59:00+01:00" -> "2026-12-25 23:59 (UTC+01:00)" as published by the organization
  const m = /^(\d{4}-\d\d-\d\d)T(\d\d:\d\d)(?::\d\d)?(Z|[+-]\d\d:\d\d)$/.exec(at);
  return m ? `${m[1]} ${m[2]}（UTC${m[3] === "Z" || m[3] === "+00:00" ? "" : m[3]}）` : at;
};
const reduceMotion = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

const store = {
  get(k) { try { return localStorage.getItem(NS + k); } catch { return null; } },
  set(k, v) { try { localStorage.setItem(NS + k, v); } catch {} },
};

// Applied / archived marks live in this browser only: {jobId: {status, at, job: snapshot}}.
// The snapshot keeps the card readable after the posting disappears from jobs.json.
const marks = {
  all() { try { return JSON.parse(store.get("jobMarks") || "{}"); } catch { return {}; } },
  save(m) { store.set("jobMarks", JSON.stringify(m)); },
  set(job, status) {
    const m = this.all();
    if (status) m[job.id] = { status, at: new Date().toISOString(), job };
    else delete m[job.id];
    this.save(m);
  },
};

// Stars live in this browser too: {jobId: {at, job: snapshot}}. A star is independent of the marks:
// a starred job stays in the main list (quick filter 「星标」) and is listed on saved.html#starred,
// also after it is applied for, archived or taken down.
const stars = {
  all() { try { return JSON.parse(store.get("jobStars") || "{}"); } catch { return {}; } },
  save(m) { store.set("jobStars", JSON.stringify(m)); },
  toggle(job) {
    const m = this.all();
    if (m[job.id]) delete m[job.id];
    else m[job.id] = { at: new Date().toISOString(), job };
    this.save(m);
    return !!m[job.id];
  },
};
const snapshot = j => { const { mark, star, ...job } = j; return job; };

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}

// Closing moment in ms. Date-only deadlines count as open until that day is over everywhere (UTC-12).
function closesAt(j) {
  if (j.deadline_at) return Date.parse(j.deadline_at);
  if (j.deadline) return Date.parse(j.deadline + "T23:59:59-12:00");
  return null;
}
const isOpen = (j, now) => { const c = closesAt(j); return c === null || c > now; };
// posted within 7 days (first seen, when the board gives no date)
const postedAt = j => /^\d{4}-\d\d-\d\d$/.test(j.posted || "") ? Date.parse(j.posted + "T00:00:00Z") : Date.parse(j.first_seen);
const isRecent = (j, now) => now - postedAt(j) <= 7 * DAY;
const closesSoon = (j, now) => { const c = closesAt(j); return c !== null && c > now && c - now <= 7 * DAY; };
const region = () => $("region")?.value || "all";
// years of experience the posting asks for: the first "N 年" in its yoe text, the lower end of a range
// ("至少 4 年（学士）；硕士需 3 年" → 4, "3-5年" → 3, "工作年限不限" → 0); null when it names none
const ZH_DIGIT = { 一: 1, 二: 2, 两: 2, 三: 3, 四: 4, 五: 5, 六: 6, 七: 7, 八: 8, 九: 9 };
const zhNum = s => s === "十" ? 10 : s[0] === "十" ? 10 + ZH_DIGIT[s[1]] : s.endsWith("十") ? ZH_DIGIT[s[0]] * 10 :
  s.includes("十") ? ZH_DIGIT[s[0]] * 10 + ZH_DIGIT[s[2]] : ZH_DIGIT[s];
const YOE_N = new Map();
function yoeYears(t) {
  if (!t) return null;
  if (YOE_N.has(t)) return YOE_N.get(t);
  const m = t.match(/(\d+(?:\.\d+)?|[一二两三四五六七八九十]{1,3})\s*(?:[-–—~～至到/]\s*\d+\s*)?\+?\s*多?\s*(?:年|years?\b)/i);
  let n = m ? (/\d/.test(m[1]) ? parseFloat(m[1]) : zhNum(m[1])) : NaN;
  if (!(n >= 0 && n <= 40)) n = /应届|不限|无需|无经验|零经验|不要求/.test(t) ? 0 : null;
  YOE_N.set(t, n);
  return n;
}
const yoeSel = () => $("yoe")?.value || "all";
const yoeOk = j => {
  const v = yoeSel();
  if (v === "all") return true;
  const n = yoeYears(j.yoe);
  return v === "none" ? n === null : n !== null && (v === "lt3" ? n < 3 : n >= 3);  // "3 年" is 3 to 4; 4+ are gone (some "优先" ones stay)
};
// "new" = first seen after the visit before this data update; stays put when the page is reloaded
const isNew = j => !!state.newSince && j.first_seen > state.newSince;

function leftText(ms) {
  if (ms <= 0) return "已截止";
  const h = Math.floor(ms / 36e5), d = Math.floor(h / 24);
  if (d >= 1) return `剩 ${d} 天${d < 7 && h % 24 ? ` ${h % 24} 小时` : ""}`;
  return h >= 1 ? `剩 ${h} 小时` : `剩 ${Math.max(1, Math.floor(ms / 6e4))} 分钟`;
}

function deadlineHtml(j) {
  const t = closesAt(j);
  if (t === null && j.deadline_typo) return `<div class="due none" title="${esc(`机构写的截止日期 ${j.deadline_typo} 早于发布日期，应是笔误，按未注明处理`)}"><span class="left">未注明截止日期</span></div>`;
  if (t === null) return '<div class="due none" title="招聘信息没有写截止日期，科技公司大多滚动招聘、招满即止"><span class="left">未注明截止日期</span></div>';
  const ms = t - Date.now();
  const cls = ms <= 0 ? "closed" : ms <= 3 * DAY ? "urgent hot" : ms <= 7 * DAY ? "urgent" : "";
  let when;
  if (j.deadline_at) {
    const d = new Date(t);
    when = `${fMonthDay.format(d)} <span class="wk">${fWeekday.format(d)}</span> ${fTime.format(d)}`;
  } else {
    const d = new Date(j.deadline + "T00:00:00Z");
    when = `${fUtcMonthDay.format(d)} <span class="wk">${fUtcWeekday.format(d)}</span>`;
  }
  const tip = j.deadline_at
    ? `公司公布的截止时间：${fmtOrgLocal(j.deadline_at)}；这里按你的时区（${TZ}）显示`
    : `截止日期 ${j.deadline}（未注明具体时刻和时区）`;
  return `<div class="due ${cls}" title="${esc(tip)}"><span class="left">${leftText(ms)}</span>` +
    `<span class="dl">${when} 截止</span></div>`;
}

function postedText(p) {
  if (!/^\d{4}-\d\d-\d\d$/.test(p || "")) return "";
  const d = new Date(p + "T00:00:00Z");
  return (p.slice(0, 4) === String(new Date().getFullYear()) ? fUtcMonthDay : fUtcFull).format(d) + "发布";
}

// Rows for the current view: open jobs without a mark (main), or the jobs of the current tab (saved):
// marked ones, or starred ones (with their mark, if any).
function source() {
  const m = marks.all();
  if (VIEW === "main") return state.jobs.filter(j => !m[j.id]);
  const byId = new Map(state.jobs.map(j => [j.id, j]));
  if (state.tab === "starred") return Object.entries(state.starred)
    .map(([id, v]) => Object.assign({}, v.job, byId.get(id) || {}, { mark: m[id], star: v }));
  return Object.entries(m).filter(([, v]) => v.status === state.tab)
    .map(([id, v]) => Object.assign({}, v.job, byId.get(id) || {}, { mark: v }));
}
// when the job was put on the current saved.html tab (sort 「最近标记」)
const savedAt = j => (state.tab === "starred" ? j.star?.at : j.mark?.at) || "";

const query = () => ($("q")?.value || "").trim().toLowerCase();
const filtersActive = () => !!(query() || state.kind !== "all" || state.track !== "all" || region() !== "all" ||
  yoeSel() !== "all" ||
  state.orgs.size || state.quick);

// The number on each organization chip: jobs listed if that organization were picked, with every other
// filter applied (hide closed, type, quick filter, search; marked jobs are off the main list), so a chip's
// number matches what clicking it shows.
function orgCounts(rows) {
  if (!$("groups")) return;
  const n = {};
  rows.forEach(j => n[j.org] = (n[j.org] || 0) + 1);
  $("groups").querySelectorAll(".chip").forEach(c => c.querySelector(".n").textContent = n[c.dataset.org] || 0);
}

// keep: re-render at least as many rows as are on screen now (after marking a job deep in the list)
function render(keep) {
  state.starred = stars.all();
  const q = query();
  const now = Date.now();
  const openOnly = $("open")?.checked;
  const base = source().filter(j =>
    (!openOnly || isOpen(j, now)) &&
    (state.quick !== "new" || isNew(j)) &&
    (state.quick !== "starred" || state.starred[j.id]) &&
    (state.quick !== "recent" || isRecent(j, now)) &&
    (state.quick !== "soon" || closesSoon(j, now)) &&
    (state.kind === "all" || kindOf(j) === state.kind) &&
    (state.track === "all" || j.track === state.track) &&
    (region() === "all" || (j.regions || ["other"]).includes(region())) &&
    yoeOk(j) &&
    (!q || [j.title, j.title_zh, j.location, j.grade, j.unit, j.org, ORG_ZH[j.org], TRACK_ZH[j.track], j.summary,
      j.yoe, j.degree, j.salary].join(" ").toLowerCase().includes(q)));
  orgCounts(base);
  const rows = state.orgs.size ? base.filter(j => state.orgs.has(j.org)) : base;

  const sort = $("sort")?.value || "marked";
  if (sort === "deadline") rows.sort((a, b) => (closesAt(a) ?? Infinity) - (closesAt(b) ?? Infinity));
  else if (sort === "org") rows.sort((a, b) => a.org.localeCompare(b.org) || b.first_seen.localeCompare(a.first_seen));
  else if (sort === "marked") rows.sort((a, b) => savedAt(b).localeCompare(savedAt(a)));
  else rows.sort((a, b) => postedAt(b) - postedAt(a) || b.first_seen.localeCompare(a.first_seen));  // "posted"

  const want = keep ? Math.max(state.shown, PAGE) : PAGE;
  state.rows = rows;
  state.shown = 0;
  $("list").innerHTML = rows.length ? "" : emptyHtml();
  showMore(want);
  updateSavedCounts();
  updateStats();
  saveFilters();
}

function emptyHtml() {
  const clear = filtersActive() ? '<br><button class="link-btn" type="button" data-clear>清除筛选条件</button>' : "";
  if (VIEW === "main") return `<div class="empty">没有符合条件的岗位${clear}</div>`;
  const how = state.tab === "starred" ? "点「星标」即可加到这里" : `点「${state.tab === "applied" ? "已申请" : "归档"}」即可移到这里`;
  return `<div class="empty">${query() ? "没有符合搜索的岗位" : `还没有${TAB_ZH[state.tab]}的岗位。在主页的岗位上${how}。`}${clear}</div>`;
}

function hue(s) {
  let h = 0;
  for (const c of s) h = (h * 31 + c.charCodeAt(0)) % 360;
  return h;
}

function showRefresh(t) {
  if (!$("ago")) return;
  const mins = Math.max(0, Math.round((Date.now() - t) / 6e4));
  const ago = mins < 1 ? "刚刚" : mins < 60 ? `${mins} 分钟前` : mins < 48 * 60 ? `${Math.floor(mins / 60)} 小时前` : `${Math.floor(mins / 1440)} 天前`;
  $("refreshed").textContent = t.toLocaleString("zh-CN", { month: "long", day: "numeric", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }) + " 更新";
  $("ago").textContent = `${ago} · 每天美东早上 4 点自动刷新`;
  $("status").classList.toggle("stale", mins > 26 * 60);
  $("status").title = "时间按你电脑的时区显示；超过 26 小时未刷新时圆点变为橙色";
}

function actionsHtml(j) {
  const s = j.mark?.status;
  const btn = (act, icon, label, tip) =>
    `<button type="button" class="act" data-act="${act}" title="${tip}"><svg class="i"><use href="#i-${icon}"/></svg>${label}</button>`;
  const on = !!state.starred[j.id];
  const star = `<button type="button" class="act star" data-act="star" aria-pressed="${on}" title="${on
    ? "取消星标" : "加星标：岗位留在主页列表里，可用上方的「星标」筛选，也会列在「星标」页"}"><svg class="i"><use href="#i-star"/></svg>${on ? "已星标" : "星标"}</button>`;
  if (!s) return `<div class="acts">${star}${btn("applied", "check", "已申请", "标记为已申请，移到「已申请」页")}` +
    `${btn("archived", "archive", "归档", "不再关注，移到「已归档」页")}</div>`;
  return `<div class="acts">${star}${s === "archived" ? btn("applied", "check", "改为已申请", "移到「已申请」") : btn("archived", "archive", "归档", "移到「已归档」")}` +
    `${btn("restore", "undo", "移回主页", "取消标记，回到主页列表")}</div>`;
}

// pay, experience and degree as stated by the board or the job description (filled in by the daily run)
function factsHtml(j) {
  const chip = (cls, icon, label, text) =>
    text ? `<span class="${cls}"><svg class="i"><use href="#i-${icon}"/></svg>${label}：${esc(text)}</span>` : "";
  const html = chip("pay", "pay", "薪资", j.salary) + chip("yoe", "brief", "经验", j.yoe) + chip("deg", "cap", "学历", j.degree);
  return html ? `<div class="facts">${html}</div>` : "";
}

function cardHtml(j) {
  const fresh = VIEW === "main" && isNew(j);
  const metaParts = [j.grade, j.location, j.unit].filter(Boolean);
  const meta = metaParts.map(esc).join('<span class="sep">·</span>');
  const zh = j.title_zh && j.title_zh !== j.title ? `<div class="zh">${esc(j.title_zh)}</div>` : "";
  // a closed posting removed from the data (aijobs/run.py CLOSED_KEEP) already says 已截止 on the right
  const gone = VIEW === "saved" && !state.live.has(j.id) && isOpen(j, Date.now()) ? '<span class="gone">已从招聘网站下线</span>' : "";
  const marked = j.mark ? `<span class="marked ${j.mark.status}">${STATUS_ZH[j.mark.status]} ${esc(fMark.format(new Date(j.mark.at)))}</span>` : "";
  const posted = postedText(j.posted);
  return `<article class="job" data-id="${esc(j.id)}">
      <div class="main">
        <div class="eyebrow"><span class="org" style="--h:${hue(j.org)}" title="${esc(ORG_ZH[j.org] || j.org)}">${esc(j.org)}</span>${j.track ? `<span class="trk">${TRACK_ZH[j.track] || ""}</span>` : ""}${j.kind === "program" ? '<span class="trk program">项目制</span>' : ""}${fresh ? '<span class="new" title="上次访问之后新出现">新</span>' : ""}${marked}${gone}<span class="meta" title="${esc(metaParts.join(" · "))}">${meta}</span></div>
        <h3 class="title"><a href="${esc(j.url)}" target="_blank" rel="noopener">${esc(j.title)}</a></h3>
        ${zh}
        ${factsHtml(j)}
        ${j.summary ? `<p class="summary">${esc(j.summary)}</p>` : ""}
      </div>
      <div class="side">
        ${deadlineHtml(j)}
        ${posted ? `<div class="posted">${posted}</div>` : ""}
      </div>
      ${actionsHtml(j)}
    </article>`;
}

function showMore(n = PAGE) {
  const rows = state.rows, start = state.shown;
  state.shown = Math.min(rows.length, start + n);
  $("list").insertAdjacentHTML("beforeend", rows.slice(start, state.shown).map(cardHtml).join(""));
  const left = rows.length - state.shown;
  $("count").innerHTML = (VIEW === "main" && filtersActive()
    ? `筛选出 <b>${num(rows.length)}</b> 个岗位`
    : `共 <b>${num(rows.length)}</b> 个岗位`) +
    (VIEW === "main" && state.phd ? `<span class="phd-note" title="学历要求写明必须有博士学位（或在读博士）、且不接受硕士/学士或同等经验替代的岗位，不在列表里">已排除 ${num(state.phd)} 个硬性要求博士的岗位</span>` : "");
  $("clear").hidden = !filtersActive();
  $("more").hidden = !left;
  $("more").textContent = `再显示 ${Math.min(left, PAGE)} 个（还剩 ${num(left)} 个）`;
}

function updateSavedCounts() {
  const n = { starred: Object.keys(state.starred).length, applied: 0, archived: 0 };
  Object.values(marks.all()).forEach(v => n[v.status]++);
  if ($("saved-link")) $("saved-link").innerHTML =
    `<svg class="i"><use href="#i-archive"/></svg>星标 <b>${n.starred}</b><span class="sep">·</span>已申请 <b>${n.applied}</b><span class="sep">·</span>已归档 <b>${n.archived}</b>`;
  document.querySelectorAll("#tabs button").forEach(b => {
    b.querySelector(".n").textContent = n[b.dataset.v];
  });
}

// header figures: open jobs, new since the last visit, closing within 7 days (each is also a quick filter)
function updateStats() {
  if (!$("stats") || !state.jobs.length) return;
  const now = Date.now(), m = marks.all();
  const open = state.jobs.filter(j => !m[j.id] && isOpen(j, now));
  const n = { all: open.length, new: open.filter(isNew).length, recent: open.filter(j => isRecent(j, now)).length,
    soon: open.filter(j => closesSoon(j, now)).length, starred: open.filter(j => state.starred[j.id]).length };
  $("stats").querySelectorAll("button[data-v]").forEach(b => {
    const v = b.dataset.v;
    b.querySelector("b").textContent = num(n[v]);
    b.setAttribute("aria-pressed", (state.quick || "all") === v);
    b.disabled = v !== "all" && !n[v] && state.quick !== v;
  });
}

function onListClick(e) {
  if (e.target.closest("[data-clear]")) return clearFilters();
  const act = e.target.closest("[data-act]");
  if (!act) return;
  const card = act.closest(".job");
  const job = state.rows.find(j => j.id === card.dataset.id);
  if (!job) return;
  if (act.dataset.act === "star") return toggleStar(job, card);
  const before = marks.all()[job.id] || null;
  const to = act.dataset.act === "restore" ? null : act.dataset.act;
  marks.set(snapshot(job), to);
  const msg = to ? `已移到「${STATUS_ZH[to]}」` : "已移回主页";
  if (VIEW === "saved" && state.tab === "starred") {  // a starred job stays on this tab
    render(true);
    return toast(msg);
  }
  card.classList.add("leaving");
  setTimeout(() => {
    render(true);
    toast(msg, () => {
      const m = marks.all();
      if (before) m[job.id] = before; else delete m[job.id];
      marks.save(m);
      render(true);
    });
  }, reduceMotion() ? 0 : 180);
}

// A star never moves the card, unless the list shows only starred jobs and the star is taken off.
function toggleStar(job, card) {
  const on = stars.toggle(snapshot(job));
  state.starred = stars.all();
  const leaves = !on && (state.quick === "starred" || (VIEW === "saved" && state.tab === "starred"));
  const msg = on ? "已加星标" : "已取消星标";
  if (!leaves) {
    card.outerHTML = cardHtml(job);
    updateSavedCounts();
    updateStats();
    return toast(msg);
  }
  card.classList.add("leaving");
  setTimeout(() => {
    render(true);
    toast(msg, () => { stars.toggle(snapshot(job)); render(true); });
  }, reduceMotion() ? 0 : 180);
}

let toastTimer;
function toast(msg, undo) {
  let t = $("toast");
  if (!t) {
    t = document.createElement("div");
    t.id = "toast";
    t.className = "toast";
    t.setAttribute("role", "status");
    document.body.appendChild(t);
  }
  t.innerHTML = `<span>${esc(msg)}</span>${undo ? '<button type="button">撤销</button>' : ""}`;
  if (undo) t.querySelector("button").onclick = () => { undo(); t.classList.remove("show"); };
  t.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove("show"), undo ? 5000 : 2000);
}

function updateOrgLabel() {
  const n = state.orgs.size;
  $("orgs-sel").textContent = n === 0 ? "全部" : n <= 3 ? [...state.orgs].join("、") : `已选 ${n} 个`;
}

function renderOrgs(sources) {
  if (!$("groups")) return;
  const counts = {};
  state.jobs.forEach(j => counts[j.org] = (counts[j.org] || 0) + 1);
  const all = Object.keys(sources);
  const placed = new Set(GROUPS.flatMap(g => g[1]));
  const groups = GROUPS.map(([name, orgs]) => [name, orgs.filter(o => all.includes(o))])
    .concat([["其他", all.filter(o => !placed.has(o)).sort()]])
    .filter(g => g[1].length);
  const chip = o => {
    const bad = !sources[o].ok;
    const s = sources[o];
    const tip = (ORG_ZH[o] || o) + (s.fetched ? ` · 招聘网站共 ${s.fetched} 个岗位，按过滤规则保留 ${s.count} 个` : "") +
      (s.phd ? `，另有 ${s.phd} 个硬性要求博士学位的已排除` : "") +
      (bad ? " · 最近一次抓取失败：" + s.error : "");
    return `<button type="button" class="chip${bad ? " bad" : ""}" style="--h:${hue(o)}" data-org="${esc(o)}" aria-pressed="false"
      title="${esc(tip)}"><span class="d"></span>${esc(o)}<span class="n">${counts[o] || 0}</span></button>`;
  };
  $("groups").innerHTML = groups.map(([name, orgs]) =>
    `<div class="group"><div class="group-title">${esc(name)}</div><div class="chips">${orgs.map(chip).join("")}</div></div>`).join("");
  $("groups").onclick = e => {
    const b = e.target.closest(".chip"); if (!b) return;
    const o = b.dataset.org;
    state.orgs.has(o) ? state.orgs.delete(o) : state.orgs.add(o);
    b.setAttribute("aria-pressed", state.orgs.has(o));
    updateOrgLabel();
    render();
  };
  if ($("stat-orgs")) $("stat-orgs").textContent = all.length;
  const bad = all.filter(o => !sources[o].ok);
  $("alert").innerHTML = bad.length
    ? `<span class="warn" title="这些公司最近一次抓取失败，列表里显示的是它们上次成功抓到的岗位"><svg class="i"><use href="#i-warn"/></svg>${bad.map(esc).join("、")} 抓取失败</span>` : "";
}

function pressOnly(container, v) {
  container?.querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", x.dataset.v === v));
}

function segment(id, key) {
  if (!$(id)) return;
  $(id).addEventListener("click", e => {
    const b = e.target.closest("button"); if (!b) return;
    pressOnly($(id), b.dataset.v);
    state[key] = b.dataset.v;
    render();
  });
}

function clearFilters() {
  if ($("q")) $("q").value = "";
  state.kind = "all";
  state.track = "all";
  state.quick = "";
  if ($("region")) $("region").value = "all";
  if ($("yoe")) $("yoe").value = "all";
  state.orgs.clear();
  pressOnly($("kind"), "all");
  pressOnly($("track"), "all");
  $("groups")?.querySelectorAll(".chip").forEach(c => c.setAttribute("aria-pressed", "false"));
  if ($("orgs-sel")) updateOrgLabel();
  render();
}

// type, direction, region, experience, companies and sort are remembered between visits (main page only)
function saveFilters() {
  if (VIEW !== "main") return;
  store.set("filters", JSON.stringify({ kind: state.kind, track: state.track, region: region(), yoe: yoeSel(),
    orgs: [...state.orgs], sort: $("sort").value }));
}

function loadFilters(sources) {
  if (VIEW !== "main") return;
  let f = null;
  try { f = JSON.parse(store.get("filters") || "null"); } catch {}
  if (!f) return;
  if (KINDS.includes(f.kind)) { state.kind = f.kind; pressOnly($("kind"), f.kind); }
  if (TRACK_ZH[f.track] || f.track === "all") { state.track = f.track; pressOnly($("track"), f.track); }
  if ([...$("region").options].some(o => o.value === f.region)) $("region").value = f.region;
  if ($("yoe") && [...$("yoe").options].some(o => o.value === f.yoe)) $("yoe").value = f.yoe;
  (f.orgs || []).filter(o => sources[o]).forEach(o => state.orgs.add(o));
  $("groups").querySelectorAll(".chip").forEach(c => c.setAttribute("aria-pressed", state.orgs.has(c.dataset.org)));
  updateOrgLabel();
  if ([...$("sort").options].some(o => o.value === f.sort)) $("sort").value = f.sort;
}

function setupStats() {
  $("stats")?.addEventListener("click", e => {
    const b = e.target.closest("button[data-v]"); if (!b) return;
    const v = b.dataset.v === "all" || state.quick === b.dataset.v ? "" : b.dataset.v;
    state.quick = v;
    if (v === "recent") $("sort").value = "posted";
    if (v === "soon") $("sort").value = "deadline";
    render();
    const r = $("list").getBoundingClientRect();
    if (v && r.top > innerHeight * .75) $("list").scrollIntoView({ behavior: reduceMotion() ? "auto" : "smooth" });
  });
}

function setupBackup() {
  if (!$("export")) return;
  $("export").addEventListener("click", () => {
    const blob = new Blob([JSON.stringify({ marks: marks.all(), stars: stars.all() }, null, 1)],
      { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `ai-jobs-marks-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(a.href);
  });
  $("import").addEventListener("change", async e => {
    const f = e.target.files[0]; if (!f) return;
    try {
      const incoming = JSON.parse(await f.text());
      // {marks, stars}; files exported before stars existed hold the marks alone
      const both = "marks" in incoming || "stars" in incoming;
      const m = marks.all(), st = stars.all();
      let n = 0;
      for (const [id, v] of Object.entries(both ? incoming.marks || {} : incoming)) {
        if (!v || !STATUS_ZH[v.status] || !v.job) continue;
        if (!m[id] || m[id].at < v.at) { m[id] = v; n++; }
      }
      for (const [id, v] of Object.entries(both ? incoming.stars || {} : {})) {
        if (!v || !v.at || !v.job || st[id]) continue;
        st[id] = v; n++;
      }
      marks.save(m);
      stars.save(st);
      render();
      toast(`已导入 ${n} 条记录`);
    } catch {
      toast("文件格式不对，导入失败");
    }
    e.target.value = "";
  });
}

// more rows load by themselves when the end of the list comes near; back-to-top button after a long scroll
function setupScrolling() {
  if ("IntersectionObserver" in window) {
    const moreObserver = new IntersectionObserver(es => {
      if (es.some(x => x.isIntersecting) && state.shown < state.rows.length) showMore();
    }, { rootMargin: "800px 0px" });
    moreObserver.observe($("more"));
  }
  const top = $("to-top");
  if (!top) return;
  const update = () => top.classList.toggle("show", scrollY > 1000);
  addEventListener("scroll", update, { passive: true });
  update();
  top.addEventListener("click", () => scrollTo({ top: 0, behavior: reduceMotion() ? "auto" : "smooth" }));
}

// postings that still need a summary: reminder + the phrase to type in Claude Code
function showTodo() {
  if (!$("todo")) return;
  // postings whose site refused or throttled the description wait for the scheduled run (jd_wait):
  // asking by hand can't get them either, so they are only mentioned
  const open = state.jobs.filter(j => !j.summary && !j.no_jd);
  const wait = open.filter(j => j.jd_wait).length, n = open.length - wait;
  $("todo").hidden = !n;
  $("todo-n").textContent = num(n);
  $("todo-wait").textContent = wait ? `另有 ${num(wait)} 个岗位的招聘网站暂时不让读取职位描述，定时运行会自动重试。` : "";
  $("todo-cmd").onclick = async () => {
    try { await navigator.clipboard.writeText("处理 Private Sector 新岗位"); toast("已复制：处理 Private Sector 新岗位"); }
    catch { toast("复制失败，请手动输入：处理 Private Sector 新岗位"); }
  };
}

async function init() {
  if ($("tzinfo")) $("tzinfo").textContent = `时间按你的时区显示（${TZ}）`;
  try {
    const r = await fetch("data/jobs.json", { cache: "no-store" });
    const data = await r.json();
    state.jobs = data.jobs;
    state.live = new Set(data.jobs.map(j => j.id));
    state.phd = Object.values(data.sources || {}).reduce((n, s) => n + (s.phd || 0), 0);
    if (VIEW === "main") {
      // move the "new" cutoff only when the data changed, so a reload keeps today's new postings marked
      if (store.get("seenData") !== data.updated) {
        store.set("newSince", store.get("lastVisit") || "");
        store.set("seenData", data.updated);
      }
      state.newSince = store.get("newSince") || null;
      const t = new Date(data.updated);
      showRefresh(t);
      setInterval(() => showRefresh(t), 60e3);
    }
    renderOrgs(data.sources);
    loadFilters(data.sources);
    showTodo();
  } catch (e) {
    if ($("refreshed")) $("refreshed").textContent = "还没有数据，请先运行一次抓取。";
  }
  ["q", "sort", "open", "region", "yoe"].forEach(id => $(id)?.addEventListener("input", () => render()));
  segment("kind", "kind");
  segment("track", "track");
  segment("tabs", "tab");
  $("orgs-toggle")?.addEventListener("click", () => {
    const open = $("orgs-body").hidden;
    $("orgs-body").hidden = !open;
    $("orgs-toggle").setAttribute("aria-expanded", open);
  });
  $("orgs-clear")?.addEventListener("click", () => {
    state.orgs.clear();
    $("groups").querySelectorAll(".chip").forEach(c => c.setAttribute("aria-pressed", "false"));
    updateOrgLabel();
    render();
  });
  $("clear")?.addEventListener("click", clearFilters);
  $("list").addEventListener("click", onListClick);
  $("more").addEventListener("click", () => showMore());
  setupStats();
  setupBackup();
  setupScrolling();
  const tab = location.hash.slice(1);
  if (VIEW === "saved" && TAB_ZH[tab]) {
    state.tab = tab;
    pressOnly($("tabs"), tab);
  }
  render();
  if (VIEW === "main") store.set("lastVisit", new Date().toISOString());
}
init();
