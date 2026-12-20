# TimeSaver job tracker

Scrapers for international-organization job boards → `docs/data/jobs.json` → GitHub Pages (`docs/`).
GitHub Actions runs `python -m scraper.run` daily at 3 am New York time; the site's 「立即刷新」 button
dispatches the same workflow. Sources: one module per organization in `scraper/sources/`
(`ORG` + `fetch()`, shared adapters in `scraper/common.py`); `python -m scraper.run who unicef` tests
a few modules without writing files.

## 「处理新岗位」 (the user types this)

The user does not use a paid API key. Experience requirements, two-sentence Chinese summaries and
Chinese title translations are written by Claude Code in a session, on request:

1. `git pull` (Actions commits new data daily).
2. `python3 -m scraper.pending export` — writes `.cache/pending/jobs_NN.json`
   (`[{id, org, title, text}]`) and `.cache/pending/titles.json`.
3. For each `jobs_NN.json` write `.cache/pending/out_NN.json` = `{id: {"yoe": ..., "summary": ...}}`:
   - `yoe`: the experience requirement in Chinese **only as stated in the text** (years + the degree
     it is tied to, e.g. "至少 7 年（硕士）；学士需 9 年"); "" when the text states no number of years.
     Never infer from grade, title or outside sources.
   - `summary`: exactly two short Simplified Chinese sentences on what the role mainly does.
   Translate `titles.json` into `.cache/pending/zh_00.json` = `{title: "中文"}` (keep grade codes
   and acronyms such as P-3, UNDP as they are). Large backlogs: split across subagents.
4. `python3 -m scraper.pending apply`, check the printed counts, commit
   (`docs/data/jobs.json`, `details.json`, `zh.json`), and ask the user to push
   (`git -C <repo> push`; their credentials, not ours).

Python is 3.9 locally — keep code 3.9-compatible. Don't add bot-protection workarounds to scrapers.
