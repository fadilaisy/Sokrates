# disdukcapil-feed-ml

Standalone ML pipeline that collects public social-media feed about Disdukcapil services
and surfaces **coordinated ("buzzer") campaigns** and the **narrative** they push
(pro-government / critical / neutral). Output goes to Disdukcapil through an adapter
(mock/sandbox for now).

## How it works
1. **Collect** (`collectors.py`): `SyntheticCollector` (demo) or `JsonlCollector` (export from an
   official API such as the TikTok Research API). Keywords come from the Disdukcapil API.
   Direct scraping is intentionally not included (platform ToS).
2. **Coordination**: char n-gram TF-IDF near-duplicate clustering across *different* accounts, then
   scored on posting burst, share of young accounts, and reach.
3. **Narrative**: logistic-regression stance model per post, majority stance per campaign.
4. **Account anomalies**: IsolationForest on account age, followers, post rate (supporting signal).
5. **Report** to `MockDisdukcapilClient.submit_report` (swap for the real client later).

## Run
    pip install -r requirements.txt
    python main.py                # synthetic demo
    python main.py --jsonl feed.jsonl
    pytest

## Limits (read before using on real data)
- Trained on synthetic weak labels. It needs human-labelled Indonesian data and a real evaluation set.
- Coordination does not equal inauthenticity; official or genuine fan campaigns look the same. Output is a
  signal for human review. Account ids are pseudonymised in reports by default.
- Do not use it to identify or act against individual citizens. Check data-protection law (UU PDP) and platform terms first.
