"""Genspark - AI agents; Ashby public job board (jobs.ashbyhq.com/genspark). Watch list.
genspark.ai/careers refuses automated requests; the Ashby board is read instead. Its locations
read "Japan_Tokyo", "Remote_US": the underscore becomes a comma, so the regions see "US"."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Genspark"


def fetch():
    jobs = ashby(ORG, "genspark")
    for j in jobs:
        j["location"] = j["location"].replace("_", ", ")
    return roles(ORG, jobs)
