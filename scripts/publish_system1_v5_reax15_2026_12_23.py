"""Publish the audited REAX 1.5 text run on the frozen System 1 v5 bank."""
from collections import defaultdict
from copy import deepcopy
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo
import argparse
import csv
import gzip
import hashlib
import io
import json
import re
import shutil
import statistics

from render_system1_v5_reax15_2026_12_23 import ARCHIVE_NOTE, MID, NOTE, OLD_GRAPH_NOTE, TRADEOFF, render_documents, render_figures

RELEASE = "system1_v5_reax15_2026-12-23"
PARENT = "system1_v5_llm_priced_2026-12-19"
VERSION = "v5-provisional-reax15-text"
PARENT_COMMIT = "2fd4a50b0d22f78a0075e7288284be925fbc5d1b"
PREVIOUS = "reax_1_3"
N = 1456
MODEL_LABEL = "REAX 1.5 · EU text"
FX = {
    "currency": "EUR",
    "quoted_currency": "USD",
    "rate_usd_per_eur": "1.0690",
    "reference_date": "2026-12-22",
    "source_url": "https://www.ecb.europa.eu/stats/exchange/eurofxref/shared/pdf/2026/12/20261222.pdf",
    "qualification": "22 December ECB reference fix used for chart comparison. API charges were reported in EUR.",
}
FX_FILE = "reax15_ecb_reference.json"
LEDGERS = ("timing_evidence.csv.gz", "cost_evidence.csv.gz", "correctness_evidence.csv.gz",
           "native_currency_cost_evidence.csv.gz", "all_category_scores.csv")


def load(path):
    return json.loads(path.read_bytes())


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(path):
    return {str(p.relative_to(path)): sha(p) for p in sorted(path.rglob("*")) if p.is_file()}


