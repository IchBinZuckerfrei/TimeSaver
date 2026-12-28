// The user's filter rules, shown at the top of each job page in <div id="rules" data-tab="un|ai">:
// that tab's rules plus the shared ones (the user's wish: each page shows only its own). Keep in step with scraper/run.py wanted() / CLOSED_KEEP,
// aijobs/roles.py and aijobs/run.py, and the DEADLINE_TZ of scraper/sources/*.py.
(function () {
  const GROUPS = [
    { tab: "", title: "通用", items: [
      "只在印度工作的岗位（同时列了印度以外地点的保留）",
      "截止超过 7 天的岗位"
    ] },
    { tab: "un", title: "国际组织", items: [
      "司机、保安岗位",
      "联合国 DESA（经社部）实习",
      "联合国 P4、P5、D1、D2 职级（P3/P4 这类区间保留）",
      "英语、中文、法语、德语以外的语言是必需的（只写「当地语言」的也算，除非工作地说中文、法语或德语；「另一种联合国正式语言」这类可用中文或法语满足的保留）",
      "硬性要求 8 年及以上工作经验（按要求最低的学历路径算，「优先」「最好」不算）",
    ] },
    { tab: "ai", title: "Private Sector", items: [
      "软件工程岗，以及机器学习 / 算法工程师和算法专家（研究工程师、应用 AI 工程师、算法研究员保留）",
      "财务、HR、招聘等职能支持岗，以及硬件岗",
      "实习（Fellowship、Residency、轮岗项目保留）",
      "硬性要求博士学位的岗位",
      "硬性要求 8 年及以上工作经验（按要求最低的学历路径算，「优先」不算）",
      "大厂（Google、Microsoft、Amazon、Apple、字节跳动、TikTok、腾讯）的非 AI 岗位（你给的关注列表里的 AI 实验室和公司不受这条限制，岗位不必和 AI 相关）",
    ] },
  ];
  const TIMES = "截止时间只写日期、没写时区时：UNHCR 按日内瓦、AIIB 按北京时间、IWMI 按印度标准时间（IST），都算当天 23:59。";
  const KEY = "rulesOpen";

  const box = document.getElementById("rules");
  if (!box) return;
  const tab = box.dataset.tab;
  const esc = s => s.replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const groups = GROUPS.filter(g => g.tab === tab).concat(GROUPS.filter(g => !g.tab));  // this page's, then shared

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
.rules-body { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: 4px 22px;
  padding: 0 14px 12px; border-top: 1px solid var(--line); }
.rules h3 { margin: 10px 0 4px; font-size: 12.5px; font-weight: 600; color: var(--accent-strong); }
.rules ul { margin: 0; padding-left: 17px; }
.rules li { margin: 3px 0; line-height: 1.5; }
.rules .times { grid-column: 1 / -1; margin: 8px 0 0; color: var(--muted); }
@media (max-width: 860px) { .rules-body { grid-template-columns: 1fr; } }`;
  document.head.appendChild(style);

  const open = localStorage.getItem(KEY) !== "0";
  box.innerHTML =
    `<details class="rules"${open ? " open" : ""}><summary>过滤规则<span>以下岗位不会出现在列表里</span></summary>` +
    `<div class="rules-body">` +
    groups.map(g => `<section><h3>${esc(g.title)}</h3><ul>${g.items.map(i => `<li>${esc(i)}</li>`).join("")}</ul></section>`).join("") +
    (tab === "un" ? `<p class="times">${esc(TIMES)}</p>` : "") + `</div></details>`;
  box.querySelector("details").addEventListener("toggle", e => localStorage.setItem(KEY, e.target.open ? "1" : "0"));
})();
