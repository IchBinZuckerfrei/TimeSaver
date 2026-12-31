"""Snowflake - Ashby public job board (jobs.ashbyhq.com/snowflake). careers.snowflake.com is a
Phenom front end whose postings are the same requisitions; the Ashby API lists them all with
descriptions."""
from aijobs.boards import ashby
from scraper.boards import roles

ORG = "Snowflake"


def fetch():
    return roles(ORG, ashby(ORG, "snowflake"))
