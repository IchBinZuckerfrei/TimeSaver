"""Rystad Energy - Workable public widget API (account: rystad-energy).

The careers page (rystadenergy.com/career) embeds the Workable board apply.workable.com/rystad-energy/.
The widget endpoint returns every published job in one response (no pagination); with details=true
each job also carries its full description HTML (Rystad puts requirements and benefits inside it too).
Workable exposes no closing date. Expressions of interest / talent pools stay, marked standing."""
from scraper.boards import standing
from scraper.common import workable

ORG = "Rystad Energy"


def fetch():
    return standing(workable(ORG, "rystad-energy"))
