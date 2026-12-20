"""Asian Infrastructure Investment Bank - SAP SuccessFactors "Unify" career site jobs.aiib.org.

List: successfactors_unify (POST /services/recruiting/v1/jobs). The site only serves the
en_US locale (en_GB returns no jobs); dates are M/D/YY. unifiedStandardEnd matches the
"Posting End Date" on the posting pages; "[Future Opportunity]" talent-pool postings have
no end date. Grade and department are not in the list fields the adapter reads.

Closing time: the posting pages give the end date only (no time), so deadline_at stays empty.
Descriptions come from the posting page (page_describe).
"""
from scraper.common import successfactors_unify

ORG = "AIIB"


def fetch():
    return successfactors_unify(ORG, "https://jobs.aiib.org", "en_US")
