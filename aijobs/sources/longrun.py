"""Longrun - formerly Magic (magic.dev/careers redirects to longrun.com/careers); Ashby public
job board (jobs.ashbyhq.com/longrun). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Longrun"


def fetch():
    return roles(ORG, ashby(ORG, "longrun"))
