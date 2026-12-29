// 知识库 tab: data/kb.json is hand-maintained (see CLAUDE.md, 「更新知识库申请情况」).
// programs: courses and fellowships with application facts; resources: plain links keyed by name.
const $ = id => document.getElementById(id);
const NS = "kb:";  // localStorage is shared with the other tabs on the same origin
const DAY = 864e5;
const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const key = s => String(s).toLowerCase().replace(/[^a-z0-9\u4e00-\u9fff]+/g, "");

const TRACK_ZH = { tech: "技术研究", policy: "政策与治理", general: "综合·运营·传播", founding: "创业·资助" };
const TRACK_EN = { tech: "Technical research｜技术研究", policy: "Policy & governance｜政策与治理",
  general: "Generalist / ops / comms｜综合、运营与传播" };
const STATUS_ZH = { open: "申请开放中", rolling: "滚动申请", upcoming: "即将开放", closed: "本轮已截止",
  ended: "已停办", unknown: "状态未确认", self: "随时可学" };
const AVAILABLE = new Set(["open", "rolling", "self"]);
const MARK_ZH = { applied: "已申请", archived: "已归档" };
const fMark = new Intl.DateTimeFormat("zh-CN", { month: "numeric", day: "numeric" });
// stars ({name: 1}) and applied / archived marks ({name: {status, at}}) live in this browser only, keyed by
// program name like the stars; a marked program leaves the 全部 / 可申请 lists for its own filter
const saved = {
  get(k) { try { return JSON.parse(localStorage.getItem(NS + k) || "{}") || {}; } catch (err) { return {}; } },
  set(k, v) { try { localStorage.setItem(NS + k, JSON.stringify(v)); } catch (err) { /* private mode */ } },
};

