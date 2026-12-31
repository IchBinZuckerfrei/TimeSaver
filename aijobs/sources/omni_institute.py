"""OMNI Institute - Paylocity recruiting board (linked from omni.org/careers; guid
eda6a92a-98f9-4d11-bffa-12c228899fd8), read by aijobs.boards_d.paylocity (pageData JSON).
Checked 2026-12-31: no openings (Jobs: []), so the module returns [] and the job-field mapping is
untested against real data."""
from aijobs.boards_d import paylocity, paylocity_describe
from scraper.boards import roles

ORG = "OMNI Institute"
GUID = "eda6a92a-98f9-4d11-bffa-12c228899fd8"


def fetch():
    return roles(ORG, paylocity(ORG, GUID))


def describe(job):
    return paylocity_describe(job)
