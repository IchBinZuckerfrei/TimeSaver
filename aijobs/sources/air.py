"""AIR (American Institutes for Research) - Greenhouse board americaninstitutesforresearch.

air.org/build-career-air embeds it (jobs-airdc.icims.com, the link the user gave, is the retired iCIMS
site and no longer resolves). Departments are AIR's cost-centre names ("R11 - Education Systems and
Policy", "R10 - Healthcare Innovations", ...). CALDER (the AIR-run centre for analysis of longitudinal
data in education research) has no field of its own: a posting names it only in the description text,
and none is tagged. Regional Educational Laboratory (REL) work is likewise identifiable only from
description text."""
from scraper.boards import greenhouse, roles

ORG = "AIR"


def fetch():
    return roles(ORG, greenhouse(ORG, "americaninstitutesforresearch"))
