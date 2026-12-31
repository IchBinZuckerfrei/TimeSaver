"""3ie (International Initiative for Impact Evaluation) - 3ieimpact.org/careers links to its
Salesforce recruiting site (fRecruit, 3ieinternational.my.salesforce-sites.com/careers). The
Visualforce list page is server-rendered: one table row per vacancy (name, employment type, work
location, "Applications Close Date" like "Jan 10, 2027") linking to fRecruit__ApplyJob?vacancyNo=VNnnn,
whose page is the description. Pagination is an AJAX postback; the page says "Page 1 of 1" at the
time of writing, so fetch raises if there is ever more than one page (the list would be cut)."""
import re
from urllib.parse import parse_qs, urlparse

from scraper.boards import roles
from scraper.common import get, iso_date, job, page_describe, soup, text

ORG = "3ie"
HOST = "https://3ieinternational.my.salesforce-sites.com"
LIST = HOST + "/careers/fRecruit__ApplyJobList?portal=3ie"


def fetch():
    s = soup(get(LIST).text)
    if not s.find(string=re.compile(r"Current vacancies")):
        raise RuntimeError("3ie: vacancy list layout changed")
    m = re.search(r"Page\s+\d+\s+of\s+(\d+)", text(s))
    if m and int(m.group(1)) > 1:
        raise RuntimeError("3ie: the vacancy list has %s pages, only the first is read" % m.group(1))
    out = []
    for tr in s.select("tr.dataRow"):
        a = tr.find("a", href=True)
        tds = [text(td) for td in tr.find_all("td")]
        if not a or len(tds) < 4:
            continue
        vn = parse_qs(urlparse(a["href"]).query).get("vacancyNo", [a["href"]])[0]
        out.append(job(ORG, vn, text(a), HOST + a["href"], location=tds[2], grade=tds[1],
                       deadline=iso_date(tds[3])))
    return roles(ORG, out)


describe = page_describe
