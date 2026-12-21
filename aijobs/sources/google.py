"""Google (incl. YouTube and other units) - Google Careers; DeepMind is its own source
(sources/deepmind.py). See aijobs/google_careers.py."""
from aijobs import google_careers

ORG = "Google"


def fetch():
    return google_careers.jobs(ORG, lambda company: company != "DeepMind")
