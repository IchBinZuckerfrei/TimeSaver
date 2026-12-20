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
];
const STATUS_ZH = { applied: "已申请", archived: "已归档" };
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
const PAGE = 300;
const state = { jobs: [], live: new Set(), orgs: new Set(), lastVisit: null, rows: [], shown: 0,
  kind: "all", tab: "applied" };
const TZ = Intl.DateTimeFormat().resolvedOptions().timeZone;
const fmtAt = new Intl.DateTimeFormat("zh-CN", { month: "numeric", day: "numeric", weekday: "short",
  hour: "2-digit", minute: "2-digit", hour12: false });
const fmtDay = new Intl.DateTimeFormat("zh-CN", { month: "numeric", day: "numeric", weekday: "short", timeZone: "UTC" });
const fmtMark = new Intl.DateTimeFormat("zh-CN", { year: "numeric", month: "numeric", day: "numeric" });
const fmtOrgLocal = at => {
  // "2026-12-25T23:59:00+01:00" -> "2026-12-25 23:59 (UTC+01:00)" as published by the organization
  const m = /^(\d{4}-\d\d-\d\d)T(\d\d:\d\d)(?::\d\d)?(Z|[+-]\d\d:\d\d)$/.exec(at);
  return m ? `${m[1]} ${m[2]}（UTC${m[3] === "Z" || m[3] === "+00:00" ? "" : m[3]}）` : at;
};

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

function leftText(ms) {
  if (ms <= 0) return "已截止";
  const h = Math.floor(ms / 36e5), d = Math.floor(h / 24);
  if (d >= 1) return `剩 ${d} 天${d < 7 && h % 24 ? ` ${h % 24} 小时` : ""}`;
  return h >= 1 ? `剩 ${h} 小时` : `剩 ${Math.max(1, Math.floor(ms / 6e4))} 分钟`;
}

function deadlineHtml(j) {
  const t = closesAt(j);
  if (t === null) return "";
  const ms = t - Date.now();
  const cls = ms <= 0 ? "closed" : ms <= 7 * 864e5 ? "urgent" : "";
  const when = j.deadline_at
    ? `${esc(fmtAt.format(new Date(t)))}`
    : `${esc(fmtDay.format(new Date(j.deadline + "T00:00:00Z")))} <span class="tz">（未注明时刻）</span>`;
  const tip = j.deadline_at ? `机构公布的截止时间：${fmtOrgLocal(j.deadline_at)}` : `截止日期 ${j.deadline}（机构未注明具体时刻和时区）`;
  return `<div class="${cls}" title="${esc(tip)}"><div class="dl">截止 ${when}</div><span class="left">${leftText(ms)}</span></div>`;
}

// Rows for the current view: open jobs without a mark (main), or marked jobs of the current tab (saved).
function source() {
  const m = marks.all();
  if (VIEW === "main") return state.jobs.filter(j => !m[j.id]);
  const byId = new Map(state.jobs.map(j => [j.id, j]));
  return Object.entries(m).filter(([, v]) => v.status === state.tab)
    .map(([id, v]) => Object.assign({}, v.job, byId.get(id) || {}, { mark: v }));
}

function render() {
  const q = ($("q")?.value || "").trim().toLowerCase();
  const now = Date.now();

  const openOnly = $("open")?.checked;
  let rows = source().filter(j => {
    const c = closesAt(j);
    return (!openOnly || c === null || c > now) &&
      (state.kind === "all" || kindOf(j) === state.kind) &&
      (state.orgs.size === 0 || state.orgs.has(j.org)) &&
      (!q || [j.title, j.title_zh, j.location, j.grade, j.unit, j.org, ORG_ZH[j.org], j.summary].join(" ").toLowerCase().includes(q));
  });

  const sort = $("sort")?.value || "marked";
  if (sort === "deadline") rows.sort((a, b) => (closesAt(a) ?? Infinity) - (closesAt(b) ?? Infinity));
  else if (sort === "org") rows.sort((a, b) => a.org.localeCompare(b.org) || b.first_seen.localeCompare(a.first_seen));
  else if (sort === "marked") rows.sort((a, b) => b.mark.at.localeCompare(a.mark.at));
  else rows.sort((a, b) => b.first_seen.localeCompare(a.first_seen));

  state.rows = rows;
  state.shown = 0;
  const empty = VIEW === "main" ? "没有符合条件的岗位"
    : `还没有${STATUS_ZH[state.tab]}的岗位。在主页点击岗位卡片即可标记。`;
  $("list").innerHTML = rows.length ? "" : `<div class="empty">${empty}</div>`;
  showMore();
  updateSavedCounts();
}

