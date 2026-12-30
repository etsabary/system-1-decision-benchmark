"""Publish two audited MOBIUS text runs against the frozen Koa release."""
from copy import deepcopy
from datetime import datetime
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import statistics
from zoneinfo import ZoneInfo

from publish_system1_v5_koa_2026_12_26 import (
    COLORS, GROUPS, LEDGERS, N, PAGE, RELEASE as PARENT, append_ledger, csv_bytes,
    distribution, inventory, load, read_csv, render_figures, replace_once, section,
    sha, style, write_json,
)

RELEASE = "system1_v5_mobius_2026-12-30"
VERSION = "v5-provisional-mobius-text"
PARENT_COMMIT = "65d764efb8392a92dee6d1b8bf017c97a61d1b5e"
MODELS = {"mobius_1": ("mobius-1", "MOBIUS-1 30B", "reax_1_5"),
          "mobius_1_flash": ("mobius-1-flash", "MOBIUS-1 Flash 9B", "d3_ultra")}
SCRIPTS = ("scripts/publish_system1_v5_mobius_2026_12_30.py", "scripts/validate_system1_v5_mobius_2026_12_30.py")
TERMS = "https://app.vllm-sr.ai/terms"
COST = "Free research access. The API supplied no monetary charges. Commercial pricing is unknown."
NOTES = [
    "REAX 1.5 leads the specialized decision models with 1,111/1,456 (76.30%). MOBIUS-1 30B ranks second "
    "with 1,102 (75.69%), ahead of Salesforce Koa (1,072) and Fastino GLiDE 27B (1,070). "
    "GPT-6.1 Terra remains first overall at 81.59%. MOBIUS-1 answered 101 questions correctly that "
    "REAX missed, and REAX answered 110 correctly that MOBIUS-1 missed.",
    "Quantitative reasoning accounts for much of the difference. REAX scored 147/200 and MOBIUS-1 scored 128/200. "
    "Across the other 42 categories, MOBIUS-1 scored 974/1,256 and REAX scored 964/1,256. "
    "MOBIUS-1 led in scheduling (49/54 vs. 45/54) and spatial tracking (31/35 vs. 28/35). "
    "The quantitative questions were selected around earlier models’ errors. The breakdown describes this particular bank.",
    "MOBIUS-1 Flash 9B scored 1,012/1,456 (69.51%). It matched the 30B model on scheduling (49/54) "
    "and edged it on quantitative reasoning (130/200). Flash struggled with contextual content policy "
    "(13/27) and truth-teller consistency (44/69). Its median and p95 were 1,193 and 1,424 ms, "
    "compared with 1,302 and 3,683 ms for the 30B model. REAX recorded 795 and 1,097 ms.",
    "Both models ran through System Duo’s native text API on December 29, 2026 (Toronto). "
    "Each returned 1,456 usable first attempts, with zero reported output tokens and no generated text observed. "
    "Timings include network overhead and exclude client pacing. " + COST,
]


