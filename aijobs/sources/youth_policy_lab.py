"""Youth Policy Lab (University of Michigan) - U-M Careers (careers.umich.edu/search-jobs, Drupal; the list
shows the department). The lab's own site (youthpolicylab.umich.edu) answers scripts with a Cloudflare
challenge, so only careers.umich.edu is read: keyword search "Youth Policy Lab", kept when the department,
title or posting names it. The page says "There are currently no posted jobs" when nothing matches (so []);
a layout without that line or the table raises."""
from aijobs.boards_i import umich
from scraper.boards import roles

ORG = "Youth Policy Lab"


def fetch():
    return roles(ORG, umich(ORG, ["Youth Policy Lab"], [r"(?i)Youth Policy Lab"]))
