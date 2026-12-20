// Shared by index.html (all open jobs) and saved.html (applied / archived), see <body data-view>.
const $ = id => document.getElementById(id);
const VIEW = document.body.dataset.view || "main";
const ORG_ZH = {
  "UN Careers": "联合国秘书处", "UNDP": "联合国开发计划署", "UNESCO": "联合国教科文组织",
  "UNFPA": "联合国人口基金", "ILO": "国际劳工组织", "UNIDO": "联合国工业发展组织",
  "IAEA": "国际原子能机构", "IOM": "国际移民组织", "WHO": "世界卫生组织", "WFP": "世界粮食计划署",
  "ITU": "国际电信联盟", "UNFCCC": "联合国气候变化框架公约秘书处", "UNEP": "联合国环境规划署",
  "UN-Habitat": "联合国人居署", "UNITAR": "联合国训练研究所", "IMO": "国际海事组织",
  "UNHCR": "联合国难民署", "UNICEF": "联合国儿童基金会", "WTO": "世界贸易组织",
  "FAO": "联合国粮食及农业组织", "UNOPS": "联合国项目事务署", "IFAD": "国际农业发展基金",
  "WIPO": "世界知识产权组织", "WMO": "世界气象组织", "UN Women": "联合国妇女署", "UNU": "联合国大学",
  "GGGI": "全球绿色增长研究所", "GCF": "绿色气候基金", "WEF": "世界经济论坛",
  "IMF": "国际货币基金组织", "OECD": "经济合作与发展组织", "ADB": "亚洲开发银行",
  "MIT AI Risk": "MIT AI 风险项目", "Rystad Energy": "睿咨得能源",
};
const GROUPS = [
  ["联合国秘书处及下属", ["UN Careers", "UNEP", "UN-Habitat", "UNFCCC", "UNITAR", "UNU"]],
  ["联合国基金与计划署", ["UNDP", "UN Women", "UNFPA", "UNOPS", "UNICEF", "UNHCR", "WFP"]],
  ["联合国专门机构", ["UNESCO", "ILO", "UNIDO", "IAEA", "IOM", "WHO", "FAO", "IFAD", "ITU", "WMO", "WIPO", "IMO"]],
  ["经济与开发金融", ["IMF", "OECD", "ADB", "WTO"]],
  ["气候与绿色发展", ["GCF", "GGGI"]],
  ["智库、研究与企业", ["WEF", "MIT AI Risk", "Rystad Energy"]],
];
const STATUS_ZH = { applied: "已申请", archived: "已归档" };
const KINDS = ["all", "staff", "consult", "intern"];
// word boundaries that treat accented letters (é, ñ...) as letters; grade codes are case-sensitive
const RE_INTERN = /(?<![\p{L}\p{N}])(intern(ship)?s?|stage|stagiaire|pasant\p{L}*)(?![\p{L}\p{N}])|实习/iu;
const RE_INTERN_CODE = /(?<![\p{L}\p{N}])INT(?![\p{L}\p{N}])/u;
const RE_CONSULT = /(?<![\p{L}\p{N}])(consult|individual contractor)|顾问/iu;
const RE_CONSULT_CODE = /(?<![\p{L}\p{N}])(IC\/SSA|SSA|CON|CST|PSA)(?![\p{L}\p{N}])/u;
function kindOf(j) {
  const t = j.title + " " + j.grade + " " + (j.title_zh || "");
  if (RE_INTERN.test(t) || RE_INTERN_CODE.test(t)) return "intern";
  return RE_CONSULT.test(t) || RE_CONSULT_CODE.test(t) ? "consult" : "staff";
}
const PAGE = 150;
const DAY = 864e5;
const state = { jobs: [], live: new Set(), orgs: new Set(), newSince: null, rows: [], shown: 0,
  kind: "all", tab: "applied", quick: "" };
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
  get(k) { try { return localStorage.getItem(k); } catch { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch {} },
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
const closesSoon = (j, now) => { const c = closesAt(j); return c !== null && c > now && c - now <= 7 * DAY; };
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
  if (t === null) return '<div class="due none"><span class="left">未注明截止日期</span></div>';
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
    ? `机构公布的截止时间：${fmtOrgLocal(j.deadline_at)}；这里按你的时区（${TZ}）显示`
    : `截止日期 ${j.deadline}（机构未注明具体时刻和时区）`;
  return `<div class="due ${cls}" title="${esc(tip)}"><span class="left">${leftText(ms)}</span>` +
    `<span class="dl">${when} 截止</span></div>`;
}

function postedText(p) {
  if (!/^\d{4}-\d\d-\d\d$/.test(p || "")) return "";
  const d = new Date(p + "T00:00:00Z");
  return (p.slice(0, 4) === String(new Date().getFullYear()) ? fUtcMonthDay : fUtcFull).format(d) + "发布";
}

