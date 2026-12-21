"""Google DeepMind - its roles are on Google Careers (company=DeepMind); deepmind.google/careers
links there. See aijobs/google_careers.py."""
from aijobs import google_careers

ORG = "Google DeepMind"


def fetch():
    return google_careers.jobs(ORG, lambda company: company == "DeepMind")
