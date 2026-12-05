"""Mock Disdukcapil integration (sandbox). Replace MockDisdukcapilClient with a
real client once an API spec exists; the pipeline only uses these two methods."""


class MockDisdukcapilClient:
    def __init__(self):
        self.reports = []

    def get_monitoring_keywords(self):
        return ["e-ktp", "ektp", "kk", "akta", "adminduk", "disdukcapil", "ikd", "nik",
                "domisili", "antrean", "blanko"]

    def submit_report(self, report: dict) -> str:
        self.reports.append(report)
        return f"RPT-{len(self.reports):04d}"
