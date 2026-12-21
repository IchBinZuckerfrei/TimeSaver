"""OpenAI - Ashby public job board API (board: openai), with full descriptions and pay ranges."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "OpenAI"


def fetch():
    return roles(ORG, ashby(ORG, "openai"))
