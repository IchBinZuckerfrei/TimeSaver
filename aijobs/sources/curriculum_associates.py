"""Curriculum Associates - Eightfold careers site careers.curriculumassociates.com (linked from
curriculumassociates.com/about/careers). "PCSX" JSON API via aijobs.boards_d.eightfold: title,
locations, department and posted date; description from position_details."""
from aijobs.boards_d import eightfold, eightfold_describe
from scraper.boards import roles

ORG = "Curriculum Associates"
HOST = "careers.curriculumassociates.com"
DOMAIN = "curriculumassociates.com"


def fetch():
    return roles(ORG, eightfold(ORG, HOST, DOMAIN))


def describe(job):
    return eightfold_describe(job, DOMAIN)