// Rows for the current view: open jobs without a mark (main), or marked jobs of the current tab (saved).
function source() {
  const m = marks.all();
  if (VIEW === "main") return state.jobs.filter(j => !m[j.id]);
  const byId = new Map(state.jobs.map(j => [j.id, j]));
  return Object.entries(m).filter(([, v]) => v.status === state.tab)
    .map(([id, v]) => Object.assign({}, v.job, byId.get(id) || {}, { mark: v }));
}

const query = () => ($("q")?.value || "").trim().toLowerCase();
const filtersActive = () => !!(query() || state.kind !== "all" || state.orgs.size || state.quick);

// keep: re-render at least as many rows as are on screen now (after marking a job deep in the list)
function render(keep) {
  const q = query();
  const now = Date.now();
  const openOnly = $("open")?.checked;
  let rows = source().filter(j =>
    (!openOnly || isOpen(j, now)) &&
    (state.quick !== "new" || isNew(j)) &&
    (state.quick !== "soon" || closesSoon(j, now)) &&
    (state.kind === "all" || kindOf(j) === state.kind) &&
    (state.orgs.size === 0 || state.orgs.has(j.org)) &&
    (!q || [j.title, j.title_zh, j.location, j.grade, j.unit, j.org, ORG_ZH[j.org], j.summary].join(" ").toLowerCase().includes(q)));

  const sort = $("sort")?.value || "marked";
  if (sort === "deadline") rows.sort((a, b) => (closesAt(a) ?? Infinity) - (closesAt(b) ?? Infinity));
  else if (sort === "org") rows.sort((a, b) => a.org.localeCompare(b.org) || b.first_seen.localeCompare(a.first_seen));
  else if (sort === "marked") rows.sort((a, b) => b.mark.at.localeCompare(a.mark.at));
  else rows.sort((a, b) => b.first_seen.localeCompare(a.first_seen));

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
  return `<div class="empty">${query() ? "没有符合搜索的岗位" : `还没有${STATUS_ZH[state.tab]}的岗位。在主页的岗位上点「${state.tab === "applied" ? "已申请" : "归档"}」即可移到这里。`}${clear}</div>`;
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
  $("ago").textContent = `${ago} · 每天美东凌晨 3 点自动刷新`;
  $("status").classList.toggle("stale", mins > 26 * 60);
  $("status").title = "时间按你电脑的时区显示；超过 26 小时未刷新时圆点变为橙色";
}

function actionsHtml(j) {
  const s = j.mark?.status;
  const btn = (act, icon, label, tip) =>
    `<button type="button" class="act" data-act="${act}" title="${tip}"><svg class="i"><use href="#i-${icon}"/></svg>${label}</button>`;
  if (!s) return `<div class="acts">${btn("applied", "check", "已申请", "标记为已申请，移到「已申请」页")}` +
    `${btn("archived", "archive", "归档", "不再关注，移到「已归档」页")}</div>`;
  return `<div class="acts">${s === "archived" ? btn("applied", "check", "改为已申请", "移到「已申请」") : btn("archived", "archive", "归档", "移到「已归档」")}` +
    `${btn("restore", "undo", "移回主页", "取消标记，回到主页列表")}</div>`;
}

