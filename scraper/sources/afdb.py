"""African Development Bank vacancies, as UNjobnet reposts them (scraper/unjobnet.py): all of afdb.org,
even robots.txt, answers scripts with a Cloudflare challenge (checked 2026-12-28)."""
from scraper import unjobnet

ORG = "AfDB"


def fetch():
    return unjobnet.fetch(ORG, "AfDB", "Africa/Abidjan")
