"""Project Evident - JazzHR board projectevident.applytojob.com (linked from projectevident.org/about/careers/,
whose own page also lists older postings that the board no longer has; the board is authoritative).
Server-rendered list via aijobs.boards_d.jazzhr: title and location only, no dates; the posting page
is the description."""
from aijobs.boards_d import jazzhr, jazzhr_describe
from scraper.boards import roles

ORG = "Project Evident"


def fetch():
    return roles(ORG, jazzhr(ORG, "projectevident"))


def describe(job):
    return jazzhr_describe(job)
