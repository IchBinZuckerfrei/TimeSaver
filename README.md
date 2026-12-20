# TimeSaver · 国际组织岗位追踪

网站：https://ichbinzuckerfrei.github.io/TimeSaver/

GitHub Actions 每天美东时间凌晨 3 点运行一次 `python -m scraper.run`，从各机构官方招聘系统抓取在招岗位，
写入 `docs/data/jobs.json`，GitHub Pages 直接展示 `docs/`。
在仓库 Actions → "Scrape jobs" → "Run workflow" 可以手动立即刷新。

## 覆盖机构与数据来源

| 机构 | 来源 |
|---|---|
| UN Careers / UNEP / UN-Habitat | careers.un.org 公共 API（按部门拆分） |
| UNDP / UNFPA / UN Women / WMO | Oracle Recruiting Cloud（Quantum，estm.fa.em2） |
| IOM, GCF | Oracle Recruiting Cloud |
| WHO / FAO / WIPO / IAEA | Taleo |
| UNESCO / UNIDO / ITU / GCF 顾问 | SuccessFactors |
| ILO | SuccessFactors JSON API |
| WFP / UNHCR / WTO / IMF / WEF | Workday |
| UNICEF | jobs.unicef.org 搜索页 + sitemap |
| UNOPS | careers.unops.org |
| IFAD | PeopleSoft (job.ifad.org) |
| UNU | Recruitee API |
| IMO | recruit.imo.org API |
| UNITAR | unitar.org 职位公告页 |
| UNFCCC | unfccc.int（有反爬墙，经 r.jina.ai 读取；可在仓库 Secrets 设置 `JINA_API_KEY` 提高限额） |
| GGGI | Greenhouse |
| OECD | SmartRecruiters |
| ADB | adb.org |

某个来源抓取失败时，会保留它上一次成功抓到的岗位，并在网页上标红提示。

## 本地运行

```bash
pip install -r requirements.txt
python -m scraper.run              # 全部来源，写入 docs/data/jobs.json
python -m scraper.run who unicef   # 只测试这些模块（打印，不写文件）
```

新增机构：在 `scraper/sources/` 下新建模块，定义 `ORG` 和 `fetch()`，可复用
`scraper/common.py` 里的 `workday` / `oracle` / `taleo` / `successfactors` 等函数。
