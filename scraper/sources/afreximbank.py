"""African Export-Import Bank (Afreximbank) - Workable public widget API (account: afreximbank).

The careers board apply.workable.com/afreximbank also carries roles at Afreximbank-sponsored
entities (FEDA/FIM, PAPSS, AQAC); Workable's department field names the entity and becomes unit.
One response with every published job and its full description (details=true).
Workable exposes no closing date. Expressions of interest / talent pools stay, marked standing."""
from scraper.boards import standing
from scraper.common import workable

ORG = "Afreximbank"


def fetch():
    return standing(workable(ORG, "afreximbank"))
