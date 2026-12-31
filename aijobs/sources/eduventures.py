"""Eduventures - the higher-education research arm of Encoura (encoura.org, formerly ACT's enrollment
business). It has no careers page of its own: encoura.org/about-encoura/join-us links to Encoura's
Greenhouse board (boards.greenhouse.io/encoura), which lists every Encoura role. Only postings that
name Eduventures in the title or department are kept (a description that merely lists Eduventures
among the teams to work with does not count), so this usually returns [] (checked 2026-12-31: 11
Encoura postings, none for Eduventures)."""
from scraper.boards import greenhouse, roles

ORG = "Eduventures"


def fetch():
    jobs = greenhouse(ORG, "encoura")
    return roles(ORG, [j for j in jobs if "eduventures" in (j["title"] + " " + j["unit"]).lower()])
