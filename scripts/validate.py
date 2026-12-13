"""End-to-end validation for the dbt lakehouse lab.

1. Full build of batch 1; independent Python re-implementation must match Silver exactly.
2. Add batch 2 and run incrementally; Silver must equal the independent expectation for both batches,
   earlier rows must be untouched, and only new rows may be added.
3. Negative test: a deliberately bad batch must make dbt tests FAIL; removing it must return to green.
4. Generate dbt docs and a lineage markdown from the manifest.
Writes evidence/validation_evidence.json. Exit code is non-zero on any failed assertion.
"""
import csv, glob, hashlib, json, os, platform, re, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
import duckdb
from importlib.metadata import version

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
DBT = [sys.executable, "-m", "dbt.cli.main"]
ELIGIBLE = {"accepted", "changed", "duplicate"}
checks = []

def run(*args, expect_ok=True):
    p = subprocess.run(DBT + list(args) + ["--profiles-dir", "."], capture_output=True, text=True)
    if expect_ok and p.returncode != 0:
        print(p.stdout[-3000:], p.stderr[-1000:]); raise SystemExit(f"dbt {' '.join(args)} failed")
    return p

def check(name, ok, detail=""):
    checks.append({"check": name, "passed": bool(ok), "detail": detail})
    print(("PASS " if ok else "FAIL ") + name + (f" - {detail}" if detail else ""))
    if not ok: raise SystemExit(1)

def expected_silver():
    """Independent re-implementation of Bronze->Silver in plain Python."""
    rows = []
    for f in sorted(glob.glob("data/raw/bronze_batch*.csv")):
        rows += list(csv.DictReader(open(f, encoding="utf-8")))
    best = {}
    for r in rows:
        if r["status"].strip().lower() not in ELIGIBLE: continue
        norm = re.sub(r"\s+", " ", r["extracted_text"].strip()).lower()
        h = hashlib.sha256(norm.encode()).hexdigest()
        key = (r["ingested_at_utc"], r["record_id"])
        if h not in best or key < best[h][0]: best[h] = (key, r["record_id"])
    return {v[1] for v in best.values()}, len([r for r in rows if r["status"].strip().lower() in ELIGIBLE])

def silver_ids():
    con = duckdb.connect("target/lakehouse.duckdb", read_only=True)
    ids = {r[0] for r in con.execute("select record_id from main_marts.fct_silver_records").fetchall()}
    con.close(); return ids

def results_summary():
    rr = json.load(open("target/run_results.json"))
    s = {}
    for r in rr["results"]: s[r["status"]] = s.get(r["status"], 0) + 1
    return s

# ---- Step 1: batch 1 full refresh
for f in glob.glob("data/raw/*.csv"): os.remove(f)
subprocess.run([sys.executable, "scripts/generate_bronze.py", "--batch", "1"], check=True)
run("seed", "--full-refresh"); run("run", "--full-refresh")
exp1, eligible1 = expected_silver(); got1 = silver_ids()
check("batch1: Silver equals independent Python expectation", exp1 == got1, f"{len(got1)} records from {eligible1} eligible")
t1 = run("test"); tr1 = results_summary()
check("batch1: all dbt data and unit tests pass", "error" not in tr1 and "fail" not in tr1, json.dumps(tr1))

# ---- Step 2: incremental batch 2
subprocess.run([sys.executable, "scripts/generate_bronze.py", "--batch", "2"], check=True)
before = silver_ids(); run("run")
exp2, eligible2 = expected_silver(); got2 = silver_ids()
check("batch2: incremental Silver equals independent expectation", exp2 == got2, f"{len(got2)} records from {eligible2} eligible")
check("batch2: earlier Silver rows untouched", before <= got2, f"{len(got2 - before)} new rows added")
check("batch2: incremental run added only new rows", got2 - before == exp2 - exp1)
compiled = next(Path("target/compiled").rglob("fct_silver_records.sql")).read_text().lower()
check("batch2: fct_silver_records compiled with the incremental filter", "max(ingested_at_utc)" in compiled)
run("test"); tr2 = results_summary()
check("batch2: all tests pass after incremental run", "error" not in tr2 and "fail" not in tr2, json.dumps(tr2))

# ---- Step 3: negative test
bad = Path("data/raw/bronze_batch_bad.csv")
with bad.open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, quoting=csv.QUOTE_ALL)
    w.writerow(["record_id","source_id","original_filename","content_sha256","ingested_at_utc","parser_version","contract_version","status","extracted_text"])
    w.writerow(["R-1-0000","SRC-UNKNOWN","x.pdf","not-a-hash","2026-12-09T08:00:00Z","1.0","1.0","weird","bad row"])
neg = run("test", "--select", "stg_bronze_records", expect_ok=False)
failed = len(re.findall(r"\d+ of \d+ FAIL", neg.stdout))
check("negative: bad batch makes dbt tests fail", neg.returncode != 0 and failed >= 3, f"{failed} tests failed as intended")
bad.unlink()
run("test", "--select", "stg_bronze_records")
check("negative: removing the bad batch restores green", True)

# ---- Step 4: docs and lineage
run("docs", "generate")
m = json.load(open("target/manifest.json"))
edges = []
for uid, deps in m["child_map"].items():
    if uid.split(".")[0] in ("model", "seed", "source"):
        for c in deps:
            if c.split(".")[0] == "model": edges.append((uid.split(".")[-1], c.split(".")[-1]))
Path("docs").mkdir(exist_ok=True)
with open("docs/LINEAGE.md", "w") as f:
    f.write("# Lineage (generated from the dbt manifest)\n\n```mermaid\ngraph LR\n")
    for a, b in sorted(set(edges)): f.write(f"  {a} --> {b}\n")
    f.write("```\n")
check("docs: manifest, catalog and lineage generated", Path("target/catalog.json").exists() and len(edges) >= 6, f"{len(set(edges))} lineage edges")

total_tests = sum(tr2.values())
evidence = {
  "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
  "environment": {"python": platform.python_version(), "dbt-core": version("dbt-core"), "dbt-duckdb": version("dbt-duckdb"), "duckdb": version("duckdb")},
  "batch1": {"eligible_bronze": eligible1, "silver_records": len(got1), "dbt_results": tr1},
  "batch2": {"eligible_bronze_total": eligible2, "silver_records": len(got2), "new_rows": len(got2 - before), "dbt_results": tr2},
  "checks": checks,
}
Path("evidence").mkdir(exist_ok=True)
json.dump(evidence, open("evidence/validation_evidence.json", "w"), indent=2)
print(f"\nALL {len(checks)} VALIDATION CHECKS PASSED")
