"""K12 Coalition - UKG Ready career portal secure7.saashr.com/ta/6206026.careers (linked from
k12coalition.com/careers/). A JS app over a public JSON endpoint, read by aijobs.boards_d.ukg_ready:
title, location, division (K12 Coalition's brands: Teaching Channel, Lavinia Group, ...), no dates;
the description comes from the single-requisition endpoint."""
from aijobs.boards_d import ukg_ready, ukg_ready_describe
from scraper.boards import roles

ORG = "K12 Coalition"
COMPANY = "6206026"


def fetch():
    return roles(ORG, ukg_ready(ORG, COMPANY))


def describe(job):
    return ukg_ready_describe(job, COMPANY)