function hue(s) {
  let h = 0;
  for (const c of s) h = (h * 31 + c.charCodeAt(0)) % 360;
  return h;
}

function showRefresh(t) {
  if (!$("refresh")) return;
  const mins = Math.max(0, Math.round((Date.now() - t) / 6e4));
  const ago = mins < 1 ? "刚刚" : mins < 60 ? `${mins} 分钟前` : mins < 48 * 60 ? `${Math.floor(mins / 60)} 小时 ${mins % 60} 分钟前` : `${Math.floor(mins / 1440)} 天前`;
  $("refreshed").textContent = t.toLocaleString("zh-CN", { month: "long", day: "numeric", hour: "2-digit", minute: "2-digit", hour12: false });
  $("ago").textContent = `（${ago}，每天美东凌晨 3 点自动刷新）`;
  $("refresh").classList.toggle("stale", mins > 26 * 60);
  $("refresh").title = "时间按你电脑的时区显示；超过 26 小时未刷新时圆点变为橙色";
  $("refresh").hidden = false;
}

function actionsHtml(j) {
  const s = j.mark?.status;
  const btn = (act, icon, label, cls = "") =>
    `<button class="act ${cls}" data-act="${act}"><svg class="i"><use href="#i-${icon}"/></svg>${label}</button>`;
  return `<div class="actions">
    ${s !== "applied" ? btn("applied", "check", "标记为已申请", "primary") : ""}
    ${s !== "archived" ? btn("archived", "archive", "归档") : ""}
    ${s ? btn("restore", "undo", "移回主页") : ""}
    <a class="act" href="${esc(j.url)}" target="_blank" rel="noopener"><svg class="i"><use href="#i-out"/></svg>打开岗位页面</a>
  </div>`;
}

function cardHtml(j) {
  const isNew = VIEW === "main" && state.lastVisit && j.first_seen > state.lastVisit;
  const meta = [j.grade, j.location, j.unit].filter(Boolean).map(esc).join(" · ");
  const zh = j.title_zh && j.title_zh !== j.title ? `<span class="zh">${esc(j.title_zh)}</span>` : "";
  const gone = j.mark && !state.live.has(j.id) ? '<span class="gone">已从招聘网站下线</span>' : "";
  const marked = j.mark ? `<div class="marked">${STATUS_ZH[j.mark.status]} ${esc(fmtMark.format(new Date(j.mark.at)))}</div>` : "";
  return `<div class="job${isNew ? " is-new" : ""}" data-id="${esc(j.id)}" tabindex="0" aria-expanded="false">
      <div class="org" style="--h:${hue(j.org)}" title="${esc(ORG_ZH[j.org] || j.org)}">${esc(j.org)}</div>
      <div>
        <div class="title">${isNew ? '<span class="badge">NEW</span>' : ""}<a href="${esc(j.url)}" target="_blank" rel="noopener">${esc(j.title)}</a>${zh}</div>
        <div class="meta">${meta}${gone}</div>
        ${j.yoe ? `<div class="yoe"><svg class="i"><use href="#i-brief"/></svg>经验要求：${esc(j.yoe)}</div>` : ""}
        ${j.summary ? `<div class="summary">${esc(j.summary)}</div>` : ""}
      </div>
      <div class="dates">
        ${marked}
        ${deadlineHtml(j)}
        ${j.posted ? `<div>发布 ${esc(j.posted)}</div>` : ""}
      </div>
      ${actionsHtml(j)}
    </div>`;
}

function showMore() {
  const rows = state.rows, start = state.shown;
  state.shown = Math.min(rows.length, start + PAGE);
  $("list").insertAdjacentHTML("beforeend", rows.slice(start, state.shown).map(cardHtml).join(""));
  const left = rows.length - state.shown;
  const total = VIEW === "main" ? `${rows.length} / ${source().length}` : `${rows.length}`;
  $("count").textContent = `显示 ${total} 个岗位` + (left ? `（已列出前 ${state.shown} 个）` : "");
  $("more").hidden = !left;
  $("more").textContent = `再显示 ${Math.min(left, PAGE)} 个（还剩 ${left} 个）`;
}

function updateSavedCounts() {
  const n = { applied: 0, archived: 0 };
  Object.values(marks.all()).forEach(v => n[v.status]++);
  if ($("saved-link")) $("saved-link").innerHTML =
    `<svg class="i"><use href="#i-archive"/></svg>已申请 <b>${n.applied}</b> · 已归档 <b>${n.archived}</b>`;
  document.querySelectorAll("#tabs button").forEach(b => {
    b.querySelector(".n").textContent = n[b.dataset.v];
  });
}

