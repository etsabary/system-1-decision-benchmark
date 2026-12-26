"""Validate the immutable Koa successor and optionally its current Pages mirror."""
import argparse
from collections import Counter
import csv
from datetime import datetime
import gzip
import hashlib
import json
from pathlib import Path
import re
import statistics
from xml.etree import ElementTree
from zoneinfo import ZoneInfo

MID = "salesforce_koa_decisions_preview"
N = 1456
USABLE = 1449
CORRECT = 1072
LEDGERS = ("timing_evidence.csv.gz", "cost_evidence.csv.gz", "correctness_evidence.csv.gz", "all_category_scores.csv")
CHARTS = ("overview", "comparison_accuracy", "comparison_latency", "comparison_cost",
          "categories_rules", "categories_ordering", "categories_state", "categories_causes",
          "categories_uncertainty", "categories_practical_actions", "categories_practical_evidence", "categories_numerical")


def load(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(path):
    return {str(p.relative_to(path)): sha(p) for p in path.rglob("*") if p.is_file()}


def rows(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def validate(out, parent, repo, mirror):
    old, manifest = load(parent / "manifest.json"), load(out / "manifest.json")
    parent_hash, release_hash = sha(parent / "manifest.json"), sha(out / "manifest.json")
    before, after = inventory(parent), inventory(out)
    assert before == {**old["files_sha256"], "manifest.json": parent_hash}
    assert after == {**manifest["files_sha256"], "manifest.json": release_hash}
    assert manifest["frozen_parent_manifest_sha256"] == after["parent_dec23_manifest.json"] == parent_hash
    assert after["parent_dec23_audit_receipt.json"] == before["audit_receipt.json"]
    assert manifest["frozen_parent_release"] == parent.name
    assert manifest["measured_models"] == 66 and manifest["main_models"] == 42
    assert set(manifest["new_files"]) == set(after) - set(before)
    assert manifest["unchanged_files_sha256"] == {k: v for k, v in after.items() if before.get(k) == v}
    assert before.keys() <= after.keys()
    for name in before:
        if (name not in {*LEDGERS, "manifest.json", "audit_receipt.json", "statistics.json", "cost_statistics.json",
                         "report.html", "README_V5.md", "V5_SELECTION_NOTES.md"}
                and Path(name).stem not in CHARTS):
            assert before[name] == after[name], name
    prior_stats, stats = load(parent / "statistics.json"), load(out / "statistics.json")
    prior_costs, costs = load(parent / "cost_statistics.json"), load(out / "cost_statistics.json")
    for previous, current in ((prior_stats, stats), (prior_costs, costs)):
        assert set(current["models"]) == {*previous["models"], MID}
        assert all(current["models"][k] == v for k, v in previous["models"].items())
    for key in prior_stats.keys() - {"version", "ranked_model_ids", "models"}:
        assert stats[key] == prior_stats[key], key
    assert stats["questions"] == N and stats["categories"] == 43 and stats["minimum_overall_accuracy"] == .45
    ids = stats["ranked_model_ids"]
    assert ids == prior_stats["ranked_model_ids"][:2] + [MID] + prior_stats["ranked_model_ids"][2:]
    assert ids[:4] == ["reference_terra61", "reax_1_5", MID, "fastino_glide_ro27_bf16"]
    assert len(ids) == 42 and len(stats["below_cutoff"]) == 6 and len(stats["superseded_model_ids"]) == 18
    scores = [stats["models"][mid]["correct"] for mid in ids]
    assert scores == sorted(scores, reverse=True) and all(s * 100 >= 45 * N for s in scores)

    proof = load(out / "audit_receipt.json")
    tails = []
    for name in LEDGERS:
        source, target = parent / name, out / name
        old_n = 65 * (43 if name == LEDGERS[-1] else N)
        new_n = 43 if name == LEDGERS[-1] else N
        assert target.read_bytes().startswith(source.read_bytes())
        records = rows(target)
        assert len(records) == old_n + new_n
        tail = records[old_n:]
        assert all(r["model_id"] == MID for r in tail)
        assert proof["appended_ledgers"][name] == {"parent_sha256": before[name], "new_sha256": after[name], "appended_rows": new_n}
        tails.append(tail)
    timing, fees, correct, categories = tails
    usage = rows(out / "koa_usage_evidence.csv.gz")
    assert len(usage) == N and [int(r["sequence"]) for r in usage] == list(range(1, N + 1))
    questions = {q["id"]: q for q in map(json.loads, (out / "questions_1456.jsonl").read_text().splitlines())}
    assert len(questions) == N and {r["item_id"] for r in timing} == questions.keys()
    by_date, by_family = Counter(), Counter()
    times = []
    valid = 0
    correct_n = 0
    for t, f, c, u in zip(timing, fees, correct, usage):
        q = questions[t["item_id"]]
        for key in ("model_id", "item_id", "family_id"):
            assert len({r[key] for r in (t, f, c, u)}) == 1
        for key in ("input_sha256", "status", "collection_date_toronto", "source_record_sha256"):
            assert t[key] == f[key] == u[key]
        assert re.fullmatch(r"[a-f0-9]{64}", t["source_record_sha256"])
        assert t["family_id"] == q["family_id"] and t["input_sha256"] == q["native_input_sha256"]
        day = datetime.fromisoformat(t["collected_at_utc"]).astimezone(ZoneInfo("America/Toronto")).date().isoformat()
        assert day == t["collection_date_toronto"]
        ok, hit = c["usable"] == "True", c["correct"] == "True"
        assert ok == (t["status"] == "ok") == (u["http"] == "200")
        assert ok or not hit
        assert not f["reported_usd"]
        assert (f["evidence_kind"], f["tariff_estimate_usd"]) == (("free_access_tariff", "0") if ok else ("unknown", ""))
        assert u["output_tokens"] == t["output_counter"] == ("1" if ok else "")
        assert u["generated_text_observed"] == u["argmax_disagrees"] == "False"
        assert u["probabilities_normalized"] == ("True" if ok else "False")
        valid += ok
        correct_n += hit
        by_date[day, "attempted"] += 1
        by_date[day, "usable"] += ok
        by_date[day, "correct"] += hit
        by_family[q["family_id"], "attempted"] += 1
        by_family[q["family_id"], "correct"] += hit
        times.append(float(t["latency_ms"]))
        assert times[-1] > 0
    assert (valid, correct_n) == (USABLE, CORRECT)
    audit = load(out / "koa_audit.json")
    assert audit["scored_retries"] == proof["primary_retries"] == 0
    assert Counter(r["http"] for r in usage) == audit["http_codes"] == {"200": USABLE, "429": 5, "504": 1, "0": 1}
    for date, n, hits, usable in (("2026-12-23", 1004, 722, 997), ("2026-12-26", 452, 350, 452)):
        for field, expected in (("attempted", n), ("correct", hits), ("usable", usable)):
            assert by_date[date, field] == audit["sessions_toronto"][date][field] == expected
    m, cost = stats["models"][MID], costs["models"][MID]
    assert m["correct"] == audit["correct"] == CORRECT and m["valid"] == audit["usable"] == USABLE
    assert m["accuracy"] == CORRECT / N and m["coverage"] == USABLE / N and m["role"] == "Hosted native"
    assert m["mean_ms"] == statistics.mean(times)
    assert m["median_ms"] == audit["median_ms"] == statistics.median(times)
    assert m["p95_ms"] == audit["p95_ms"] == statistics.quantiles(times, n=20, method="inclusive")[-1]
    assert m["input_tokens_known_sum"] == sum(int(r["input_tokens"]) for r in usage if r["input_tokens"]) == 911498
    assert m["raw_output_tokens_known_sum"] == USABLE and not m["zero_generation_attested"]
    assert cost == audit["cost_summary"] and cost["reported_count"] == 0 and cost["reported_subtotal_usd"] is None
    assert cost["unknown_count"] == 7 and cost["free_access_tariff_count"] == USABLE and cost["known_subtotal_usd"] == "0"
    assert len({r["family_id"] for r in categories}) == 43
    for row in categories:
        fid = row["family_id"]
        assert int(row["n"]) == by_family[fid, "attempted"]
        assert int(row["correct"]) == by_family[fid, "correct"]
        assert float(row["accuracy"]) == int(row["correct"]) / int(row["n"])
    fastino = {r["item_id"]: r["correct"] for r in rows(parent / LEDGERS[2]) if r["model_id"] == "fastino_glide_ro27_bf16"}
    paired = Counter((r["correct"], fastino[r["item_id"]]) for r in correct)
    assert paired["True", "False"] == 143 and paired["False", "True"] == 141

    html = (out / "report.html").read_text()
    assert re.findall(r'<tr data-overall-model="([^"]+)">', html) == ids * 2
    assert re.findall(r'<article class="mobile-card" data-overall-model="([^"]+)">', html) == ids
    assert html.count(f'data-model="{MID}"') >= 43 and 'id="koa-decisions"' in html
    assert "Free access + ?" in html and "66 complete configurations" in html
    for chart in CHARTS:
        svg = ElementTree.parse(out / (chart + ".svg"))
        desc = svg.find(".//{http://purl.org/dc/elements/1.1/}description")
        assert json.loads(desc.text)["model_ids"] == ids
        assert (out / (chart + ".png")).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    if repo:
        for name, digest in manifest["source_files_sha256"].items():
            assert sha(repo / name) == digest
    if mirror:
        assert after == inventory(mirror)
        if repo:
            root = (repo / "README.md").read_text()
            assert "66 complete configurations" in root and "active graph includes 42" in root
            assert f"results/releases/{out.name}/comparison_accuracy.png" in root
    print("Koa v5 verified: 1,072 correct, 1,449 usable, ranks 3 overall and 2 specialized, 96,096 rows per main ledger.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    parser.add_argument("parent", type=Path)
    parser.add_argument("--repo", type=Path)
    parser.add_argument("--mirror", type=Path)
    args = parser.parse_args()
    validate(args.release, args.parent, args.repo, args.mirror)