// The user's roadmap (Stage 0–3 × track), names and Chinese notes as in the original list.
// Each item: [name in kb.json, Chinese note]. g = sub-heading inside a track.
const ROADMAP = [
  { n: 0, title: "Stage 0 — Do something now｜立即行动", sub: "No gate; start this week｜无准入门槛，本周即可开始", tracks: {
    tech: [
      { items: [["Apart Research Hackathons", "AI 安全研究黑客松"]] },
      { g: "Self-study｜自主学习", items: [["AI Safety Atlas", "免费 AI 安全在线教材"], ["ARENA Curriculum", "AI 安全技术课程大纲"],
        ["ARENA Learning Materials", "深度学习、模型可解释性、强化学习、LLM 评估等免费教材"]] },
      { g: "Join a local university group｜加入当地大学 AI 安全社群", items: [["AI Safety Communities", "AI 安全社群及资源目录"]] },
    ],
    policy: [
      { ref: "以下是原图中三类活动的参考资源，并非指定项目。" },
      { g: "Reading groups｜政策与治理读书小组", items: [["AI Safety Atlas", ""], ["BlueDot Impact Courses", ""]] },
      { g: "Respond to a real policy consultation｜参与实际政策征询", items: [["Regulations.gov", "美国联邦政府政策公众意见征询"],
        ["EU Have Your Say", "欧盟政策意见征询平台"]] },
      { g: "Policy sprints｜短期政策研究项目", items: [["Apart Research Sprints", "部分项目涉及技术治理"], ["AI Safety Opportunities", "寻找相关活动"]] },
    ],
    general: [
      { g: "Write in public｜公开写作", items: [["Substack", ""], ["Effective Altruism Forum", ""]] },
      { g: "Run a local event｜组织本地活动", items: [["AI Safety Communities", ""]] },
      { g: "Career advising｜职业规划咨询", items: [["80,000 Hours career advising", "80,000 Hours — 高影响力职业规划"],
        ["Probably Good", "免费一对一职业咨询"], ["Successif", "面向有工作经验人士的 AI 安全职业转型咨询"],
        ["HIP – High Impact Professionals", "在职专业人士职业发展"], ["AI Safety Advisors Directory", "AI 安全职业咨询机构汇总"]] },
    ] } },
  { n: 1, title: "Stage 1 — Foundations｜基础阶段", sub: "Structured intro, low bar｜结构化入门学习，门槛较低", tracks: {
    tech: [{ items: [["BlueDot AISF — Alignment", "AI 对齐基础课程；也可查看新版 BlueDot 课程目录"], ["ML4Good — Technical Track", "AI 安全技术训练营"],
      ["Iliad Intensive", "数学导向的 AI 对齐强化课程"], ["BASE — Technical AI Safety Training", "AI 安全技术研究培训"]] }],
    policy: [{ items: [["BlueDot — Frontier AI Governance", "前沿 AI 治理课程"], ["AI Safety Collab", "AI 安全协作课程平台"],
      ["ML4Good — Governance and Strategy", "AI 治理与战略训练营"], ["BASE — AI governance", "AI 治理与负责任 AI 人才培养（机构入口）"]] }],
    general: [{ items: [["BlueDot Context Week", "AI 安全背景知识学习周"], ["Lens Academy", "AI 风险、AI 安全及未来发展课程"],
      ["Introduction to Cooperative AI", "合作型人工智能入门课程"], ["Global Challenges Project (Kairos)", "全球挑战与 AI 安全工作坊"],
      ["Lateral Workshop", "面向有工作经验人士的 AI 安全职业转型工作坊"]] }],
  } },
  { n: 2, title: "Stage 2 — Mentored / first research｜导师指导与初步研究", sub: "Some context; a real project｜具备一定背景知识，参与实际项目", tracks: {
    tech: [{ items: [["SPAR (Kairos)", "AI 安全、政策与治理远程导师指导项目"], ["ARENA", "AI 对齐研究工程师加速培训项目"],
      ["LASR Labs", "伦敦 AI 安全研究项目"], ["ERA:AI", "剑桥 AI 安全与治理研究项目"], ["Pivotal Research", "AI 安全研究 Fellowship"],
      ["CBAI Summer Research Fellowship", "剑桥／波士顿 AI 对齐研究项目"], ["Global AI Safety Fellowship", "全球 AI 安全研究 Fellowship"],
      ["MARS", "兼职、混合形式的 AI 安全导师指导研究项目"], ["AI Safety Camp", "线上兼职 AI 安全研究营"]] }],
    policy: [{ items: [["GovAI Fellowship", "AI 治理与政策研究 Fellowship"], ["Talos Fellowship (EU)", "欧洲 AI 治理人才培养与岗位安置项目"],
      ["FAS Policy Entrepreneurship Fellowship", "美国科学家联合会 AI 安全政策创新项目"],
      ["Arcadia Impact — AI Governance Taskforce", "远程兼职 AI 治理政策研究项目"], ["ERA:AI — Governance Track", "剑桥 AI 治理研究方向"],
      ["CAIS AI and Society Fellowship", "AI 与社会研究 Fellowship"], ["MATS — Policy and Governance Track", "AI 政策与治理研究方向"],
      ["AI Safety Asia (AISA)", "东南亚 AI 安全与治理人才培养（原图项目的可能对应机构）"]] }],
    general: [{ items: [["Generator Residency", "AI 安全综合型人才驻留项目"], ["Tarbell Fellowship", "AI 新闻报道 Fellowship"],
      ["Frame Fellowship", "AI 公共传播与内容创作者加速项目"], ["Pathfinder Fellowship (Kairos)", "大学 AI 安全社群建设与领导力项目"],
      ["Gen Stream", "AI 安全综合型人才短期实践项目"]] }],
  } },
  { n: 3, title: "Stage 3 — Frontier｜前沿阶段", sub: "Competitive, usually full-time｜竞争激烈，通常为全职项目", tracks: {
    tech: [{ items: [["MATS — ML Alignment & Theory Scholars", "机器学习对齐与理论研究项目"], ["Neel Nanda Stream", "机制可解释性研究方向"],
      ["Anthropic Fellows Program", "Anthropic AI 安全研究 Fellowship"], ["OpenAI Safety Fellowship", "OpenAI AI 安全研究 Fellowship"],
      ["Astra Fellowship (Constellation)", "AI 安全与治理前沿研究项目"], ["CHAI Research Fellowship", "加州大学伯克利分校人类兼容人工智能研究项目"],
      ["PIBBSS Fellowship", "跨学科智能原理与 AI 安全研究项目"], ["Iliad Fellowship", "AI 对齐应用数学研究项目"]] }],
    policy: [{ items: [["Horizon Fellowship", "华盛顿特区新兴技术公共政策岗位安置项目"], ["RAND TASP Fellowship", "兰德公司技术与安全政策研究项目（历史项目入口）"],
      ["IAPS — AI Policy Fellowship", "AI 政策与战略研究所 Fellowship"], ["Institute for Law & AI — Seasonal Fellowships", "人工智能法律与政策研究项目"],
      ["TechCongress", "美国科技政策人才项目"], ["Congressional Innovation Fellowship", "美国国会科技创新 Fellowship"],
      ["AI Security Fellowship", "AI 安全政策 Fellowship"], ["Navigators Incubator", "AI 治理孵化器（暂未确认官方网站）"]] }],
    general: [{ g: "Real jobs / founding / grantmaking｜正式就业、创业与项目资助", items: [["80,000 Hours Job Board", "高影响力职业招聘"],
      ["Coefficient Giving", "公益项目资助"], ["Manifund", "项目资助平台"], ["Catalyze Impact", "AI 安全创业孵化器"],
      ["Seldon Lab", "AI 安全技术创业孵化项目"], ["Constellation Incubator", "AI 安全机构与创业项目孵化器"],
      ["BlueDot Incubator Week", "AI 安全创业孵化周"]] }],
  } },
];
// plain link lists; [name, user's Chinese note]
const LISTS = {
  "news-list": [["‘Humanizer’ tool can erase signs of AI-written text — alarming scientists", "Nature"],
    ["Perplexity Guardian", ""], ["Stanford AI Index 2026", ""]],
  "labs-list": [["Columbia AI safety research lab", ""], ["Lisbon AI Safety Hub Fellowship", ""]],
  "dirs-list": [["AISafety.com", "AI 安全综合资源、招聘、课程、社群及资助"], ["AI Safety Database", "Fellowship、研究项目和活动"],
    ["AI Safety Initiative", "Fellowship 汇总及申请截止日期"], ["AI Safety Guide", "工作、研究、志愿者与职业转型机会"],
    ["80,000 Hours — AI", "AI 安全职业路径规划"], ["Emerging Tech Policy", "新兴技术政策职业发展"],
    ["Kairos", "AI 安全研究、培训和社群建设"], ["Lisbon AI Safety Hub Resources", "AI 安全课程、治理与研究资源"],
    ["How to Get into AI Safety in Three Months", "三个月进入 AI 安全领域的行动指南"]],
  "arxiv-list": [["arXiv:2605.04808", ""], ["arXiv:2611.08438", ""]],
  "bench-list": [["ImpactBench", "MIT Media Lab"], ["Flourishing AI Benchmark", ""], ["HumaneBench", ""], ["EQ-Bench", ""], ["Spiral-Bench", ""]],
};

