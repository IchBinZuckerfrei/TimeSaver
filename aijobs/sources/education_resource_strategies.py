"""Education Resource Strategies (ERS) - JazzHR board educationresourcestrategies.applytojob.com.

The user wrote "Education Research Strategies"; the organisation is ERS (erstrategies.org),
whose own site answered with a connection timeout from here on 2026-12-31 (DNS resolves, TCP does
not connect), so its careers page was not read; the JazzHR board is the one its postings link to.
List via aijobs.boards_c.jazzhr (title and location only); posting pages give the description."""
from aijobs.boards_c import jazzhr
from scraper.boards import roles
from scraper.common import page_describe as describe  # noqa: F401

ORG = "ERS"


def fetch():
    return roles(ORG, jazzhr(ORG, "educationresourcestrategies"))
