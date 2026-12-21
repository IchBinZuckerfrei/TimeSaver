"""Databricks - Greenhouse public job board (job-boards.greenhouse.io/databricks). Watch list."""
from scraper.boards import greenhouse, roles

ORG = "Databricks"


def fetch():
    return roles(ORG, greenhouse(ORG, "databricks"))
