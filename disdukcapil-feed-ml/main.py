import argparse, json
from feedml.collectors import SyntheticCollector, JsonlCollector
from feedml.pipeline import run

ap = argparse.ArgumentParser()
ap.add_argument("--jsonl", help="feed export (see collectors.JsonlCollector); default synthetic")
a = ap.parse_args()
col = JsonlCollector(a.jsonl) if a.jsonl else SyntheticCollector()
print(json.dumps(run(col), indent=2, ensure_ascii=False))
