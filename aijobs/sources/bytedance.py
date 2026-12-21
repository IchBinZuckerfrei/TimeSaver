"""ByteDance (字节跳动) - its own hiring system at jobs.bytedance.com, read twice: the global site
(website-path "en", ~1,300 roles, English) and the China experienced-hire site (社招, "society",
~9,400 roles, Chinese titles and categories). TikTok is its own source (sources/tiktok.py).
China campus hiring (校招, ~6,300 roles) is not read. See aijobs/boards.bytedance_ats."""
from aijobs.boards import bytedance_ats

ORG = "ByteDance"
HOST = "jobs.bytedance.com"


def fetch():
    out = bytedance_ats(ORG, HOST, "en", "https://jobs.bytedance.com/en/position/%s/detail")
    seen = {j["id"] for j in out}
    for j in bytedance_ats(ORG, HOST, "society", "https://jobs.bytedance.com/experienced/position/%s/detail",
                           lang="zh-CN"):
        if j["id"] not in seen:
            out.append(j)
    return out
