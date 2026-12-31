"""Wheelock Educational Policy Center (Boston University) - BU's staff careers, SilkRoad OnDemand
(jobs.silkroad.com/BU/External; server-rendered, 10 per page, ?SearchString= is a word search). The centre has
no jobs page. Searched for "Wheelock" and the posting pages of the hits are kept only if they name the
Wheelock Educational Policy Center. Zero now, so []. Posted date from the page; no closing date."""
from aijobs.boards_i import silkroad, silkroad_describe as describe  # noqa: F401
from scraper.boards import roles

ORG = "Wheelock Educational Policy Center"


def fetch():
    return roles(ORG, silkroad(ORG, "https://jobs.silkroad.com/BU/External", ["Wheelock"],
                               [r"Wheelock Educational Policy Center", r"\bWEPC\b"]))
