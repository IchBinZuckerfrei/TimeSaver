"""Schusterman Family Philanthropies - Greenhouse public job board
(boards.greenhouse.io/charlesandlynnschustermanfamilyphilanthropies), linked from
schusterman.org/who-we-are/careers ("Browse open positions"). The board is often empty
(0 postings on 2026-12-31); the API then answers {"jobs": []} and this returns []."""
from scraper.boards import greenhouse, roles

ORG = "Schusterman Family Philanthropies"


def fetch():
    return roles(ORG, greenhouse(ORG, "charlesandlynnschustermanfamilyphilanthropies"))