def canonical_hash(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def add_run(mid, run, bank, guide, stats, costs, tables, usage):
    slug, label, after = MODELS[mid]
    folder = run / slug
    config = load(folder / "manifest.json")
    audit = load(folder / "audit_summary.json")
    terminal = load(folder / "FINAL_TERMINAL.json")
    rows = read_csv(folder / "primaries.csv")
    assert config["model"] == "vllm-sr/" + slug and config["scored_retries"] == 0
    assert config["plan_sha256"] == sha(folder / "plan.jsonl")
    assert [r["record_sha256"] for r in rows] == terminal["record_hashes"]
    assert len(rows) == N and {r["item_id"] for r in rows} == bank.keys()
    timing, fees, correct, categories = tables
    for row in rows:
        item = bank[row["item_id"]]
        record = load(folder / "jobs" / item["id"] / "result.json")
        assert record.pop("record_sha256") == row["record_sha256"] == canonical_hash(record)
        assert record["payload_sha256"] == canonical_hash({"model": config["model"], **item["native_input"]})
        assert record["attempt"] == 1 and record["returned_model"] == config["model"]
        assert record["status"] == "ok" and not record["truncated"] and not record["generated_text_observed"]
        assert row["family"] == item["family_id"] and row["normalized"] == row["usable"] == "True"
        assert row["argmax_disagrees"] == "False" and row["http"] == "200" and row["output_tokens"] == "0"
        assert record["reported_usd"] is None and record["input_tokens"] == int(row["input_tokens"])
        day = datetime.fromisoformat(row["started"]).astimezone(ZoneInfo("America/Toronto")).date().isoformat()
        assert day == "2026-12-29"
        base = dict(model_id=mid, item_id=item["id"], family_id=item["family_id"])
        shared = dict(**base, component="v5_" + mid, input_sha256=item["native_input_sha256"], status="ok",
                      collection_date_toronto=day, source_record_sha256=row["record_sha256"])
        timing.append(dict(**shared, failure_kind="usable", latency_ms=row["latency_ms"], output_counter="0",
                           collected_at_utc=row["started"], collection_date_basis="Request start in America/Toronto",
                           source_origin="System Duo /v1/systemone · " + config["model"]))
        fees.append(dict(**shared, reported_usd="", tariff_estimate_usd="0",
                         evidence_kind="free_access_tariff", evidence_basis=COST))
        correct.append(dict(**base, usable=row["usable"], correct=row["correct"]))
        usage.append(dict(**shared, returned_model=record["returned_model"], input_tokens=row["input_tokens"],
                          output_tokens=0, http=200, normalized=True, argmax_disagrees=False))
    for fid, definition in guide.items():
        bucket = [r for r in rows if r["family"] == fid]
        hits = sum(r["correct"] == "True" for r in bucket)
        assert hits == audit["categories"][fid]["correct"] and len(bucket) == definition["questions"]
        categories.append(dict(model_id=mid, model=label, family_id=fid, family=definition["display_name"],
                               n=len(bucket), correct=hits, accuracy=hits/len(bucket),
                               **distribution([float(r["latency_ms"]) for r in bucket])))
    hits = audit["correct"]
    model = dict(model_id=mid, label=label, role="Hosted native", configuration="System Duo · " + config["model"],
                 n=N, correct=hits, valid=N, accuracy=hits/N, coverage=1.0, answer_accuracy_among_usable=hits/N,
                 accuracy_upper_if_all_unusable_correct=hits/N, input_tokens=audit["known_input_tokens"],
                 macro_category_accuracy=statistics.mean(r["accuracy"] for r in categories if r["model_id"] == mid),
                 collection_dates_toronto={"2026-12-29": N}, raw_output_tokens=0, nonzero_output_counter_responses=0,
                 no_generated_reasoning_text_observed=True, zero_generation_attested=False, new_request_failures=0,
                 identity_limit="API model ID verified. Exact checkpoint and serving precision unverified.",
                 cost_qualification=COST, **distribution([float(r["latency_ms"]) for r in rows]))
    stats["models"][mid] = model
    ids = stats["ranked_model_ids"]
    ids.insert(ids.index(after) + 1, mid)
    costs["models"][mid] = dict(model_id=mid, n=N, reported_count=0, tariff_estimate_count=0,
        free_access_tariff_count=N, unknown_count=0, local_unmeasured_count=0, reported_subtotal_usd=None,
        estimate_only_subtotal_usd="0", known_subtotal_usd="0", known_usd_per_1000="0", cost_source=TERMS,
        cost_qualification=COST)
    return {**audit, "source_plan_sha256": config["plan_sha256"], "primaries_sha256": sha(folder/"primaries.csv"),
            "scored_retries": 0, "cost_qualification": COST}


def refresh(text):
    return (text.replace("66 complete configurations", "68 complete configurations")
            .replace("active graph includes 42", "active graph includes 44")
            .replace("placing second among specialized decision models and third overall, behind REAX 1.5 and GPT-6.1 Terra",
                     "placing third among specialized decision models and fourth overall in the December 30 comparison")
            .replace("All 56 preceding configurations retain their recorded answers.", "The 66 previous configurations retain their recorded answers."))


def markdown(text, prefix):
    text = refresh(text)
    for previous, label, score, median, tail in [
            ("REAX 1.5 · EU text", "MOBIUS-1 30B", "1102/1,456 | 75.69%", "1,302", "3,683"),
            ("D3 Ultra", "MOBIUS-1 Flash 9B", "1012/1,456 | 69.51%", "1,193", "1,424")]:
        old = next(line for line in text.splitlines() if line.startswith("| " + previous + " |"))
        row = f"| {label} | {score} | 🟥 {median} ms | 🟥 {tail} ms | ⬜ Free access | ⬜ Free access | 1456/1,456 | {COST} |"
        text = replace_once(text, old, old + "\n" + row)
    text = replace_once(text, "[Koa Decisions results]", f"[MOBIUS results]({PAGE}#mobius) · [Koa Decisions results]")
    links = (f"[Audit]({prefix}mobius_audit.json) · [Usage evidence]({prefix}mobius_usage.csv.gz) · "
             f"[Research access]({TERMS})")
    return replace_once(text, "## Salesforce Koa Decisions",
                        "\n\n".join(["## MOBIUS-1 and MOBIUS-1 Flash", *NOTES, links, "## Salesforce Koa Decisions"]))


def render_report(parent, out, stats, guide, lookup):
    style.GROUPS, style.ROLE_COLORS = GROUPS, COLORS
    html = refresh((parent / "report.html").read_text())
    free = '<td class="cost" style="background:#edf0f2">Free access<small>Research use</small></td>'
    for mid, (_, label, after) in MODELS.items():
        model = stats["models"][mid]
        name = style.model_name(mid, stats["models"])
        accuracy = f'{model["accuracy"]:.2%}'
        score = f'{model["correct"]:,}/1,456'
        coverage = "1456/1456 (100.00%)"
        overall, extra = re.findall(f'<tr data-overall-model="{after}">.*?</tr>', html, re.S)
        start = f'<tr data-overall-model="{mid}"><td>{name}</td>'
        row = (start + f'<td>{score}<small>{accuracy}</small></td>' + style.speed_cell(model["median_ms"])
               + style.speed_cell(model["p95_ms"]) + free * 2 + f"<td>{coverage}</td></tr>")
        more = start + f'<td>{model["macro_category_accuracy"]:.2%}</td><td>{accuracy}</td><td>{coverage}</td></tr>'
        html = replace_once(replace_once(html, overall, overall + row), extra, extra + more)
        card, = re.findall(f'<article class="mobile-card" data-overall-model="{after}">.*?</article>', html, re.S)
        mobile = (f'<article class="mobile-card" data-overall-model="{mid}"><h3>{name}</h3><div class="mobile-grid">'
                  f'<div><strong>{accuracy}</strong><span>Accuracy · {score}</span></div>'
                  '<div><strong>1,456/1,456</strong><span>Usable responses</span></div>')
        for key, title in (("median_ms", "Median"), ("p95_ms", "p95")):
            band = style.speed_band(model[key])
            mobile += (f'<div style="background:{style.BANDS[band]}" data-mobile-speed-band="{band}">'
                       f'<strong>{model[key]:,.0f} ms</strong><span>{title} · {style.BAND_NAMES[band]}</span></div>')
        mobile += ('<div><strong>Free access</strong><span>Selected-record cost</span></div>'
                   '<div><strong>Free access</strong><span>Cost per 1,000</span></div>'
                   f'</div><p>{COST}</p></article>')
        html = replace_once(html, card, card + mobile)
        costs = section(html, "cost")
        previous = style.model_name(after, stats["models"])
        old, = re.findall(r'<tr><td>' + re.escape(previous) + r'</td>.*?</tr>', costs)
        html = replace_once(html, costs, replace_once(costs, old, old + f'<tr><td>{name}</td>{free * 2}<td>{COST}</td></tr>'))
    groups, rankings = style.category_html(stats, guide, lookup, "")
    for sid, marker, body in [("categories", '<h3 id="group-rules">', groups), ("rankings", '<details class="category"', rankings)]:
        old = section(html, sid)
        html = replace_once(html, old, old.split(marker)[0] + body + "</section>")
    note = ('<section id="mobius"><h2>MOBIUS-1 and MOBIUS-1 Flash · December 29</h2>'
            + "".join(f"<p>{p}</p>" for p in NOTES)
            + '<p><a href="mobius_audit.json">Run audits</a> · <a href="mobius_usage.csv.gz">Usage evidence</a> · '
              f'<a href="{TERMS}">Research access</a></p></section>')
    html = replace_once(html, '<section id="koa-decisions">', note + '<section id="koa-decisions">')
    html = replace_once(html, '<nav>', '<nav><a href="#mobius">MOBIUS results</a> · ')
    (out / "report.html").write_text(html)
    (out / "README_V5.md").write_text(markdown((parent / "README_V5.md").read_text(), ""))


def build(repo, run):
    parent, out = (repo / "results/releases" / slug for slug in (PARENT, RELEASE))
    original = load(parent / "manifest.json")
    protected = inventory(parent)
    assert protected == {**original["files_sha256"], "manifest.json": sha(parent / "manifest.json")}
    shutil.copytree(parent, out)
    for name in ("manifest.json", "audit_receipt.json"):
        shutil.copyfile(parent / name, out / ("parent_dec26_" + name))
    stats, costs, guide = (load(parent / name) for name in ("statistics.json", "cost_statistics.json", "category_guide.json"))
    bank = {r["id"]: r for r in map(json.loads, (parent / "questions_1456.jsonl").read_text().splitlines())}
    tables = [[] for _ in LEDGERS]
    usage = []
    audits = {mid: add_run(mid, run, bank, guide, stats, costs, tables, usage) for mid in MODELS}
    write_json(out / "mobius_audit.json", audits)
    (out / "mobius_usage.csv.gz").write_bytes(gzip.compress(csv_bytes(usage, list(usage[0])), mtime=0))
    stats["version"] = VERSION
    costs["scope"] = "68 complete configurations on the frozen 1,456-question bank with item-level cost evidence."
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
    selection = selection.replace("66 complete configurations and 42 active graph models",
                                  "68 complete configurations and 44 active graph models")
    (out / "V5_SELECTION_NOTES.md").write_text(selection + "\nMOBIUS-1 and MOBIUS-1 Flash join the active comparison on the same bank.\n")
    write_json(out / "audit_receipt.json", {
        "status": "pass", "parent": PARENT, "parent_manifest_sha256": protected["manifest.json"],
        "prior_complete_configurations_retained": 66, "models_added": list(MODELS), "bank_questions": N,
        "categories": 43, "appended_ledgers": proofs, "primary_retries": 0})
    current = inventory(out)
    del current["manifest.json"]
    write_json(out / "manifest.json", {**original, "version": VERSION, "publication_status": "audited hosted-model successor",
               "frozen_parent_release": PARENT, "frozen_parent_commit": PARENT_COMMIT,
               "frozen_parent_manifest_sha256": protected["manifest.json"], "main_models": 44, "measured_models": 68,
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
    old_cmd = (f"python3 scripts/validate_system1_v5_koa_2026_12_26.py {old_prefix.rstrip('/')} "
               "results/releases/system1_v5_reax15_2026-12-23 --mirror docs/v5 --repo .")
    cmd = f"python3 {SCRIPTS[1]} {prefix.rstrip('/')} {old_prefix.rstrip('/')} --mirror docs/v5 --repo ."
    root = (repo / "README.md").read_text().replace(old_prefix, prefix)
    root = markdown(replace_once(root, old_cmd, cmd), prefix)
    results = (repo / "results/README.md").read_text().replace(f"releases/{PARENT}/report.html)", f"releases/{RELEASE}/report.html)", 1)
    results = refresh(results).replace("42 qualifying configurations at exactly 45%", "44 qualifying configurations at exactly 45%")
    results = replace_once(results, "This release adds Koa’s 1,456 first attempts and retains the previous 65 model results and 94,640 rows in each main ledger.",
                           "Both MOBIUS runs add 2,912 first attempts to the previous 96,096 rows in each main ledger.")
    results = replace_once(results, "- [Koa Decisions results]",
                           f"- [MOBIUS results](releases/{RELEASE}/report.html#mobius) · [audit](releases/{RELEASE}/mobius_audit.json).\n- [Koa Decisions results]")
    historical = old_cmd.replace(" --mirror docs/v5", "")
    scripts = replace_once((repo / "scripts/README.md").read_text(), old_cmd, historical)
    scripts += f"\n## December 30 MOBIUS text benchmarks\n\nValidate the frozen parent, MOBIUS evidence and Pages mirror.\n\n```sh\n{cmd}\n```\n"
    workflow = ".github/workflows/system1-v5.yml"
    index = "docs/index.html"
    updates = {"README.md": root, "results/README.md": results, "scripts/README.md": scripts,
               workflow: replace_once((repo / workflow).read_text(), old_cmd, historical + "\n      - run: " + cmd),
               index: replace_once((repo / index).read_text(), "42 qualifying configurations", "44 qualifying configurations")}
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
