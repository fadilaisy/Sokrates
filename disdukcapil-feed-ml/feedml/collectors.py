"""Feed collectors. Use official platform APIs (e.g. TikTok Research API) or data
exports; scraping TikTok/Instagram directly breaks their terms of service and is
deliberately not implemented. Only public posts, only fields in models.py."""
import json
from abc import ABC, abstractmethod
from datetime import datetime
from .models import Account, Post
from . import synthetic


class Collector(ABC):
    @abstractmethod
    def collect(self, keywords):
        """Return (accounts, posts) whose text matches any keyword."""


def _match(posts, keywords):
    kw = [k.lower() for k in keywords]
    return [p for p in posts if not kw or any(k in p.text.lower() or
            k in " ".join(p.hashtags).lower() for k in kw)]


class SyntheticCollector(Collector):
    def __init__(self, seed=7):
        self.seed = seed

    def collect(self, keywords):
        accounts, posts = synthetic.generate(self.seed)
        posts = _match(posts, keywords)
        used = {p.account_id for p in posts}
        return [a for a in accounts if a.account_id in used], posts


class JsonlCollector(Collector):
    """Reads a JSONL export: one object per line with keys
    post_id, account_id, platform, text, posted_at(ISO), hashtags[],
    account_created_at(ISO), followers, following."""

    def __init__(self, path):
        self.path = path

    def collect(self, keywords):
        accounts, posts = {}, []
        with open(self.path, encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                accounts.setdefault(r["account_id"], Account(
                    r["account_id"], datetime.fromisoformat(r["account_created_at"]),
                    r.get("followers", 0), r.get("following", 0)))
                posts.append(Post(r["post_id"], r["account_id"], r.get("platform", "tiktok"),
                                  r["text"], datetime.fromisoformat(r["posted_at"]),
                                  r.get("hashtags", [])))
        return list(accounts.values()), _match(posts, keywords)
