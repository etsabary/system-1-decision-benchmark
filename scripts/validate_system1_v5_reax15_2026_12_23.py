"""Check the REAX 1.5 release, retained measurements and active Pages mirror."""
import argparse
import csv
import gzip
import hashlib
import json
import statistics
from decimal import Decimal
from pathlib import Path
import xml.etree.ElementTree as ET

MODEL = "reax_1_5"
PREVIOUS = "reax_1_3"


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(path):
    return {str(p.relative_to(path)): sha(p) for p in path.rglob("*") if p.is_file()}


def rows(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def validate(release, parent, repo, mirror):
    manifest = read(release / "manifest.json")
    prior_manifest = read(parent / "manifest.json")
    prior_files = {**prior_manifest["files_sha256"], "manifest.json": sha(parent / "manifest.json")}
    assert inventory(parent) == prior_files
    assert manifest["frozen_parent_manifest_sha256"] == prior_files["manifest.json"]
    assert inventory(release) == {**manifest["files_sha256"], "manifest.json": sha(release / "manifest.json")}
    for name, digest in manifest["source_files_sha256"].items():
        assert sha(repo / name) == digest
    for name, digest in manifest["unchanged_files_sha256"].items():
        assert digest == prior_files[name] == sha(release / name)

    previous = read(parent / "statistics.json")
    current = read(release / "statistics.json")
    costs = read(release / "cost_statistics.json")["models"]
    old_costs = read(parent / "cost_statistics.json")["models"]
    assert current["questions"] == 1456 and current["categories"] == 43
    assert current["inclusion_threshold"] == previous["inclusion_threshold"]
    assert current["inclusion_threshold"]["minimum_correct"] == 656
    assert len(current["models"]) == len(costs) == manifest["measured_models"] == 65
    assert len(current["ranked_model_ids"]) == manifest["main_models"] == 41
    assert current["ranked_model_ids"][1] == MODEL
    assert current["ranked_model_ids"] == [MODEL if mid == PREVIOUS else mid for mid in previous["ranked_model_ids"]]
    assert current["superseded_model_ids"] == previous["superseded_model_ids"] + [PREVIOUS]
    assert current["below_cutoff"] == previous["below_cutoff"]
    assert manifest["priced_like_llms"] == []
    assert all(current["models"][mid] == value for mid, value in previous["models"].items())
    assert all(costs[mid] == value for mid, value in old_costs.items())
    assert current["models"][MODEL]["accuracy"] == 1111 / 1456

    proof = read(release / "audit_receipt.json")["appended_ledgers"]
    primary = {}
    for name, expected in (("timing_evidence.csv.gz", 1456), ("cost_evidence.csv.gz", 1456),
                           ("correctness_evidence.csv.gz", 1456), ("native_currency_cost_evidence.csv.gz", 1456),
                           ("all_category_scores.csv", 43)):
        assert (release / name).read_bytes().startswith((parent / name).read_bytes())
        assert proof[name]["parent_sha256"] == sha(parent / name)
        assert proof[name]["new_sha256"] == sha(release / name)
        assert proof[name]["appended_rows"] == expected
        found = [row for row in rows(release / name) if row["model_id"] == MODEL]
        assert len(found) == expected
        primary[name] = found

    timings = {r["item_id"]: r for r in primary["timing_evidence.csv.gz"]}
    fees = {r["item_id"]: r for r in primary["cost_evidence.csv.gz"]}
    correctness = {r["item_id"]: r for r in primary["correctness_evidence.csv.gz"]}
    native = {r["item_id"]: r for r in primary["native_currency_cost_evidence.csv.gz"]}
    usage = {r["item_id"]: r for r in rows(release / "reax15_usage_evidence.csv.gz")}
    bank = {row["id"]: row for row in map(json.loads, (release / "questions_1456.jsonl").read_text().splitlines())}
    assert sha(release / "questions_1456.jsonl") == sha(parent / "questions_1456.jsonl")
    assert timings.keys() == fees.keys() == correctness.keys() == native.keys() == usage.keys() == bank.keys()
    fx = read(release / "reax15_ecb_reference.json")
    rate = Decimal(fx["rate_usd_per_eur"])
    euro, usd, free = Decimal(0), Decimal(0), 0
    for item, wire in native.items():
        timing, fee, item_usage, question = timings[item], fees[item], usage[item], bank[item]
        assert timing["input_sha256"] == wire["input_sha256"] == item_usage["input_sha256"] == question["native_input_sha256"]
        assert timing["source_record_sha256"] == fee["source_record_sha256"] == wire["source_record_sha256"] == item_usage["source_record_sha256"]
        assert timing["output_counter"] == item_usage["output_tokens"] == "0"
        assert timing["collection_date_toronto"] == item_usage["collection_date_toronto"] == "2026-12-23"
        assert fee["reported_usd"] == fee["tariff_estimate_usd"] == ""
        assert fee["evidence_kind"] == wire["evidence_kind"] == "fx_conversion_estimate"
        assert wire["reported_currency"] == "EUR" and wire["fx_source_url"] == fx["source_url"]
        assert wire["fx_receipt_sha256"] == sha(release / "reax15_ecb_reference.json")
        nanos = int(wire["reported_amount_nanos"])
        assert nanos == int(item_usage["reported_eur_nanos"])
        assert nanos in (0, int(item_usage["input_tokens"]) * 36)
        amount = Decimal(nanos).scaleb(-9)
        assert Decimal(wire["reported_amount_eur"]) == amount
        assert Decimal(wire["fx_estimate_usd"]) == amount * rate
        euro += amount
        usd += amount * rate
        free += nanos == 0
        assert correctness[item]["usable"] == "True"

    model = current["models"][MODEL]
    assert sum(row["correct"] == "True" for row in correctness.values()) == model["correct"] == 1111
    category_rows = primary["all_category_scores.csv"]
    assert sum(int(row["correct"]) for row in category_rows) == 1111
    for row in category_rows:
        members = [flag for flag in correctness.values() if flag["family_id"] == row["family_id"]]
        assert len(members) == int(row["n"])
        assert sum(flag["correct"] == "True" for flag in members) == int(row["correct"])
    latency = [float(row["latency_ms"]) for row in timings.values()]
    assert model["median_ms"] == statistics.median(latency)
    assert model["p95_ms"] == statistics.quantiles(latency, n=20, method="inclusive")[-1]
    assert euro == Decimal(".021433644") and free == 198
    assert Decimal(costs[MODEL]["native_reported_subtotal"]) == euro
    assert Decimal(costs[MODEL]["known_subtotal_usd"]) == usd
    assert Decimal(costs[MODEL]["known_usd_per_1000"]) == usd * 1000 / 1456
    assert costs[MODEL]["fx_estimate_count"] == costs[MODEL]["native_reported_count"] == 1456
    assert costs[MODEL]["reported_count"] == 0

    report = (release / "report.html").read_text()
    assert 'id="reax15"' in report and 'id="raven-partial"' in report
    assert 'data-overall-model="reax_1_3"' not in report
    assert 'data-overall-model="reax_1_5"' in report and "Orange · LLM-priced decision" not in report
    assert "REAX 1.5 · EU text" in report and "EUR 0.021433644" in report
    for svg in (release / "comparison_accuracy.svg", release / "comparison_latency.svg", release / "comparison_cost.svg",
                release / "overview.svg", *release.glob("categories_*.svg")):
        parsed = ET.parse(svg)
        meta = parsed.find(".//{http://purl.org/dc/elements/1.1/}description")
        assert meta is not None and json.loads(meta.text)["model_ids"] == current["ranked_model_ids"]
        assert svg.with_suffix(".png").is_file()
    if mirror is not None:
        assert inventory(mirror) == inventory(release)
        root = (repo / "README.md").read_text()
        assert "| REAX 1.5 · EU text | 1111/1,456 | 76.30%" in root
        assert f"results/releases/{release.name}/comparison_accuracy.png" in root
    print("OK: 65 complete, 41 active, all parent primaries intact; REAX 1.5 ranked first among decision models.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    parser.add_argument("parent", type=Path)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--mirror", type=Path)
    a = parser.parse_args()
    validate(a.release, a.parent, a.repo, a.mirror)