const state = { view: "apply", track: "all", stage: "all", avail: "all", programs: [], people: [], byKey: {}, res: {},
  starred: saved.get("starred"), marks: saved.get("marks") };

const today = () => { const d = new Date(); d.setHours(0, 0, 0, 0); return d; };
const daysLeft = p => p.deadline ? Math.round((new Date(p.deadline + "T00:00:00") - today()) / DAY) : null;
// a stated deadline that has passed means the round is closed, whatever the file says
function statusOf(p) {
  const d = daysLeft(p);
  if (d != null && d < 0 && (p.status === "open" || p.status === "upcoming")) return "closed";
  return p.status || "unknown";
}
const find = name => state.byKey[key(name)] || state.res[key(name)] || null;
const link = (name, url) => url ? `<a href="${esc(url)}" target="_blank" rel="noopener">${esc(name)}</a>` : `<span class="nolink">${esc(name)}</span>`;
function pill(p) {
  if (!p || !("status" in p) || !p.stage && p.stage !== 0) return "";
  if (p.phd_required) return '<span class="pill phd">必须博士</span>';
  const s = statusOf(p), d = daysLeft(p);
  return `<span class="pill ${s}">${STATUS_ZH[s]}${s === "open" && d != null ? ` · ${d} 天` : ""}</span>`;
}

