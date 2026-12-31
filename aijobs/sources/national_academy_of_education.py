"""National Academy of Education - own careers page (naeducation.org/careers/), no ATS: "We post every
staff opening on this page". On 2026-12-31 it said "We are not accepting applications at this time",
so the module returns [] while the page says so and raises when it does not (an opening now exists and
the module must be adapted to its layout, which has not been seen). Fellowships (NAEd/Spencer) are not
jobs and are not read."""
from scraper.common import get, text, soup

ORG = "National Academy of Education"
PAGE = "https://naeducation.org/careers/"


def fetch():
    t = text(soup(get(PAGE).text))
    if "Careers Opening Notification" not in t:
        raise RuntimeError("NAEd careers page layout changed: " + PAGE)
    if "not accepting applications at this time" in t:
        return []
    raise RuntimeError("NAEd careers page no longer says 'not accepting applications'; "
                       "adapt aijobs/sources/national_academy_of_education.py")
