"""Build the Koa preview successor from audited first attempts."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import datetime
import gzip
from html import escape
import json
from pathlib import Path
import re
import shutil
import statistics
from zoneinfo import ZoneInfo

import publish_system1_v2_presentation as style
from publish_system1_v5_reax15_2026_12_23 import (
    append_ledger, csv_bytes, distribution, inventory, load, read_csv, sha, write_json,
)
from render_system1_v5_reax15_2026_12_23 import COLORS, GROUPS, render_figures, replace_once, section

PARENT = "system1_v5_reax15_2026-12-23"
PARENT_COMMIT = "814b7f915d006fa6473d193ee200cc1075f8c8dc"
RELEASE = "system1_v5_koa_2026-12-26"
VERSION = "v5-provisional-koa-text"
MID = "salesforce_koa_decisions_preview"
LABEL = "Salesforce Koa Decisions (Preview)"
N = 1456
USABLE = 1449
CORRECT = 1072
AUDIT = "koa_audit.json"
USAGE = "koa_usage_evidence.csv.gz"
PREVIEW = "https://artificialanalysis.ai/articles/salesforce-koa-decisions-preview"
PAGE = "https://etsabary.github.io/system-1-decision-benchmark/v5/report.html"
LEDGERS = ("timing_evidence.csv.gz", "cost_evidence.csv.gz", "correctness_evidence.csv.gz", "all_category_scores.csv")
NOTE = (
    "Salesforce Koa Decisions (Preview) scored 1,072/1,456 (73.63%), placing second among specialized "
    "decision models and third overall, behind REAX 1.5 and GPT-6.1 Terra. Median response time was "
    "537.56 ms and p95 was 829.90 ms. Koa edged Fastino GLiDE 27B by two correct answers "
    "(143 Koa-only and 141 Fastino-only), with a 2.56× higher median response time."
)
TRADEOFF = (
    "Koa led Fastino on quantitative reasoning (137/200 vs. 94/200) and sequential procedures "
    "(24/47 vs. 17/47). Fastino led on truth-teller consistency (64/69 vs. 56/69), robust decisions "
    "without a prior (19/39 vs. 11/39), and probabilistic risk (23/30 vs. 18/30). "
    "The quantitative sample was selected around errors by earlier models, which limits generalization."
)
COLLECTION = (
    "The native preview was tested over two Toronto dates. December 23 yielded 997 usable responses "
    "from 1,004 attempts before a rate-limit pause. December 26 completed the remaining 452 inputs, "
    "all usable. The seven unusable first attempts (five HTTP 429s, one HTTP 504 and one client timeout) "
    "remain in the accuracy and timing denominators. No scored inputs were retried. The API declared "
    "SalesforceKoaDecisions in both sessions. The precise checkpoint and precision were undisclosed. "
    "Each usable response reported one output-accounting token, with no generated text observed."
)
COST = "Free preview access for 1,449 usable requests. Seven charges unknown. API monetary telemetry and a production tariff were unavailable."
SCRIPTS = ("scripts/publish_system1_v5_koa_2026_12_26.py", "scripts/validate_system1_v5_koa_2026_12_26.py")


def collect_evidence(run, parent, out, guide):
    audit = load(run / "audit_summary_final.json")
    manifest = load(run / "manifest.json")
    continuation = load(run / "CONTINUATION_MANIFEST.json")
    assert audit["state"] == "complete"
    assert audit["source_terminal_sha256"] == sha(run / "FINAL_TERMINAL.json")
    assert continuation["first_stage_terminal_sha256"] == sha(run / "TERMINAL.json")
    assert manifest["plan_sha256"] == continuation["plan_sha256"] == sha(run / "plan.jsonl")
    assert manifest["scored_retries"] == 0 and manifest["cost_source"] == PREVIEW
    rows = read_csv(run / "audited_primaries_final.csv")
    questions = {q["id"]: q for q in map(json.loads, (parent / "questions_1456.jsonl").read_text().splitlines())}
    assert len(rows) == len(questions) == N and {r["item_id"] for r in rows} == questions.keys()
    assert [int(r["sequence"]) for r in rows] == list(range(1, N + 1))
    assert [r["record_sha256"] for r in rows[:1004]] == continuation["first_stage_record_hashes"]
    timing, fees, correctness, usage = [], [], [], []
    by_date, by_family = defaultdict(list), defaultdict(list)
    failures = {"429": "rate_limited", "504": "http_504", "0": "client_timeout"}
    for row in rows:
        item = questions[row["item_id"]]
        assert item["native_input_sha256"] == row["input_sha256"] and item["family_id"] == row["family_id"]
        usable = row["usable"] == "True"
        assert usable == (row["status"] == "ok") == (row["http"] == "200")
        assert row["output_tokens"] == ("1" if usable else "")
        assert not row["reported_usd"] and not row["reported_eur_nanos"]
        assert row["generated_text_observed"] == row["argmax_disagrees"] == "False"
        assert not usable or row["probabilities_normalized"] == "True"
        date = datetime.fromisoformat(row["started_utc"]).astimezone(ZoneInfo("America/Toronto")).date().isoformat()
        by_date[date].append(row)
        by_family[row["family_id"]].append(row)
        base = {"model_id": MID, **{k: row[k] for k in ("item_id", "family_id", "input_sha256", "status")},
                "source_record_sha256": row["record_sha256"], "collection_date_toronto": date}
        shared = {**base, "component": "v5_koa_preview"}
        timing.append({**shared, "failure_kind": "usable" if usable else failures[row["http"]],
                       "latency_ms": row["latency_ms"], "output_counter": row["output_tokens"],
                       "collected_at_utc": row["started_utc"],
                       "collection_date_basis": "Request start UTC converted to America/Toronto",
                       "source_origin": "Salesforce Agentforce Labs native /v2/decisions preview. First scored attempt."})
        fees.append({**shared, "reported_usd": "", "tariff_estimate_usd": "0" if usable else "",
                     "evidence_kind": "free_access_tariff" if usable else "unknown",
                     "evidence_basis": "Documented free preview access; no API receipt." if usable else
                                       "Unusable first attempt; no monetary telemetry."})
        correctness.append({"model_id": MID, **{k: row[k] for k in ("item_id", "family_id", "usable", "correct")}})
        usage.append({**base, **{k: row[k] for k in ("sequence", "http", "input_tokens", "output_tokens",
                     "probability_labels_valid", "probabilities_normalized", "argmax_disagrees",
                     "generated_text_observed")}})
    phases = {date: {"attempted": len(phase), "correct": sum(r["correct"] == "True" for r in phase),
                     "usable": sum(r["usable"] == "True" for r in phase),
                     "http_codes": dict(Counter(r["http"] for r in phase)),
                     **distribution([float(r["latency_ms"]) for r in phase])} for date, phase in by_date.items()}
    assert {d: (p["attempted"], p["correct"], p["usable"]) for d, p in phases.items()} == {
        "2026-12-23": (1004, 722, 997), "2026-12-26": (452, 350, 452)}
    assert Counter(r["http"] for r in rows) == {"200": USABLE, "429": 5, "504": 1, "0": 1}
    category_rows = []
    for fid, definition in guide.items():
        bucket = by_family[fid]
        count, correct = len(bucket), sum(r["correct"] == "True" for r in bucket)
        assert count == definition["questions"]
        category_rows.append({"model_id": MID, "model": LABEL, "family_id": fid,
                              "family": definition["display_name"], "n": count, "correct": correct,
                              "accuracy": correct / count, **distribution([float(r["latency_ms"]) for r in bucket])})
    model = {"model_id": MID, "label": LABEL, "role": "Hosted native",
             "configuration": "SalesforceKoaDecisions · Salesforce Agentforce Labs native /v2/decisions preview",
             "n": N, "correct": CORRECT, "valid": USABLE, "accuracy": CORRECT / N, "coverage": USABLE / N,
             "answer_accuracy_among_usable": CORRECT / USABLE,
             "accuracy_upper_if_all_unusable_correct": (CORRECT + N - USABLE) / N,
             "macro_category_accuracy": statistics.mean(r["accuracy"] for r in category_rows),
             **distribution([float(r["latency_ms"]) for r in rows]),
             "input_tokens_known_sum": sum(int(r["input_tokens"]) for r in usage if r["input_tokens"]),
             "collection_dates_toronto": {d: p["attempted"] for d, p in phases.items()},
             "raw_output_tokens_known_sum": USABLE, "nonzero_output_counter_responses": USABLE,
             "no_generated_reasoning_text_observed": True, "zero_generation_attested": False,
             "new_request_failures": N - USABLE, "identity_limit": manifest["model_identity"],
             "new_collection_limit": COLLECTION, "cost_qualification": COST}
    cost = {"model_id": MID, "n": N, "reported_count": 0, "tariff_estimate_count": 0,
            "free_access_tariff_count": USABLE, "unknown_count": N - USABLE, "local_unmeasured_count": 0,
            "reported_subtotal_usd": None, "estimate_only_subtotal_usd": "0", "known_subtotal_usd": "0",
            "known_usd_per_1000": "0", "cost_source": PREVIEW, "cost_qualification": COST}
    write_json(out / AUDIT, {**audit, "sessions_toronto": phases, "scored_retries": 0,
               "endpoint": "https://" + manifest["host"] + manifest["endpoint"], "response_alias": manifest["model"],
               "identity_limit": manifest["model_identity"], "cost_summary": cost,
               "source_plan_sha256": manifest["plan_sha256"], "audited_primaries_sha256": sha(run / "audited_primaries_final.csv"),
               "continuation_receipt_sha256": sha(run / "CONTINUATION_MANIFEST.json")})
    (out / USAGE).write_bytes(gzip.compress(csv_bytes(usage, list(usage[0])), mtime=0))
    return model, cost, (timing, fees, correctness, category_rows)


def refresh_counts(text):
    text = text.replace("65 complete configurations", "66 complete configurations").replace(
        "active graph includes 41", "active graph includes 42")
    text = re.sub(r"Rank (\d+) of 41 qualifying configurations", r"Rank \1 of 41 in the December 17 comparison", text)
    return text.replace("Current ranks are 9/41", "In the December 23 comparison the ranks were 9/41")


def markdown(text, prefix):
    text = refresh_counts(text)
    text = replace_once(text, "## Main comparison", f"[Koa Decisions results]({PAGE}#koa-decisions)\n\n## Main comparison")
    row = re.search(r"^\| REAX 1\.5 · EU text \|.*$", text, re.M).group()
    koa = (f"| {LABEL} | 1072/1,456 | 73.63% | 🟧 538 ms | 🟧 830 ms | ⬜ Free access + ? | "
           f"⬜ Free access + ? | 1449/1,456 | {COST} |")
    text = replace_once(text, row, f"{row}\n{koa}")
    note = (f"## Salesforce Koa Decisions\n\n{NOTE}\n\n{TRADEOFF}\n\n{COLLECTION}\n\n{COST}\n\n"
            f"[Audit]({prefix}{AUDIT}) · [Usage evidence]({prefix}{USAGE}) · [Preview access]({PREVIEW})\n\n")
    return replace_once(text, "## REAX 1.5", note + "## REAX 1.5")


def render_report(parent, out, stats, guide, lookup):
    m = stats["models"][MID]
    style.GROUPS, style.ROLE_COLORS = GROUPS, COLORS
    label = style.model_name(MID, stats["models"])
    groups, rankings = style.category_html(stats, guide, lookup, "")
    html = refresh_counts((parent / "report.html").read_text())
    free = '<td class="cost">Free access + ?</td>'
    coverage = "1449/1456 (99.52%)"
    overall, extra = re.findall(r'<tr data-overall-model="reax_1_5">.*?</tr>', html, re.S)
    start = f'<tr data-overall-model="{MID}"><td>{label}</td>'
    row = (start + '<td>1,072/1,456<small>73.63%</small></td>' + style.speed_cell(m["median_ms"])
           + style.speed_cell(m["p95_ms"]) + free * 2 + f"<td>{coverage}</td></tr>")
    more = start + f'<td>{m["macro_category_accuracy"]:.2%}</td><td>73.63%</td><td>{coverage}</td></tr>'
    html = replace_once(replace_once(html, overall, overall + row), extra, extra + more)
    card, = re.findall(r'<article class="mobile-card" data-overall-model="reax_1_5">.*?</article>', html, re.S)
    band = style.speed_band(m["median_ms"])
    assert style.speed_band(m["p95_ms"]) == band
    mobile = (f'<article class="mobile-card" data-overall-model="{MID}"><h3>{label}</h3><div class="mobile-grid">'
              '<div><strong>73.63%</strong><span>Accuracy · 1,072/1,456</span></div>'
              '<div><strong>1,449/1,456</strong><span>Usable responses</span></div>'
              f'<div style="background:{style.BANDS[band]}" data-mobile-speed-band="{band}"><strong>538 ms</strong><span>Median · Orange</span></div>'
              f'<div style="background:{style.BANDS[band]}" data-mobile-speed-band="{band}"><strong>830 ms</strong><span>p95 · Orange</span></div>'
              '<div><strong>Free access + ?</strong><span>Selected-record cost</span></div>'
              '<div><strong>Free access + ?</strong><span>Cost per 1,000</span></div>'
              f'</div><p>{escape(COST)}</p></article>')
    html = replace_once(html, card, card + mobile)
    for sid, marker, body in [("categories", '<h3 id="group-rules">', groups), ("rankings", '<details class="category"', rankings)]:
        old = section(html, sid)
        html = replace_once(html, old, old.split(marker)[0] + body + "</section>")
    old_cost = section(html, "cost")
    reax_row, = re.findall(r'<tr><td><span class="model-name" style="color:#16728c">REAX 1\.5 · EU text</span></td>.*?</tr>', old_cost)
    fee_row = f'<tr><td>{label}</td>{free * 2}<td>{escape(COST)}</td></tr>'
    html = replace_once(html, old_cost, replace_once(old_cost, reax_row, reax_row + fee_row))
    note = ('<section id="koa-decisions"><h2>Salesforce Koa Decisions · December 23 and 26</h2>'
            + "".join(f"<p>{escape(p)}</p>" for p in (NOTE, TRADEOFF, COLLECTION, COST))
            + f'<p><a href="{AUDIT}">Run audit</a> · <a href="{USAGE}">Item-level usage evidence</a> · '
              f'<a href="{PREVIEW}">Preview access</a></p></section>')
    html = replace_once(html, '<section id="reax15">', note + '<section id="reax15">')
    html = replace_once(html, '<nav><a href="#reax15">', '<nav><a href="#koa-decisions">Koa Decisions</a> · <a href="#reax15">')
    (out / "report.html").write_text(html)
    (out / "README_V5.md").write_text(markdown((parent / "README_V5.md").read_text(), ""))


def build(repo, run):
    parent, out = (repo / "results/releases" / slug for slug in (PARENT, RELEASE))
    original = load(parent / "manifest.json")
    protected = inventory(parent)
    assert protected == {**original["files_sha256"], "manifest.json": sha(parent / "manifest.json")}
    shutil.copytree(parent, out)
    for name in ("manifest.json", "audit_receipt.json"):
        shutil.copyfile(parent / name, out / ("parent_dec23_" + name))
    stats, costs, guide = (load(parent / name) for name in ("statistics.json", "cost_statistics.json", "category_guide.json"))
    model, cost, tables = collect_evidence(run, parent, out, guide)
    stats["models"][MID] = model
    costs["models"][MID] = cost
    stats["ranked_model_ids"].insert(2, MID)
    assert stats["ranked_model_ids"][:4] == ["reference_terra61", "reax_1_5", MID, "fastino_glide_ro27_bf16"]
    stats["version"] = VERSION
    costs["scope"] = "66 complete configurations on the frozen 1,456-question bank with item-level cost evidence."
    write_json(out / "statistics.json", stats)
    write_json(out / "cost_statistics.json", costs)
    proofs = {name: append_ledger(parent, out, name, extra) for name, extra in zip(LEDGERS, tables)}
    lookup = {(r["model_id"], r["family_id"]): r for r in read_csv(out / "all_category_scores.csv")}
    rendered = deepcopy(stats)
    for mid, label in load(out / "display_names.json").items():
        rendered["models"][mid]["label"] = label
    render_figures(out, rendered, costs["models"], guide, lookup, VERSION)
    render_report(parent, out, rendered, guide, lookup)
    selection = (parent / "V5_SELECTION_NOTES.md").read_text()
    selection = selection.replace("65 complete configurations and 41 active graph models",
                                  "66 complete configurations and 42 active graph models")
    (out / "V5_SELECTION_NOTES.md").write_text(selection + "\nSalesforce Koa Decisions (Preview) joins the active comparison on the same bank.\n")
    write_json(out / "audit_receipt.json", {
        "status": "pass", "parent": PARENT, "parent_manifest_sha256": protected["manifest.json"],
        "prior_complete_configurations_retained": 65, "model_added": MID, "bank_questions": N,
        "categories": 43, "appended_ledgers": proofs, "primary_retries": 0})
    current = inventory(out)
    del current["manifest.json"]
    write_json(out / "manifest.json", {**original, "version": VERSION, "publication_status": "audited hosted-model successor",
               "frozen_parent_release": PARENT, "frozen_parent_commit": PARENT_COMMIT,
               "frozen_parent_manifest_sha256": protected["manifest.json"], "main_models": 42, "measured_models": 66,
               "new_files": sorted(current.keys() - protected.keys()),
               "unchanged_files_sha256": {name: digest for name, digest in current.items() if protected.get(name) == digest},
               "files_sha256": current, "source_files_sha256": {name: sha(repo / name) for name in (*SCRIPTS,
                   "scripts/render_system1_v5_reax15_2026_12_23.py")}})
    return out


def promote(repo, out):
    mirror = repo / "docs/v5"
    assert inventory(repo / "results/releases" / PARENT) == inventory(mirror)
    for name, check in inventory(out).items():
        if not (mirror / name).exists() or sha(mirror / name) != check:
            shutil.copyfile(out / name, mirror / name)
    prefix = f"results/releases/{RELEASE}/"
    old_prefix = f"results/releases/{PARENT}/"
    old_cmd = (f"python3 scripts/validate_system1_v5_reax15_2026_12_23.py {old_prefix.rstrip('/')} "
               "results/releases/system1_v5_llm_priced_2026-12-19 --mirror docs/v5 --repo .")
    cmd = f"python3 {SCRIPTS[1]} {prefix.rstrip('/')} {old_prefix.rstrip('/')} --mirror docs/v5 --repo ."
    root = (repo / "README.md").read_text().replace(old_prefix, prefix)
    root = markdown(replace_once(root, old_cmd, cmd), prefix)
    results = (repo / "results/README.md").read_text().replace(f"releases/{PARENT}/report.html)", f"releases/{RELEASE}/report.html)", 1)
    results = replace_once(results, "41 qualifying configurations at exactly 45%", "42 qualifying configurations at exactly 45%")
    results = replace_once(results, "65 complete configurations", "66 complete configurations")
    results = replace_once(results, "The release retains all 56 prior model and cost summaries and 81,536 existing rows in each main ledger.",
                           "This release adds Koa’s 1,456 first attempts and retains the previous 65 model results and 94,640 rows in each main ledger.")
    results = replace_once(results, "- [REAX 1.5 and same-bank comparisons]",
                           f"- [Koa Decisions results](releases/{RELEASE}/report.html#koa-decisions) · [audit](releases/{RELEASE}/{AUDIT}).\n- [REAX 1.5 and same-bank comparisons]")
    historical = old_cmd.replace(" --mirror docs/v5", "")
    scripts = replace_once((repo / "scripts/README.md").read_text(), old_cmd, historical)
    scripts += f"\n## December 26 Salesforce Koa Decisions preview\n\nValidate the frozen parent, Koa evidence and Pages mirror.\n\n```sh\n{cmd}\n```\n"
    workflow = ".github/workflows/system1-v5.yml"
    index = "docs/index.html"
    updates = {"README.md": root, "results/README.md": results, "scripts/README.md": scripts,
               workflow: replace_once((repo / workflow).read_text(), old_cmd, historical + "\n      - run: " + cmd),
               index: replace_once((repo / index).read_text(), "41 qualifying configurations", "42 qualifying configurations")}
    for name, body in updates.items():
        (repo / name).write_text(body)
    layout_file = repo / "scripts/layout_manifest.json"
    layout = load(layout_file)
    for name in (*updates, *SCRIPTS):
        layout["current_files"][name] = sha(repo / name)
    write_json(layout_file, layout)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--run", required=True, type=Path)
    args = parser.parse_args()
    release = build(args.repo, args.run)
    promote(args.repo, release)
    print(release)