function renderLists() {
  for (const [id, items] of Object.entries(LISTS)) {
    $(id).innerHTML = items.map(([name, zh]) => {
      const r = find(name) || {};
      const desc = [zh, r.zh].filter(Boolean).join(" — ");
      const extra = [r.status && typeof r.status === "string" && !STATUS_ZH[r.status] ? "申请情况：" + r.status : "",
        r.rounds ? "申请情况：" + r.rounds : "", r.eligibility ? "资格：" + r.eligibility : "", r.note].filter(Boolean).join(" ｜ ");
      return `<li>${link(r.title || name, r.url)}${pill(r)}${desc ? `<span class="d">${esc(desc)}</span>` : ""}${extra ? `<span class="s">${esc(extra)}</span>` : ""}</li>`;
    }).join("");
  }
}

function renderRoadmap() {
  $("roadmap-body").innerHTML = ROADMAP.map(st => `<div class="stage">
    <div class="stage-head"><b>${esc(st.title)}</b><span>${esc(st.sub)}</span></div>
    <div class="stage-cols">${["tech", "policy", "general"].map(t => `<div class="stage-col"><h4>${esc(TRACK_EN[t])}</h4>${
      (st.tracks[t] || []).map(grp => (grp.ref ? `<p class="ref">${esc(grp.ref)}</p>` : "") + (grp.g ? `<h4>${esc(grp.g)}</h4>` : "") +
        (grp.items ? "<ul>" + grp.items.map(([name, zh]) => {
          const r = find(name) || {};
          const extra = !("stage" in r) && r.status ? r.status : "";
          return `<li>${link(name, r.url)}${pill(r)}<span class="d">${esc([zh, extra].filter(Boolean).join(" ｜ "))}</span></li>`;
        }).join("") + "</ul>" : "")).join("")
    }</div>`).join("")}</div></div>`).join("");
}

