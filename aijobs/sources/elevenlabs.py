"""ElevenLabs - Ashby public job board (jobs.ashbyhq.com/elevenlabs). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "ElevenLabs"


def fetch():
    return roles(ORG, ashby(ORG, "elevenlabs"))