function onListClick(e) {
  const card = e.target.closest(".job");
  if (!card) return;
  const act = e.target.closest("[data-act]");
  if (act) {
    const job = state.rows.find(j => j.id === card.dataset.id);
    const { mark, ...snapshot } = job;
    marks.set(snapshot, act.dataset.act === "restore" ? null : act.dataset.act);
    const msg = act.dataset.act === "restore" ? "已移回主页" : `已移到「${STATUS_ZH[act.dataset.act]}」`;
    card.classList.add("leaving");
    setTimeout(() => { render(); toast(msg); }, 180);
    return;
  }
  if (e.target.closest("a")) return;  // title / open links work as usual
  const open = card.getAttribute("aria-expanded") !== "true";
  $("list").querySelectorAll('.job[aria-expanded="true"]').forEach(c => c.setAttribute("aria-expanded", "false"));
  card.setAttribute("aria-expanded", open);
}

let toastTimer;
function toast(msg) {
  let t = $("toast");
  if (!t) {
    t = document.createElement("div");
    t.id = "toast";
    t.className = "toast";
    document.body.appendChild(t);
  }
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove("show"), 1800);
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
    const tip = (ORG_ZH[o] || o) + (bad ? " · 抓取失败：" + sources[o].error : "");
    return `<button class="chip${bad ? " bad" : ""}" style="--h:${hue(o)}" data-org="${esc(o)}" aria-pressed="false"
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
  const bad = all.filter(o => !sources[o].ok);
  $("alert").innerHTML = bad.length
    ? `<div class="alert"><svg class="i"><use href="#i-warn"/></svg><span>最近一次抓取失败（显示的是上次成功时的岗位）：${bad.map(esc).join("、")}</span></div>` : "";
}

function segment(id, key) {
  if (!$(id)) return;
  $(id).addEventListener("click", e => {
    const b = e.target.closest("button"); if (!b) return;
    $(id).querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", x === b));
    state[key] = b.dataset.v;
    render();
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
  $("todo-n").textContent = n;
  $("todo-cmd").onclick = async () => {
    try { await navigator.clipboard.writeText("处理新岗位"); toast("已复制：处理新岗位"); }
    catch { toast("复制失败，请手动输入：处理新岗位"); }
  };
}

async function init() {
  state.lastVisit = store.get("lastVisit");
  if ($("tzinfo")) $("tzinfo").textContent = `截止时间按你的时区显示（${TZ}）`;
  try {
    const r = await fetch("data/jobs.json", { cache: "no-store" });
    const data = await r.json();
    state.jobs = data.jobs;
    state.live = new Set(data.jobs.map(j => j.id));
    const t = new Date(data.updated);
    if ($("updated") && VIEW === "main")
      $("updated").textContent = `共 ${data.jobs.length} 个岗位，来自 ${Object.keys(data.sources).length} 个机构`;
    showRefresh(t);
    setInterval(() => showRefresh(t), 60e3);
    renderOrgs(data.sources);
    showTodo();
  } catch (e) {
    if ($("updated") && VIEW === "main") $("updated").textContent = "还没有数据，请先运行一次抓取。";
  }
  ["q", "sort", "open"].forEach(id => $(id)?.addEventListener("input", render));
  segment("kind", "kind");
  segment("tabs", "tab");
  $("orgs-toggle")?.addEventListener("click", () => {
    const open = $("orgs").dataset.open !== "true";
    $("orgs").dataset.open = open;
    $("orgs-toggle").setAttribute("aria-expanded", open);
  });
  $("orgs-clear")?.addEventListener("click", () => {
    state.orgs.clear();
    $("groups").querySelectorAll(".chip").forEach(c => c.setAttribute("aria-pressed", "false"));
    updateOrgLabel();
    render();
  });
  $("list").addEventListener("click", onListClick);
  $("list").addEventListener("keydown", e => {
    if (e.key === "Enter" && e.target.classList.contains("job")) onListClick(e);
  });
  $("more").addEventListener("click", showMore);
  setupBackup();
  setupRefresh();
  if (VIEW === "saved" && location.hash === "#archived") {
    state.tab = "archived";
    $("tabs").querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", x.dataset.v === "archived"));
  }
  render();
  if (VIEW === "main") store.set("lastVisit", new Date().toISOString());
}
init();
