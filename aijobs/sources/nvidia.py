"""NVIDIA - Workday (nvidia.wd5.myworkdayjobs.com, site NVIDIAExternalCareerSite). Earlier answered a
429 challenge; read again on 2026-12-31 and it answered normally. Descriptions come from the
Workday posting JSON."""
from scraper.boards import roles
from scraper.common import workday, workday_describe as describe  # noqa: F401 (used by details.py)

ORG = "NVIDIA"


def fetch():
    return roles(ORG, workday(ORG, "nvidia.wd5.myworkdayjobs.com", "nvidia", "NVIDIAExternalCareerSite"))