// ---- researchers: background (current role, earlier roles, education) by direction ----
const PGROUPS = ["对齐科学与训练", "可解释性", "红队与安全防护", "控制 / 监控与审计评测", "联创与安全统筹", "价值观 / 宪法与哲学"];
function renderPeople() {
  const a = (url, t) => url ? `<a href="${esc(url)}" target="_blank" rel="noopener">${t}</a>` : "";
  const ul = (h, xs) => xs && xs.length ? `<h5>${h}</h5><ul>${xs.map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : "";
  $("people-body").innerHTML = PGROUPS.map(g => `<div class="pgroup">${esc(g)}</div><div class="pcards">${
    state.people.filter(p => p.group === g).map(p => `<div class="pcard">
      <div class="pn"><b>${esc(p.name)}</b>${a(p.x && "https://x.com/" + p.x, "X")}${a(p.linkedin, "LinkedIn")}${a(p.site, "主页")}</div>
      <p class="now">${esc(p.now || [p.org, p.role].filter(Boolean).join(" · ") || "现任职务未能核实")}</p>
      ${p.known_for ? `<p class="for">${esc(p.known_for)}</p>` : ""}${ul("过往经历", p.past)}${ul("教育", p.education)}
      ${p.bio_note ? `<p class="caveat">${esc(p.bio_note)}</p>` : ""}</div>`).join("")}</div>`).join("");
}

function renderToc() {
  for (const v of ["info", "know"]) {
    const hs = [...$("v-" + v).querySelectorAll("h2[id]")];
    $("toc-" + v).innerHTML = hs.map(h => `<a href="#${v}/${h.id}">${esc(h.textContent.split("｜").pop())}</a>`).join("");
  }
}

// ---- 课程 / 申请 lists ----
function rows() {
  const q = $("q").value.trim().toLowerCase();
  let list = state.programs.filter(p => p.section === state.view && !p.phd_required);
  if (state.track !== "all") list = list.filter(p => p.track === state.track);
  if (state.stage !== "all") list = list.filter(p => String(p.stage) === state.stage);
  const mark = p => state.marks[p.name] && state.marks[p.name].status;
  if (state.avail === "starred") list = list.filter(p => state.starred[p.name]);
  else if (MARK_ZH[state.avail]) list = list.filter(p => mark(p) === state.avail);
  else list = list.filter(p => !mark(p));
  if (state.avail === "open") list = list.filter(p => AVAILABLE.has(statusOf(p)));
  if (q) list = list.filter(p => Object.values(p).join(" ").toLowerCase().includes(q));
  const rank = p => { const s = statusOf(p), d = daysLeft(p);
    return s === "open" ? (d == null ? 500 : d) : s === "rolling" ? 600 : s === "self" ? 650 : s === "upcoming" ? 700 : s === "closed" ? 800 : 900; };
  const sort = $("sort").value;
  if (MARK_ZH[state.avail] && sort === "deadline")  // most recently marked first
    return list.sort((a, b) => state.marks[b.name].at.localeCompare(state.marks[a.name].at));
  list.sort((a, b) => sort === "name" ? a.name.localeCompare(b.name)
    : sort === "stage" ? a.stage - b.stage || rank(a) - rank(b) : rank(a) - rank(b) || a.stage - b.stage);
  return list;
}

function cardHtml(p) {
  const s = statusOf(p), d = daysLeft(p);
  const h = [...(p.org || p.name)].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 360, 7);
  const meta = [p.location, p.duration].filter(Boolean).map(esc).join('<span class="sep">·</span>');
  const row = (k, v, cls) => v ? `<dt>${k}</dt><dd${cls ? ` class="${cls}"` : ""}>${esc(v)}</dd>` : "";
  const urgent = s === "open" && d != null && d <= 14;
  const dl = p.deadline && d >= 0 ? `<span class="dl">${esc(p.deadline)} 截止</span>` : "";
  const m = state.marks[p.name];
  const marked = m ? `<span class="marked ${m.status}">${MARK_ZH[m.status]} ${esc(fMark.format(new Date(m.at)))}</span>` : "";
  return `<article class="job" style="--h:${h}">
  <div class="main">
    <div class="eyebrow"><span class="org">${esc(p.org || p.name)}</span><span class="stg">Stage ${p.stage}</span><span class="trk">${TRACK_ZH[p.track] || ""}</span>${marked}<span class="meta">${meta}</span></div>
    <h3 class="title"><a href="${esc(p.url || p.apply_url || "#")}" target="_blank" rel="noopener">${esc(p.name)}</a></h3>
    <div class="zh">${esc(p.zh || "")}</div>
    <div class="facts">${p.yoe ? `<span class="yoe"><svg class="i"><use href="#i-brief"/></svg>${esc(p.yoe)}</span>` : ""}${
      p.degree ? `<span class="deg"><svg class="i"><use href="#i-cap"/></svg>${esc(p.degree)}</span>` : ""}${
      p.cost_stipend ? `<span class="pay"><svg class="i"><use href="#i-pay"/></svg>${esc(p.cost_stipend)}</span>` : ""}</div>
    ${p.summary ? `<p class="summary">${esc(p.summary)}</p>` : ""}
    <dl class="rows">${row("资格", p.eligibility || (p.section === "apply" || p.stage > 0 ? "官网未写明资格要求" : ""))}${row("申请情况", p.rounds)}${row("备注", p.note, "caveat")}</dl>
  </div>
  <div class="side"><div class="due"><span class="left ${urgent ? "urgent" : s}">${STATUS_ZH[s]}${s === "open" && d != null ? `，还剩 ${d} 天` : ""}</span>${dl}</div>
    ${p.apply_url && p.apply_url !== p.url ? `<a class="apply" href="${esc(p.apply_url)}" target="_blank" rel="noopener">申请入口 ↗</a>` : ""}</div>
  ${actsHtml(p)}
</article>`;
}

function actsHtml(p) {
  const n = esc(p.name), s = state.marks[p.name] && state.marks[p.name].status, on = !!state.starred[p.name];
  const btn = (act, icon, label, tip) =>
    `<button class="act" type="button" data-act="${act}" data-name="${n}" title="${tip}"><svg class="i"><use href="#i-${icon}"/></svg>${label}</button>`;
  const star = `<button class="act star" type="button" data-act="star" data-name="${n}" aria-pressed="${on}" title="${on ? "取消星标" : "加星标：项目留在列表里，可用「星标」筛选"}"><svg class="i"><use href="#i-star"/></svg>${on ? "已星标" : "星标"}</button>`;
  if (!s) return `<div class="acts">${star}${btn("applied", "check", "已申请", "标记为已申请，移到「已申请」")}${btn("archived", "archive", "归档", "不再关注，移到「已归档」")}</div>`;
  return `<div class="acts">${star}${s === "archived" ? btn("applied", "check", "改为已申请", "移到「已申请」") : btn("archived", "archive", "归档", "移到「已归档」")}` +
    `${btn("restore", "undo", "移回列表", "取消标记，回到全部项目")}</div>`;
}

function emptyHtml() {
  if ($("q").value.trim() || !MARK_ZH[state.avail] && state.avail !== "starred") return '<div class="empty">没有符合条件的项目</div>';
  const how = state.avail === "starred" ? "点「星标」" : `点「${state.avail === "applied" ? "已申请" : "归档"}」`;
  return `<div class="empty">还没有${state.avail === "starred" ? "星标" : MARK_ZH[state.avail]}的${state.view === "courses" ? "课程" : "项目"}。在「全部状态」里的项目上${how}即可。</div>`;
}

// counts on the 星标 / 已申请 / 已归档 buttons (this view), and the open figure in the header without marked programs
function updateCounts() {
  const all = state.programs.filter(p => p.section === state.view && !p.phd_required);
  const n = { starred: all.filter(p => state.starred[p.name]).length };
  for (const k in MARK_ZH) n[k] = all.filter(p => state.marks[p.name] && state.marks[p.name].status === k).length;
  for (const b of $("avail").children) if (b.dataset.v in n)
    b.innerHTML = `${b.dataset.label}${n[b.dataset.v] ? `<span class="n">${n[b.dataset.v]}</span>` : ""}`;
  $("n-open").textContent = state.programs.filter(p => !p.phd_required && !state.marks[p.name] && ["open", "rolling"].includes(statusOf(p))).length;
}

function renderList() {
  const list = rows();
  const all = state.programs.filter(p => p.section === state.view);
  const phd = all.filter(p => p.phd_required);
  $("list").innerHTML = list.length ? list.map(cardHtml).join("") : emptyHtml();
  updateCounts();
  $("count").innerHTML = `<b>${list.length}</b> 个${state.view === "courses" ? "课程 / 自学资源" : "申请项目"}`;
  $("phd-note").title = phd.map(p => `${p.name}：${p.degree}`).join("\n");
  $("phd-note").textContent = phd.length ? `已排除 ${phd.length} 个必须博士的项目：${phd.map(p => p.name).join("、")}` : "没有必须博士的项目";
  const stages = [...new Set(all.map(p => p.stage))].sort();
  $("stage").innerHTML = ['<button type="button" data-v="all">全部阶段</button>']
    .concat(stages.map(n => `<button type="button" data-v="${n}">Stage ${n}</button>`)).join("");
  if (state.stage !== "all" && !stages.includes(+state.stage)) state.stage = "all";
  for (const id of ["track", "stage", "avail"])
    for (const b of $(id).children) b.setAttribute("aria-pressed", b.dataset.v === state[id]);
}

function show(view, anchor) {
  state.view = view;
  $("v-info").hidden = view !== "info";
  $("v-know").hidden = view !== "know";
  $("v-list").hidden = view !== "courses" && view !== "apply";
  for (const b of $("views").querySelectorAll("button")) b.setAttribute("aria-pressed", b.dataset.v === view);
  if (!$("v-list").hidden) renderList();
  const el = anchor && $(anchor);
  if (el) el.scrollIntoView();
}
function route() {
  const [v, a] = location.hash.slice(1).split("/");
  show(["info", "know", "courses", "apply"].includes(v) ? v : "apply", a);
}

$("views").addEventListener("click", e => { const b = e.target.closest("button"); if (b) location.hash = b.dataset.v; });
for (const id of ["track", "stage", "avail"]) $(id).addEventListener("click", e => {
  const b = e.target.closest("button"); if (!b) return; state[id] = b.dataset.v; renderList(); });
$("q").addEventListener("input", renderList);
$("sort").addEventListener("change", renderList);
$("list").addEventListener("click", e => {
  const b = e.target.closest("[data-act]"); if (!b) return;
  const n = b.dataset.name, act = b.dataset.act;
  if (act === "star") {
    if (state.starred[n]) delete state.starred[n]; else state.starred[n] = 1;
    saved.set("starred", state.starred);
    renderList();
    return toast(state.starred[n] ? "已加星标" : "已取消星标");
  }
  const before = state.marks[n] || null;
  if (act === "restore") delete state.marks[n]; else state.marks[n] = { status: act, at: new Date().toISOString() };
  saved.set("marks", state.marks);
  renderList();
  toast(act === "restore" ? "已移回列表" : `已移到「${MARK_ZH[act]}」`, () => {
    if (before) state.marks[n] = before; else delete state.marks[n];
    saved.set("marks", state.marks);
    renderList();
  });
});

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
window.addEventListener("hashchange", route);
window.addEventListener("scroll", () => $("to-top").classList.toggle("show", scrollY > 600), { passive: true });
$("to-top").addEventListener("click", () => scrollTo({ top: 0, behavior: "smooth" }));

fetch("data/kb.json", { cache: "no-cache" }).then(r => r.json()).then(d => {
  state.programs = d.programs;
  state.people = d.people || [];
  for (const p of d.programs) state.byKey[key(p.name)] = p;
  for (const [name, r] of Object.entries(d.resources)) state.res[key(name)] = r;
  const live = d.programs.filter(p => !p.phd_required);
  $("n-info").textContent = Object.keys(d.resources).length;
  $("n-know").textContent = $("v-know").querySelectorAll("h2").length;
  $("n-courses").textContent = live.filter(p => p.section === "courses").length;
  $("n-apply").textContent = live.filter(p => p.section === "apply").length;
  $("n-open").textContent = live.filter(p => !state.marks[p.name] && ["open", "rolling"].includes(statusOf(p))).length;
  $("refreshed").textContent = `申请情况核查于 ${d.updated}`;
  $("ago").textContent = "· 手动整理，不随每日抓取更新";
  $("checked").textContent = "资格与日期只按官网原文整理，以官网为准";
  renderLists(); renderPeople(); renderRoadmap(); renderToc(); route();
}).catch(() => { $("refreshed").textContent = "数据加载失败"; });
