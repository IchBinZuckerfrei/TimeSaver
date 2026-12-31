"""PayPal - Eightfold career site (paypal.eightfold.ai/careers, domain paypal.com), PCSX search API,
10 postings a request. describe() reads position_details."""
from aijobs.boards_b import eightfold, eightfold_describe
from scraper.boards import roles

ORG = "PayPal"
describe = eightfold_describe


def fetch():
    return roles(ORG, eightfold(ORG, "paypal.eightfold.ai", "paypal.com"))
