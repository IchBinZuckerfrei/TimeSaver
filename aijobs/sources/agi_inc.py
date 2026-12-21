"""AGI Inc - Ashby public job board (jobs.ashbyhq.com/agi-inc). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "AGI Inc"


def fetch():
    return roles(ORG, ashby(ORG, "agi-inc"))
