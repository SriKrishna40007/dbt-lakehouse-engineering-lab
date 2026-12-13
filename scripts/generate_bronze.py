"""Deterministic synthetic Bronze batches matching the Enterprise AI & Data Bronze contract.

Columns: record_id, source_id, original_filename, content_sha256, ingested_at_utc,
parser_version, contract_version, status, extracted_text.
No real or personal data is used.
"""
import argparse, csv, hashlib, random
from datetime import datetime, timedelta, timezone
from pathlib import Path

SOURCES = ["SRC-HR", "SRC-FIN", "SRC-OPS", "SRC-LEGAL"]
TOPICS = ["leave policy", "expense approval", "incident escalation", "contract review",
          "access request", "data retention", "vendor onboarding", "backup restore",
          "change management", "audit evidence"]
STATUSES = ["accepted"] * 6 + ["changed"] * 2 + ["duplicate"] + ["rejected"]

def text_for(rng, topic, variant):
    base = f"Standard procedure for {topic}. Step {variant}: verify requester, record the decision and notify the owner."
    return base

def messy(rng, text):
    """Same content, different case and spacing: must normalise to the same hash."""
    t = text.upper() if rng.random() < 0.5 else text
    return "  " + t.replace(" ", "  " if rng.random() < 0.5 else " ") + " \n"

def build(batch, count, start_day, seed, reuse_from=None):
    rng = random.Random(seed)
    base = datetime(2026, 12, start_day, 8, 0, tzinfo=timezone.utc)
    rows, pool = [], []
    for i in range(count):
        src = SOURCES[i % len(SOURCES)]
        topic = TOPICS[rng.randrange(len(TOPICS))]
        variant = rng.randrange(1, 12)
        text = text_for(rng, topic, variant)
        if rng.random() < 0.25:  # intentional near-duplicate content
            text = messy(rng, text)
        raw = text
        ts = base + timedelta(days=i // max(1, count // 3), minutes=i * 7)
        rows.append({
            "record_id": f"R-{batch}-{i:04d}", "source_id": src,
            "original_filename": f"{src.lower()}_{topic.replace(' ', '_')}_{i:04d}.pdf",
            "content_sha256": hashlib.sha256(raw.encode()).hexdigest(),
            "ingested_at_utc": ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "parser_version": "1.0", "contract_version": "1.0",
            "status": rng.choice(STATUSES), "extracted_text": raw.replace("\n", " ").rstrip()})
    return rows

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", required=True, choices=["1", "2"])
    ap.add_argument("--out", default="data/raw")
    a = ap.parse_args()
    n, day, seed = (120, 1, 20261201) if a.batch == "1" else (40, 6, 20261206)
    rows = build(a.batch, n, day, seed)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    path = out / f"bronze_batch{a.batch}.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), quoting=csv.QUOTE_ALL)
        w.writeheader(); w.writerows(rows)
    print(f"wrote {len(rows)} rows to {path}")
