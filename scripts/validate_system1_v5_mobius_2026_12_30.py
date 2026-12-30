"""Verify the MOBIUS successor from published evidence without network calls."""
import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import re
import statistics
from xml.etree import ElementTree
from zoneinfo import ZoneInfo

from validate_system1_v5_koa_2026_12_26 import CHARTS, LEDGERS, N, inventory, load, rows, sha

MODELS = {"mobius_1": (1102, 1016947, "vllm-sr/mobius-1"),
          "mobius_1_flash": (1012, 881111, "vllm-sr/mobius-1-flash")}


def validate(out, parent, repo, mirror):
    before, after = inventory(parent), inventory(out)
    manifest = load(out / "manifest.json")
    assert before == {**load(parent / "manifest.json")["files_sha256"], "manifest.json": before["manifest.json"]}
    assert after == {**manifest["files_sha256"], "manifest.json": after["manifest.json"]}
    assert manifest["frozen_parent_manifest_sha256"] == after["parent_dec26_manifest.json"] == before["manifest.json"]
    assert after["parent_dec26_audit_receipt.json"] == before["audit_receipt.json"]
    assert manifest["main_models"] == 44 and manifest["measured_models"] == 68
    assert manifest["unchanged_files_sha256"] == {k:v for k,v in before.items() if after[k] == v}
    allowed = {*LEDGERS, "statistics.json", "cost_statistics.json", "manifest.json", "audit_receipt.json",
               "README_V5.md", "report.html", "V5_SELECTION_NOTES.md"}
    assert all(k in allowed or Path(k).stem in CHARTS or after[k] == v for k,v in before.items())
    for name, checksum in manifest["source_files_sha256"].items():
        assert sha(repo / name) == checksum
    stats, prior = (load(folder / "statistics.json") for folder in (out, parent))
    costs = load(out / "cost_statistics.json")
    for old, current in ((prior, stats), (load(parent / "cost_statistics.json"), costs)):
        assert set(current["models"]) == {*old["models"], *MODELS}
        assert all(current["models"][k] == v for k,v in old["models"].items())
    for key in prior.keys() - {"models", "version", "ranked_model_ids"}:
        assert stats[key] == prior[key]
    ids = stats["ranked_model_ids"]
    assert [mid for mid in ids if mid not in MODELS] == prior["ranked_model_ids"]
    assert len(ids) == 44 and ids[2] == "mobius_1" and ids[9] == "mobius_1_flash"
    scores = [stats["models"][mid]["correct"] for mid in ids]
    assert scores == sorted(scores, reverse=True) and min(scores) >= 656
    questions = {q["id"]: q for q in map(json.loads, (out/"questions_1456.jsonl").read_text().splitlines())}
    assert len(questions) == N
    proof = load(out/"audit_receipt.json")
    assert proof["primary_retries"] == 0
    tails = []
    for name in LEDGERS:
        assert (out/name).read_bytes().startswith((parent/name).read_bytes())
        size = 43 if name == "all_category_scores.csv" else N
        records = rows(out/name)
        assert len(records) == 68 * size
        assert proof["appended_ledgers"][name] == dict(parent_sha256=before[name],new_sha256=after[name],appended_rows=2*size)
        tails.append(records[-2*size:])
    usage = rows(out/"mobius_usage.csv.gz")
    assert len(usage) == 2*N
    timing, fees, answers, categories = tails
    audits = load(out/"mobius_audit.json")
    html = (out/"report.html").read_text()
    for mid, (hits, tokens, identity) in MODELS.items():
        model, cost, audit = stats["models"][mid], costs["models"][mid], audits[mid]
        times, charges, flags, counters = [
            {r["item_id"]: r for r in table if r["model_id"] == mid} for table in (timing, fees, answers, usage)]
        assert times.keys() == charges.keys() == flags.keys() == counters.keys() == questions.keys()
        for item, q in questions.items():
            t, f, a, u = times[item], charges[item], flags[item], counters[item]
            assert t["family_id"] == f["family_id"] == a["family_id"] == u["family_id"] == q["family_id"]
            assert t["input_sha256"] == f["input_sha256"] == u["input_sha256"] == q["native_input_sha256"]
            assert t["source_record_sha256"] == f["source_record_sha256"] == u["source_record_sha256"]
            assert re.fullmatch("[a-f0-9]{64}", t["source_record_sha256"])
            assert datetime.fromisoformat(t["collected_at_utc"]).astimezone(ZoneInfo("America/Toronto")).date().isoformat() == "2026-12-29"
            assert u["http"] == "200" and u["returned_model"] == identity and t["status"] == "ok"
            assert a["usable"] == u["normalized"] == "True" and a["correct"] in ("True", "False")
            assert u["output_tokens"] == t["output_counter"] == "0" and u["argmax_disagrees"] == "False"
            assert f["evidence_kind"] == "free_access_tariff" and f["tariff_estimate_usd"] == "0" and not f["reported_usd"]
        assert cost["reported_count"] == 0 and cost["reported_subtotal_usd"] is None and cost["free_access_tariff_count"] == N
        assert model["input_tokens"] == sum(int(r["input_tokens"]) for r in counters.values()) == tokens
        assert model["valid"] == audit["valid"] == N and model["accuracy"] == hits/N
        assert model["correct"] == audit["correct"] == sum(r["correct"] == "True" for r in flags.values()) == hits
        samples = [float(t["latency_ms"]) for t in times.values()]
        assert min(samples) > 0 and statistics.median(samples) == model["median_ms"] == audit["median_ms"]
        assert statistics.quantiles(samples,n=20,method="inclusive")[-1] == model["p95_ms"] == audit["p95_ms"]
        group = {r["family_id"]:r for r in categories if r["model_id"] == mid}
        assert len(group) == 43
        for fid, row in group.items():
            bucket = [a for a in flags.values() if a["family_id"] == fid]
            assert len(bucket) == int(row["n"])
            assert int(row["correct"]) == sum(a["correct"] == "True" for a in bucket) == audit["categories"][fid]["correct"]
            assert float(row["accuracy"]) == int(row["correct"])/len(bucket)
        assert html.count(f'data-model="{mid}"') >= 43
    reax = {r["item_id"]:r["correct"] for r in rows(parent/LEDGERS[2]) if r["model_id"] == "reax_1_5"}
    pairs = Counter((r["correct"],reax[r["item_id"]]) for r in answers if r["model_id"] == "mobius_1")
    assert pairs["True","False"] == 101 and pairs["False","True"] == 110
    assert re.findall(r'<tr data-overall-model="([^"]+)">',html) == ids*2
    assert re.findall(r'<article class="mobile-card" data-overall-model="([^"]+)">',html) == ids
    assert 'id="mobius"' in html and "68 complete configurations" in html
    for name in CHARTS:
        desc = ElementTree.parse(out/(name+".svg")).find(".//{http://purl.org/dc/elements/1.1/}description")
        assert json.loads(desc.text)["model_ids"] == ids
        assert (out/(name+".png")).read_bytes().startswith(b"\x89PNG")
    if mirror:
        assert inventory(mirror) == after
        root = (repo/"README.md").read_text()
        assert "active graph includes 44" in root and f"{out.name}/comparison_accuracy.png" in root
        assert "75.69%" in root and "69.51%" in root
    print("Verified both MOBIUS runs, 68 configurations, 44 active, 99,008 records per ledger.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release",type=Path)
    parser.add_argument("parent",type=Path)
    parser.add_argument("--repo",required=True,type=Path)
    parser.add_argument("--mirror",type=Path)
    args = parser.parse_args()
    validate(args.release,args.parent,args.repo,args.mirror)
