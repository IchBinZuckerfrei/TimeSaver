"""ClickHouse - Ashby public job board (jobs.ashbyhq.com/clickhouse). Watch list."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "ClickHouse"


def fetch():
    return roles(ORG, ashby(ORG, "clickhouse"))
