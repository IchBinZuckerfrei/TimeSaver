"""Canva - SmartRecruiters public job board (jobs.smartrecruiters.com/canva). Watch list."""
from aijobs.boards import smartrecruiters, smartrecruiters_describe
from scraper.boards import roles

ORG = "Canva"


def fetch():
    return roles(ORG, smartrecruiters(ORG, "canva"))


def describe(j: dict) -> str:
    return smartrecruiters_describe("canva", j)
