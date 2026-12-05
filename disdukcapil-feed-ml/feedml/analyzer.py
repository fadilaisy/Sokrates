"""Coordination + narrative analysis. Campaign-level output; account ids are
pseudonymised in reports unless explicitly disabled."""
import hashlib
import math
import re
from collections import Counter, defaultdict
from statistics import median

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from . import synthetic

_CLEAN = re.compile(r"[^a-z0-9 ]+")


def normalize(text):
    return re.sub(r"\s+", " ", _CLEAN.sub(" ", text.lower())).strip()


def pseudonym(account_id, salt="feedml"):
    return "acc_" + hashlib.sha256((salt + account_id).encode()).hexdigest()[:10]


class StanceModel:
    """pro-government / critical / neutral, trained on organic synthetic posts
    (weak labels). Swap in human-labelled Indonesian data for real use."""

    def __init__(self):
        self.vec = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
        self.clf = LogisticRegression(max_iter=500)

    def fit(self, posts):
        xs = [normalize(p.text) for p in posts if not p.campaign_truth]
        ys = [p.stance_truth for p in posts if not p.campaign_truth]
        self.clf.fit(self.vec.fit_transform(xs), ys)
        return self

    def predict(self, texts):
        return self.clf.predict(self.vec.transform([normalize(t) for t in texts]))


class _DSU:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)


class FeedAnalyzer:
    def __init__(self, sim_threshold=0.6, min_accounts=5, burst_hours=6.0,
                 young_days=90, min_score=0.4, pseudonymise=True, stance_model=None):
        self.sim_threshold = sim_threshold
        self.min_accounts = min_accounts
        self.burst_hours = burst_hours
        self.young_days = young_days
        self.min_score = min_score
        self.pseudonymise = pseudonymise
        if stance_model is None:
            _, train = synthetic.generate(seed=101)
            stance_model = StanceModel().fit(train)
        self.stance = stance_model

    def _clusters(self, posts):
        vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
        X = vec.fit_transform([normalize(p.text) for p in posts])
        sim = (X @ X.T).toarray()
        dsu = _DSU(len(posts))
        ii, jj = np.where(np.triu(sim, 1) >= self.sim_threshold)
        for i, j in zip(ii, jj):
            dsu.union(int(i), int(j))
        groups = defaultdict(list)
        for i in range(len(posts)):
            groups[dsu.find(i)].append(i)
        return list(groups.values())

    def analyze(self, accounts, posts):
        if not posts:
            return {"campaigns": [], "posts_analyzed": 0}
        acc = {a.account_id: a for a in accounts}
        ref = max(p.posted_at for p in posts)
        stances = self.stance.predict([p.text for p in posts])
        campaigns = []
        for idx in self._clusters(posts):
            members = [posts[i] for i in idx]
            accts = {p.account_id for p in members}
            if len(accts) < self.min_accounts:
                continue
            times = sorted(p.posted_at for p in members)
            span_h = (times[-1] - times[0]).total_seconds() / 3600
            ages = [(ref - acc[a].created_at).days for a in accts]
            young = sum(a < self.young_days for a in ages) / len(ages)
            tags = Counter(t.lower() for p in members for t in p.hashtags)
            st = Counter(stances[i] for i in idx).most_common(1)[0][0]
            burst = 1.0 if span_h <= self.burst_hours else max(0.0, 1 - span_h / 72)
            reach = min(1.0, math.log(len(accts)) / math.log(50))
            score = round(0.4 * burst + 0.35 * young + 0.25 * reach, 3)
            if score < self.min_score:
                continue  # ordinary repeated phrasing, not a campaign
            campaigns.append({
                "stance": st, "accounts": len(accts), "posts": len(members),
                "span_hours": round(span_h, 1), "young_account_share": round(young, 2),
                "median_account_age_days": int(median(ages)),
                "top_hashtags": [t for t, _ in tags.most_common(3)],
                "sample_text": members[0].text, "coordination_score": score,
                "verdict": "likely_coordinated" if score >= 0.6 else "review",
                "_accounts": sorted(accts),
            })
        campaigns.sort(key=lambda c: -c["coordination_score"])
        for n, c in enumerate(campaigns, 1):
            c["campaign_id"] = f"C{n:02d}"
        flagged = self._account_anomalies(accounts, posts, campaigns, ref)
        for c in campaigns:
            ids = c.pop("_accounts")
            c["member_accounts"] = [pseudonym(a) for a in ids] if self.pseudonymise else ids
        overall = Counter(stances)
        return {"posts_analyzed": len(posts), "accounts_analyzed": len(accounts),
                "stance_distribution": dict(overall), "campaigns": campaigns,
                "anomalous_account_count": len(flagged), "_flagged": flagged}

    def _account_anomalies(self, accounts, posts, campaigns, ref):
        in_camp = {a for c in campaigns for a in c["_accounts"]}
        by = defaultdict(list)
        for p in posts:
            by[p.account_id].append(p)
        rows, ids = [], []
        for a in accounts:
            ps = by.get(a.account_id, [])
            if not ps:
                continue
            age = max(1, (ref - a.created_at).days)
            rows.append([math.log1p(age), math.log1p(a.followers),
                         a.following / (a.followers + 1), len(ps) / age * 30,
                         float(a.account_id in in_camp)])
            ids.append(a.account_id)
        if len(rows) < 20:
            return set()
        pred = IsolationForest(contamination="auto", random_state=0).fit_predict(np.array(rows))
        return {i for i, p in zip(ids, pred) if p == -1}

