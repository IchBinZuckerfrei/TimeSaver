"""AI21 Labs - Comeet careers API (company E6.001; the token is public in
ai21.com/careers). Watch list."""
from aijobs.boards import comeet
from scraper.boards import roles

ORG = "AI21 Labs"


def fetch():
    return roles(ORG, comeet(ORG, "E6.001", "6E12946DC230276E13DE93708294637083708"))
