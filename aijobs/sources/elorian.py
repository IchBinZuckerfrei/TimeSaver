"""Elorian - Ashby public job board (jobs.ashbyhq.com/elorian-ai-inc). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Elorian"


def fetch():
    return roles(ORG, ashby(ORG, "elorian-ai-inc"))
