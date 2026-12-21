"""TikTok - lifeattiktok.com, ByteDance's hiring system (website-path "tiktok", ~3,500 roles).
See aijobs/boards.bytedance_ats."""
from aijobs.boards import bytedance_ats

ORG = "TikTok"


def fetch():
    return bytedance_ats(ORG, "lifeattiktok.com", "tiktok", "https://lifeattiktok.com/search/%s")