def read_csv(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def csv_bytes(rows, fields, header=True):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    if header:
        writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def append_ledger(parent, out, name, extra):
    source, destination = parent / name, out / name
    assert extra and set(extra[0]) == read_csv(source)[0].keys()
    opener = gzip.open if source.suffix == ".gz" else open
    with opener(source, "rt", encoding="utf-8", newline="") as stream:
        fields = next(csv.reader(stream))
    new_bytes = csv_bytes(extra, fields, header=False)
    if source.suffix == ".gz":
        new_bytes = gzip.compress(new_bytes, mtime=0)
    destination.write_bytes(source.read_bytes() + new_bytes)
    return {"parent_sha256": sha(source), "new_sha256": sha(destination), "appended_rows": len(extra)}


def distribution(samples):
    return {"mean_ms": statistics.mean(samples), "median_ms": statistics.median(samples),
            "p95_ms": statistics.quantiles(samples, n=20, method="inclusive")[-1]}


def normalize(run, out, parent, guide):
    audit = load(run / "audit_summary.json")
    manifest = load(run / "manifest.json")
    rows = read_csv(run / "audited_primaries.csv")
    assert audit["state"] == "complete" and audit["correct"] == 1111 and audit["attempted"] == audit["usable"] == N
    assert audit["source_terminal_sha256"] == sha(run / "FINAL_TERMINAL.json")
    assert audit["reported_eur_nanos"] == 21_433_644 and manifest["scored_retries"] == 0
    questions = {r["id"]: r for r in map(json.loads, (parent / "questions_1456.jsonl").read_text().splitlines())}
    assert len(rows) == len(questions) == N and {r["item_id"] for r in rows} == questions.keys()
    assert [int(r["sequence"]) for r in rows] == list(range(1, N + 1))
    assert all(r["status"] == "ok" and r["usable"] == "True" and r["output_tokens"] == "0" for r in rows)
    assert sum(r["correct"] == "True" for r in rows) == 1111
    fx_sha = sha(out / FX_FILE)
    rate = Decimal(FX["rate_usd_per_eur"])
    timing, fees, correctness, currencies, usage = [], [], [], [], []
    by_family = defaultdict(list)
    for row in rows:
        item = questions[row["item_id"]]
        assert item["native_input_sha256"] == row["input_sha256"] and item["family_id"] == row["family_id"]
        by_family[row["family_id"]].append(row)
        date = datetime.fromisoformat(row["started_utc"]).astimezone(ZoneInfo("America/Toronto")).date().isoformat()
        assert date == "2026-12-23"
        base = {"model_id": MID, **{key: row[key] for key in ("item_id", "family_id", "input_sha256", "status")},
                "source_record_sha256": row["record_sha256"]}
        shared = {**base, "component": "v5_reax_1_5", "collection_date_toronto": date}
        timing.append({**shared, "failure_kind": "usable", "latency_ms": row["latency_ms"],
                       "output_counter": row["output_tokens"], "collected_at_utc": row["started_utc"],
                       "collection_date_basis": "Request start UTC converted to America/Toronto",
                       "source_origin": "Direct Decision Models EU /v1/systemone. First typed native primary."})
        fees.append({**shared, "reported_usd": "", "tariff_estimate_usd": "", "evidence_kind": "fx_conversion_estimate",
                     "evidence_basis": "API-reported EUR in native-currency ledger. USD comparison uses the captured ECB rate."})
        correctness.append({"model_id": MID, **{k: row[k] for k in ("item_id", "family_id", "usable", "correct")}})
        nanos = int(row["reported_eur_nanos"])
        assert nanos in (0, int(row["input_tokens"]) * 36)
        eur = Decimal(nanos).scaleb(-9)
        currencies.append({**base, "scope": "complete_v5_bank", "reported_currency": "EUR",
                           "reported_amount_nanos": nanos, "reported_amount_eur": str(eur),
                           "fx_rate_usd_per_eur": str(rate), "fx_date": FX["reference_date"],
                           "fx_source_url": FX["source_url"], "fx_receipt_sha256": fx_sha,
                           "fx_estimate_usd": str(eur * rate), "evidence_kind": "fx_conversion_estimate"})
        usage.append({**base, "input_tokens": row["input_tokens"], "output_tokens": row["output_tokens"],
                      "reported_eur_nanos": nanos, "collection_date_toronto": date,
                      "probabilities_normalized": row["probabilities_normalized"],
                      "generated_text_observed": row["generated_text_observed"]})
    nanos = sum(row["reported_amount_nanos"] for row in currencies)
    assert nanos == 21_433_644 and sum(row["reported_amount_nanos"] == 0 for row in currencies) == 198
    eur = Decimal(nanos).scaleb(-9)
    usd = eur * rate
    cost = {"model_id": MID, "n": N, "reported_count": 0, "tariff_estimate_count": 0,
            "free_access_tariff_count": 0, "unknown_count": 0, "local_unmeasured_count": 0,
            "reported_subtotal_usd": None, "estimate_only_subtotal_usd": str(usd), "known_subtotal_usd": str(usd),
            "known_usd_per_1000": str(usd * 1000 / N), "fx_estimate_count": N,
            "fx_estimate_subtotal_usd": str(usd), "native_reported_currency": "EUR",
            "native_reported_count": N, "native_reported_subtotal": str(eur), "native_reported_subtotal_nanos": nanos,
            "cost_basis": "fx_conversion_estimate", "fx_rate_usd_per_eur": str(rate),
            "fx_date": FX["reference_date"], "fx_source_url": FX["source_url"], "fx_receipt_sha256": fx_sha,
            "cost_qualification": FX["qualification"]}
    category_rows = []
    for family_id, definition in guide.items():
        bucket = by_family[family_id]
        count, correct = len(bucket), sum(row["correct"] == "True" for row in bucket)
        assert count == definition["questions"]
        category_rows.append({"model_id": MID, "model": MODEL_LABEL, "family_id": family_id,
                              "family": definition["display_name"], "n": count, "correct": correct,
                              "accuracy": correct / count, **distribution([float(row["latency_ms"]) for row in bucket])})
    model = {"model_id": MID, "label": MODEL_LABEL, "role": "Hosted native",
             "configuration": "reax-1.5 · Decision Models · EU TEE text · provider-declared alias",
             "n": N, "correct": 1111, "valid": N, "accuracy": 1111 / N, "coverage": 1.0,
             "answer_accuracy_among_usable": 1111 / N, "accuracy_upper_if_all_unusable_correct": 1111 / N,
             "macro_category_accuracy": statistics.mean(row["accuracy"] for row in category_rows),
             **distribution([float(row["latency_ms"]) for row in rows]),
             "input_tokens": sum(int(row["input_tokens"]) for row in usage),
             "collection_dates_toronto": {"2026-12-23": N}, "raw_output_tokens": 0,
             "nonzero_output_counter_responses": 0, "no_generated_reasoning_text_observed": True,
             "zero_generation_attested": False, "new_request_failures": 0,
             "identity_limit": manifest["model_identity"],
             "new_collection_limit": "All scored requests were first attempts. Two synthetic readiness responses were excluded. Latencies include client and network overhead.",
             "cost_qualification": FX["qualification"]}
    write_json(out / "reax15_audit.json", {**audit, "cost_summary": cost, "catalogue": manifest["catalogue"],
               "source_plan_sha256": manifest["plan_sha256"], "audited_primaries_sha256": sha(run / "audited_primaries.csv"),
               "continuation_receipt_sha256": sha(run / "CONTINUATION_MANIFEST.json")})
    (out / "reax15_usage_evidence.csv.gz").write_bytes(gzip.compress(csv_bytes(usage, list(usage[0])), mtime=0))
    return model, cost, (timing, fees, correctness, currencies, category_rows)


def build(repo, run):
    parent = repo / "results/releases" / PARENT
    out = repo / "results/releases" / RELEASE
    assert parent.is_dir() and not out.exists()
    original = load(parent / "manifest.json")
    protected = inventory(parent)
    assert protected == {**original["files_sha256"], "manifest.json": sha(parent / "manifest.json")}
    shutil.copytree(parent, out)
    write_json(out / FX_FILE, FX)
    (out / "llm_priced_decision_models.json").unlink()
    shutil.copyfile(parent / "manifest.json", out / "parent_dec19_manifest.json")
    shutil.copyfile(parent / "audit_receipt.json", out / "parent_dec19_audit_receipt.json")
    stats, costs = (load(parent / name) for name in ("statistics.json", "cost_statistics.json"))
    guide = load(parent / "category_guide.json")
    model, cost, tables = normalize(run, out, parent, guide)
    stats["models"][MID] = model
    costs["models"][MID] = cost
    stats["ranked_model_ids"] = [MID if mid == PREVIOUS else mid for mid in stats["ranked_model_ids"]]
    assert [stats["models"][mid]["correct"] for mid in stats["ranked_model_ids"]] == sorted(
        (stats["models"][mid]["correct"] for mid in stats["ranked_model_ids"]), reverse=True)
    stats["superseded_model_ids"].append(PREVIOUS)
    stats["supersession_decisions"].append({"previous_model_id": PREVIOUS, "new_model_id": MID,
        "decision": "supersede_previous_default_configuration",
        "reason": "REAX 1.3 retired. REAX 1.5 achieved higher full-bank accuracy and lower measured latency and EUR cost."})
    stats["version"] = VERSION
    costs["scope"] = "65 complete configurations on the frozen 1,456-question bank with item-level cost evidence."
    write_json(out / "statistics.json", stats)
    write_json(out / "cost_statistics.json", costs)
    proofs = {name: append_ledger(parent, out, name, extra) for name, extra in zip(LEDGERS, tables)}
    lookup = {(r["model_id"], r["family_id"]): r for r in read_csv(out / "all_category_scores.csv")}
    assert len(lookup) == len(stats["models"]) * 43
    render = deepcopy(stats)
    for mid, label in load(out / "display_names.json").items():
        render["models"][mid]["label"] = label
    render_figures(out, render, costs["models"], guide, lookup, VERSION)
    render_documents(parent, out, render, costs["models"], guide, lookup)
    selection = (parent / "V5_SELECTION_NOTES.md").read_text().replace(
        "64 complete configurations", "65 complete configurations"
    )
    (out / "V5_SELECTION_NOTES.md").write_text(selection + "\nREAX 1.5 is the active REAX version on the same bank.\n")
    receipt = {"status": "pass", "parent": PARENT, "parent_manifest_sha256": sha(parent / "manifest.json"),
               "prior_complete_configurations_retained": 64, "model_added": MID,
               "active_version_replaced": PREVIOUS, "bank_questions": N, "categories": 43,
               "appended_ledgers": proofs, "primary_retries": 0}
    write_json(out / "audit_receipt.json", receipt)
    current = inventory(out)
    del current["manifest.json"]
    manifest = {**original, "version": VERSION, "publication_status": "audited hosted-model successor",
                "frozen_parent_release": PARENT, "frozen_parent_commit": PARENT_COMMIT,
                "frozen_parent_manifest_sha256": sha(parent / "manifest.json"), "main_models": 41, "measured_models": 65,
                "superseded_model_ids": stats["superseded_model_ids"], "priced_like_llms": [],
                "new_files": sorted(current.keys() - protected.keys()),
                "unchanged_files_sha256": {name: h for name, h in current.items() if protected.get(name) == h},
                "files_sha256": current, "source_files_sha256": {name: sha(repo / name) for name in (
                    "scripts/publish_system1_v5_reax15_2026_12_23.py", "scripts/render_system1_v5_reax15_2026_12_23.py",
                    "scripts/validate_system1_v5_reax15_2026_12_23.py")}}
    write_json(out / "manifest.json", manifest)
    return out


def promote(repo, out):
    parent = repo / "results/releases" / PARENT
    mirror = repo / "docs/v5"
    assert inventory(parent) == inventory(mirror)
    for name in set(inventory(mirror)) - set(inventory(out)):
        (mirror / name).unlink()
    for name, checksum in inventory(out).items():
        target = mirror / name
        if not target.exists() or sha(target) != checksum:
            shutil.copy2(out / name, target)
    current_path = f"results/releases/{RELEASE}/"
    old_path = f"results/releases/{PARENT}/"
    before_command = (f"python3 scripts/validate_system1_v5_llm_priced_2026_12_19.py {old_path.rstrip('/')} "
                      "results/releases/system1_v5_raven_partial_2026-12-17 --mirror docs/v5 --repo .")
    after_command = (f"python3 scripts/validate_system1_v5_reax15_2026_12_23.py "
                     f"{current_path.rstrip('/')} {old_path.rstrip('/')} --mirror docs/v5 --repo .")
    root = (repo / "README.md").read_text().replace(old_path, current_path)
    root = root.replace(f"{current_path}llm_priced_decision_models.json", f"{old_path}llm_priced_decision_models.json")
    root = root.replace("64 complete configurations", "65 complete configurations").replace("17 superseded configurations", "18 superseded configurations")
    root = re.sub(r" Orange marks a hosted decision model[^\n]+", "", root)
    root = root.replace(", and orange for hosted decision models priced like LLMs.", ".").replace(
        "rose for two-computer Ethernet local, gold for reasoning-off LLM references.",
        "rose for two-computer Ethernet local, and gold for reasoning-off LLM references.")
    root = re.sub(r" Orange names and bars mark REAX 1\.3[^\n]+", "", root)
    root = root.replace(OLD_GRAPH_NOTE, ARCHIVE_NOTE)
    added = next(line for line in (out / "README_V5.md").read_text().splitlines() if line.startswith("| REAX 1.5"))
    root = re.sub(r"^\| REAX 1\.3 · ensemble \|[^\n]+", lambda _: added, root, count=1, flags=re.M)
    root = root.replace("[Raven-1 partial benchmark]", "[REAX 1.5 results](https://etsabary.github.io/system-1-decision-benchmark/v5/report.html#reax15) · [Raven-1 partial benchmark]", 1)
    root = root.replace("## December 17 hosted decision models", f"## REAX 1.5\n\n{NOTE}\n\n{TRADEOFF}\n\n[Audit]({current_path}reax15_audit.json) · [Native EUR charges]({current_path}native_currency_cost_evidence.csv.gz)\n\n## December 17 hosted decision models", 1)
    root = root.replace("## Historical v4 exploratory screens", "- **REAX 1.3 · ensemble** scored **1,077/1,456 (73.97%)**. REAX 1.5 is the active successor.\n\n## Historical v4 exploratory screens", 1)
    assert before_command.replace(current_path, old_path) in (repo / "README.md").read_text()
    root = re.sub(r"^python3 scripts/validate_system1_v5_llm_priced_2026_12_19\.py .*?$", after_command, root, flags=re.M)
    root = root.replace("93,184", "94,640")
    results = (repo / "results/README.md").read_text()
    results = results.replace(f"releases/{PARENT}/report.html)", f"releases/{RELEASE}/report.html)", 1)
    results = results.replace("**64 complete configurations**", "**65 complete configurations**", 1)
    results = results.replace("- [Hosted decision models priced like LLMs, shown in orange]",
        f"- [REAX 1.5 and same-bank comparisons](releases/{RELEASE}/report.html#reax15) · [audit](releases/{RELEASE}/reax15_audit.json).\n- [Archived December 19 deployment colors]", 1)
    scripts = (repo / "scripts/README.md").read_text()
    historical_command = before_command.replace(" --mirror docs/v5 --repo .", "")
    scripts = scripts.replace(before_command, historical_command)
    scripts += "\n## December 23 REAX 1.5 text benchmark\n\n" + f"Validate the frozen parent, ranked cohort, native EUR charges and Pages mirror.\n\n```sh\n{after_command}\n```\n"
    workflow_path = ".github/workflows/system1-v5.yml"
    workflow = (repo / workflow_path).read_text()
    assert before_command in workflow
    workflow = workflow.replace(before_command, historical_command + "\n      - run: " + after_command)
    updated = {"README.md": root, "results/README.md": results, "scripts/README.md": scripts, workflow_path: workflow}
    for name, text in updated.items():
        (repo / name).write_text(text)
    layout_path = repo / "scripts/layout_manifest.json"
    layout = load(layout_path)
    for name in [*updated, "scripts/publish_system1_v5_reax15_2026_12_23.py",
                 "scripts/render_system1_v5_reax15_2026_12_23.py", "scripts/validate_system1_v5_reax15_2026_12_23.py"]:
        layout["current_files"][name] = sha(repo / name)
    write_json(layout_path, layout)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--run", required=True, type=Path)
    args = parser.parse_args()
    release = build(args.repo, args.run)
    promote(args.repo, release)
    print(release)
