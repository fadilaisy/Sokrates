from feedml.analyzer import FeedAnalyzer, pseudonym
from feedml.collectors import SyntheticCollector
from feedml.disdukcapil_api import MockDisdukcapilClient
from feedml.pipeline import run


def test_finds_both_campaigns_and_few_false_positives():
    accounts, posts = SyntheticCollector(seed=7).collect([])
    res = FeedAnalyzer(pseudonymise=False).analyze(accounts, posts)
    truth = {a.account_id for a in accounts if a.is_synthetic_buzzer}
    flagged = {m for c in res["campaigns"] if c["verdict"] == "likely_coordinated"
               for m in c["member_accounts"]}
    assert len(flagged & truth) / len(truth) >= 0.9       # recall
    assert len(flagged & truth) / max(1, len(flagged)) >= 0.9  # precision
    stances = {c["stance"] for c in res["campaigns"]}
    assert {"pro", "critical"} <= stances


def test_report_is_pseudonymised_and_submitted():
    client = MockDisdukcapilClient()
    out = run(SyntheticCollector(seed=3), client)
    assert out["report_id"] == "RPT-0001" and len(client.reports) == 1
    ids = out["campaigns"][0]["member_accounts"]
    assert all(i.startswith("acc_") for i in ids)
    assert pseudonym("campPRO_000") in {m for c in out["campaigns"] for m in c["member_accounts"]} \
        or pseudonym("campCRIT_000") in {m for c in out["campaigns"] for m in c["member_accounts"]}


def test_keyword_filter_and_empty_input():
    accounts, posts = SyntheticCollector().collect(["zzzz-no-match"])
    assert posts == []
    assert FeedAnalyzer().analyze([], [])["campaigns"] == []