function cardHtml(j) {
  const fresh = VIEW === "main" && isNew(j);
  const metaParts = [j.grade, j.location, j.unit].filter(Boolean);
  const meta = metaParts.map(esc).join('<span class="sep">·</span>');
  const zh = j.title_zh && j.title_zh !== j.title ? `<div class="zh">${esc(j.title_zh)}</div>` : "";
  const gone = j.mark && !state.live.has(j.id) ? '<span class="gone">已从招聘网站下线</span>' : "";
  const marked = j.mark ? `<span class="marked ${j.mark.status}">${STATUS_ZH[j.mark.status]} ${esc(fMark.format(new Date(j.mark.at)))}</span>` : "";
  const posted = postedText(j.posted);
  return `<article class="job" data-id="${esc(j.id)}">
      <div class="main">
        <div class="eyebrow"><span class="org" style="--h:${hue(j.org)}" title="${esc(ORG_ZH[j.org] || j.org)}">${esc(j.org)}</span>${fresh ? '<span class="new" title="上次访问之后新出现">新</span>' : ""}${marked}${gone}<span class="meta" title="${esc(metaParts.join(" · "))}">${meta}</span></div>
        <h3 class="title"><a href="${esc(j.url)}" target="_blank" rel="noopener">${esc(j.title)}</a></h3>
        ${zh}
        ${j.yoe ? `<div class="yoe"><svg class="i"><use href="#i-brief"/></svg>经验要求：${esc(j.yoe)}</div>` : ""}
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
  $("count").innerHTML = VIEW === "main" && filtersActive()
    ? `筛选出 <b>${num(rows.length)}</b> 个岗位`
    : `共 <b>${num(rows.length)}</b> 个岗位`;
  $("clear").hidden = !filtersActive();
  $("more").hidden = !left;
  $("more").textContent = `再显示 ${Math.min(left, PAGE)} 个（还剩 ${num(left)} 个）`;
}

function updateSavedCounts() {
  const n = { applied: 0, archived: 0 };
  Object.values(marks.all()).forEach(v => n[v.status]++);
  if ($("saved-link")) $("saved-link").innerHTML =
    `<svg class="i"><use href="#i-archive"/></svg>已申请 <b>${n.applied}</b><span class="sep">·</span>已归档 <b>${n.archived}</b>`;
  document.querySelectorAll("#tabs button").forEach(b => {
    b.querySelector(".n").textContent = n[b.dataset.v];
  });
}

// header figures: open jobs, new since the last visit, closing within 7 days (each is also a quick filter)
function updateStats() {
  if (!$("stats") || !state.jobs.length) return;
  const now = Date.now(), m = marks.all();
  const open = state.jobs.filter(j => !m[j.id] && isOpen(j, now));
  const n = { all: open.length, new: open.filter(isNew).length, soon: open.filter(j => closesSoon(j, now)).length };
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
  const { mark, ...snapshot } = job;
  const before = marks.all()[job.id] || null;
  const to = act.dataset.act === "restore" ? null : act.dataset.act;
  marks.set(snapshot, to);
  const msg = to ? `已移到「${STATUS_ZH[to]}」` : "已移回主页";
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
    const tip = (ORG_ZH[o] || o) + (bad ? " · 最近一次抓取失败：" + sources[o].error : "");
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
    ? `<span class="warn" title="这些机构最近一次抓取失败，列表里显示的是它们上次成功抓到的岗位"><svg class="i"><use href="#i-warn"/></svg>${bad.map(esc).join("、")} 抓取失败</span>` : "";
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
  state.quick = "";
  state.orgs.clear();
  pressOnly($("kind"), "all");
  $("groups")?.querySelectorAll(".chip").forEach(c => c.setAttribute("aria-pressed", "false"));
  if ($("orgs-sel")) updateOrgLabel();
  render();
}

// type, organizations, sort and "hide closed" are remembered between visits (main page only)
function saveFilters() {
  if (VIEW !== "main") return;
  store.set("filters", JSON.stringify({ kind: state.kind, orgs: [...state.orgs], sort: $("sort").value, open: $("open").checked }));
}

function loadFilters(sources) {
  if (VIEW !== "main") return;
  let f = null;
  try { f = JSON.parse(store.get("filters") || "null"); } catch {}
  if (!f) return;
  if (KINDS.includes(f.kind)) { state.kind = f.kind; pressOnly($("kind"), f.kind); }
  (f.orgs || []).filter(o => sources[o]).forEach(o => state.orgs.add(o));
  $("groups").querySelectorAll(".chip").forEach(c => c.setAttribute("aria-pressed", state.orgs.has(c.dataset.org)));
  updateOrgLabel();
  if ([...$("sort").options].some(o => o.value === f.sort)) $("sort").value = f.sort;
  if (typeof f.open === "boolean") $("open").checked = f.open;
}

function setupStats() {
  $("stats")?.addEventListener("click", e => {
    const b = e.target.closest("button[data-v]"); if (!b) return;
    const v = b.dataset.v === "all" || state.quick === b.dataset.v ? "" : b.dataset.v;
    state.quick = v;
    if (v === "soon") $("sort").value = "deadline";
    render();
    const r = $("list").getBoundingClientRect();
    if (v && r.top > innerHeight * .75) $("list").scrollIntoView({ behavior: reduceMotion() ? "auto" : "smooth" });
  });
}

function setupBackup() {
  if (!$("export")) return;
  $("export").addEventListener("click", () => {
    const blob = new Blob([JSON.stringify(marks.all(), null, 1)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `timesaver-marks-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(a.href);
  });
  $("import").addEventListener("change", async e => {
    const f = e.target.files[0]; if (!f) return;
    try {
      const incoming = JSON.parse(await f.text());
      const m = marks.all();
      let n = 0;
      for (const [id, v] of Object.entries(incoming)) {
        if (!v || !STATUS_ZH[v.status] || !v.job) continue;
        if (!m[id] || m[id].at < v.at) { m[id] = v; n++; }
      }
      marks.save(m);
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

// ---- manual refresh: dispatch the "Scrape jobs" workflow with the visitor's own token ----
const REPO = location.hostname.endsWith(".github.io")
  ? `${location.hostname.split(".")[0]}/${location.pathname.split("/")[1]}` : "IchBinZuckerfrei/TimeSaver";
const WORKFLOW = `https://api.github.com/repos/${REPO}/actions/workflows/scrape.yml`;
const ACTIONS_PAGE = `https://github.com/${REPO}/actions/workflows/scrape.yml`;

function gh(path, opts = {}) {
  return fetch(path, Object.assign({}, opts, { headers: {
    Accept: "application/vnd.github+json",
    Authorization: `Bearer ${store.get("ghToken")}`,
  } }));
}

function setRefreshing(text) {
  const b = $("refresh-btn");
  b.disabled = !!text;
  b.classList.toggle("busy", !!text);
  b.querySelector("span").textContent = text || "立即刷新";
}

// Poll the newest run until it finishes, then wait for Pages to publish and reload.
async function watchRun(since) {
  setRefreshing("正在抓取…");
  for (;;) {
    await new Promise(r => setTimeout(r, 20e3));
    try {
      const r = await gh(`${WORKFLOW}/runs?per_page=1&event=workflow_dispatch`);
      const run = (await r.json()).workflow_runs?.[0];
      if (!run || run.created_at < since) continue;
      if (run.status !== "completed") { setRefreshing("正在抓取…"); continue; }
      if (run.conclusion !== "success") {
        store.set("refreshSince", "");
        setRefreshing(null);
        toast("刷新失败，请到 GitHub Actions 查看");
        return;
      }
      setRefreshing("正在发布…");
      store.set("refreshSince", "");
      await new Promise(r => setTimeout(r, 60e3));  // GitHub Pages redeploy
      location.reload();
      return;
    } catch { /* network hiccup: keep polling */ }
  }
}

async function dispatchRefresh() {
  const since = new Date(Date.now() - 5e3).toISOString().slice(0, 19) + "Z";
  setRefreshing("正在启动…");
  try {
    const r = await gh(`${WORKFLOW}/dispatches`, { method: "POST", body: JSON.stringify({ ref: "main" }) });
    if (r.status === 401 || r.status === 403 || r.status === 404) {
      store.set("ghToken", "");
      setRefreshing(null);
      toast("token 无效或没有 Actions 写权限，请重新设置");
      return;
    }
    if (!r.ok) throw new Error(r.status);
    store.set("refreshSince", since);
    toast("已开始刷新，通常需要 10–20 分钟");
    watchRun(since);
  } catch {
    setRefreshing(null);
    toast("启动刷新失败，请稍后再试");
  }
}

function setupRefresh() {
  const btn = $("refresh-btn"), dlg = $("token-dialog");
  if (!btn) return;
  $("token-manual").href = ACTIONS_PAGE;
  btn.addEventListener("click", () => {
    if (store.get("ghToken")) return dispatchRefresh();
    $("token-input").value = "";
    dlg.showModal();
  });
  dlg.addEventListener("close", () => {
    const t = $("token-input").value.trim();
    if (dlg.returnValue === "save" && t) {
      store.set("ghToken", t);
      dispatchRefresh();
    }
  });
  // a refresh started earlier (page reloaded or reopened) is still followed
  const since = store.get("refreshSince");
  if (since && store.get("ghToken") && Date.now() - Date.parse(since) < 60 * 6e4) watchRun(since);
}

// postings that still need a summary: reminder + the phrase to type in Claude Code
function showTodo() {
  if (!$("todo")) return;
  const n = state.jobs.filter(j => !j.summary && !j.no_jd).length;
  $("todo").hidden = !n;
  $("todo-n").textContent = num(n);
  $("todo-cmd").onclick = async () => {
    try { await navigator.clipboard.writeText("处理新岗位"); toast("已复制：处理新岗位"); }
    catch { toast("复制失败，请手动输入：处理新岗位"); }
  };
}

async function init() {
  if ($("tzinfo")) $("tzinfo").textContent = `时间按你的时区显示（${TZ}）`;
  try {
    const r = await fetch("data/jobs.json", { cache: "no-store" });
    const data = await r.json();
    state.jobs = data.jobs;
    state.live = new Set(data.jobs.map(j => j.id));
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
  ["q", "sort", "open"].forEach(id => $(id)?.addEventListener("input", () => render()));
  segment("kind", "kind");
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
  setupRefresh();
  setupScrolling();
  if (VIEW === "saved" && location.hash === "#archived") {
    state.tab = "archived";
    pressOnly($("tabs"), "archived");
  }
  render();
  if (VIEW === "main") store.set("lastVisit", new Date().toISOString());
}
init();
