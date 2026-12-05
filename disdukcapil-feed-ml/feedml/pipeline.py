from .analyzer import FeedAnalyzer
from .collectors import Collector
from .disdukcapil_api import MockDisdukcapilClient


def run(collector: Collector, client=None, analyzer=None, submit=True):
    client = client or MockDisdukcapilClient()
    analyzer = analyzer or FeedAnalyzer()
    accounts, posts = collector.collect(client.get_monitoring_keywords())
    result = analyzer.analyze(accounts, posts)
    result.pop("_flagged", None)
    result["disclaimer"] = ("Automated signal for human review, not proof of intent. "
                            "Coordination is not the same as inauthenticity: official "
                            "outreach and fan campaigns also look coordinated.")
    if submit:
        result["report_id"] = client.submit_report(result)
    return result
