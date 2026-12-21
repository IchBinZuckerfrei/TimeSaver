"""Tripo AI - made by VAST, whose careers (tripo3d.ai/careers) are on Feishu Hire (飞书招聘,
a9ihi0un9c.jobs.feishu.cn, ByteDance's hiring system: aijobs.boards.bytedance_ats). Reads the main
(experienced-hire) portal; the campus portal is not read, as for ByteDance. Ashby "vastai" is
Vast.ai, another company. Watch list."""
from aijobs.boards import bytedance_ats
from scraper.boards import roles

ORG = "Tripo AI"
HOST = "a9ihi0un9c.jobs.feishu.cn"


def fetch():
    return roles(ORG, bytedance_ats(ORG, HOST, "index", "https://%s/index/position/%%s/detail" % HOST,
                                    lang="zh-CN", portal_type=6,
                                    headers={"portal-channel": "saas-career", "portal-platform": "pc"}))
