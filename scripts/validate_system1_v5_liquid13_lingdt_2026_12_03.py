"""Check the dated December 3 release and optional byte-exact Pages mirror."""
import argparse
import xml.etree.ElementTree as ET
import collections
import gzip
import hashlib
import html
import json
import math
import re
import statistics
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

import validate_system1_v5_baseten_ms_deepseek_2026_11_22 as predecessor
import validate_system1_v5_provisional_2026_11_09 as base

VERSION = 'v5-provisional-liquid13-lingdt'
N = 1456
CUTOFF = 656
FILES = ('timing_evidence.csv.gz', 'cost_evidence.csv.gz',
         'correctness_evidence.csv.gz', 'all_category_scores.csv')
LIQUID = 'liquid13_ultra'
LINGDT = 'lingdt_fast10'
PREVIOUS_ULTRA = 'liquid12_ultra'
SPECS = {
    LIQUID: ('liquid/d1.3-ultra', 'liquid/d1.3-ultra-20261130', 'Liquid', 'liquid', PREVIOUS_ULTRA),
    LINGDT: ('antdigital/lingdt-decision-fast-1.0:free', 'antdigital/lingdt-decision-fast-1.0-20261126',
             'Ant Digital', 'antdigital/fp8', PREVIOUS_ULTRA),
}
HASH = re.compile(r'[0-9a-f]{64}')


def bytes_of(path):
    return gzip.decompress(path.read_bytes()) if path.suffix == '.gz' else path.read_bytes()


def payload_digest(mid, q):
    alias, _, _, tag, _ = SPECS[mid]
    routing = {'only': [tag], 'allow_fallbacks': False, 'require_parameters': True}
    payload = {'model': alias, 'provider': routing, **q['native_input']}
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True, allow_nan=False,
                                     separators=(',', ':')).encode()).hexdigest()


def read_table(dest, prior, receipt, name, model_ids, keys):
    before = bytes_of(prior / name)
    assert bytes_of(dest / name).startswith(before), name
    rows = base.rows(dest / name)
    by_model = collections.defaultdict(dict)
    dimension = 'family_id' if name == FILES[3] else 'item_id'
    for row in rows:
        mid, item = row['model_id'], row[dimension]
        assert item not in by_model[mid], (name, mid, item)
        by_model[mid][item] = row
    assert set(by_model) == model_ids and all(set(r) == keys for r in by_model.values()), name
    proofs = receipt['csv_append_proofs'][name]
    assert proofs == {'original_rows': 50 * len(keys), 'appended_rows': (len(model_ids) - 50) * len(keys),
                      'old_csv_bytes_exact_prefix': True,
                      'original_uncompressed_sha256': hashlib.sha256(before).hexdigest()}
    return by_model


def validate_pair(pair, one, two):
    assert set(one) == set(two)
    mask = [k for k in one if one[k][0] and two[k][0]]
    outcomes = collections.Counter((one[k][1], two[k][1]) for k in one)
    assert pair == {'n': len(one), 'both_correct': outcomes[True, True],
                    'new_only_correct': outcomes[True, False], 'reference_only_correct': outcomes[False, True],
                    'neither_correct': outcomes[False, False], 'commonly_usable': len(mask),
                    'new_correct_on_common': sum(one[k][1] for k in mask),
                    'reference_correct_on_common': sum(two[k][1] for k in mask)}


def check_phase_totals(phases, rows, source_hashes):
    phase_names = ('manifest.json', 'continuation_manifest.json', 'serial_continuation_manifest.json')
    by_sequence = {int(row['sequence']): row for row in rows}
    expected_start = 1
    for name, phase in zip(phase_names, phases, strict=False):
        start, end = phase['first_sequence'], phase['last_sequence']
        assert start == expected_start and start <= end
        assert type(phase['workers']) is int and phase['workers'] > 0
        assert math.isfinite(phase['minimum_worker_start_gap_s']) and phase['minimum_worker_start_gap_s'] > 0
        assert phase['manifest_sha256'] == source_hashes[f'{LIQUID}/{name}']
        expected_start = end+1
        values = [by_sequence[i] for i in range(start,end+1)]
        assert phase['http_429_count'] == sum(row['http_status']=='429' for row in values)
        for key,fn in (('mean_ms',statistics.mean),('median_ms',statistics.median),('p95_ms',base.q95)):
            base.close(phase[key],fn([float(row['latency_ms']) for row in values]))
    assert expected_start-1 == len(rows) and 0 < len(phases) <= len(phase_names)


def check_screens(dest, manifest, receipt, new, questions, flags):
    screens = base.load(dest/'dec3_screen_summary.json')
    assert set(screens) == {LINGDT,LIQUID}-new
    by_model = collections.defaultdict(list)
    for row in base.rows(dest/'dec3_screen_evidence.csv.gz'):
        by_model[row['model_id']].append(row)
    assert set(by_model) == set(screens) and not (set(by_model) & flags.keys())
    assert sum(map(len,by_model.values())) == receipt['screen_records'] == manifest['dec3_screen_records']
    assert set(receipt['screen_models']) == set(screens) and manifest['dec3_screen_models'] == len(screens)
    bound = receipt['collection_source_sha256']
    for mid, screen in screens.items():
        data = by_model[mid]
        n = len(data)
        assert screen['n'] == n and 0 < n < N
        alias, response, vendor, tag, _ = SPECS[mid]
        declared = response + ':free' if mid == LINGDT else response
        assert (screen['requested_model'],screen['declared_snapshot'],screen['returned_model'],
                screen['provider'],screen['provider_tag']) == (alias,declared,response,vendor,tag)
        assert screen['source_item_evidence_sha256'] == bound[f'{mid}/item_evidence.jsonl']
        assert screen['route'] == 'https://openrouter.ai/api/alpha/decisions'
        assert screen['strict_probability_mass_tolerance'] == '0.000001'
        assert screen['first_primaries_only'] is True and screen['scored_retries'] == 0 and screen['readiness_excluded'] is True
        strict = {}
        values = []
        money = []
        choices = correct_choices = rounded = 0
        statuses = collections.Counter()
        days = collections.Counter()
        for seq, row in enumerate(data, 1):
            item = row['item_id']
            q = questions[item]
            assert item not in strict
            assert int(row['sequence']) == seq and row['attempt'] == '1'
            assert row['family_id'] == q['family_id'] and row['input_sha256'] == q['native_input_sha256']
            assert row['requested_model'] == alias and row['payload_sha256'] == payload_digest(mid,q)
            assert HASH.fullmatch(row['source_record_sha256']) and HASH.fullmatch(row['raw_response_sha256'])
            ok, right = base.boolean(row['usable']),base.boolean(row['correct'])
            choice, choice_right = base.boolean(row['choice_only_usable']),base.boolean(row['choice_only_correct'])
            rounding = base.boolean(row['probability_rounding_only'])
            assert not right or ok
            assert not choice_right or choice
            assert (not ok or (choice and right == choice_right))
            assert (not rounding or (choice and not ok and Decimal(row['probability_mass_error']) > Decimal('0.000001')))
            status=row['status']
            assert status in {'ok','invalid_output','transport_failure','http_failure'}
            if status in {'ok','invalid_output'}:
                assert (row['http_status'],row['returned_model'],row['returned_provider'].casefold()) == ('200',response,vendor.casefold())
            assert ok == (status=='ok')
            assert row['completed_at_utc'] == row['collected_at_utc']
            dt = datetime.fromisoformat(row['completed_at_utc'])
            assert dt.utcoffset().total_seconds() == 0
            day = dt.astimezone(ZoneInfo('America/Toronto')).date().isoformat()
            assert day == row['collection_date_toronto']
            days[day] += 1
            statuses[status] += 1
            strict[item] = ok, right
            choices += choice
            correct_choices += choice_right
            rounded += rounding
            value=float(row['latency_ms'])
            assert math.isfinite(value) and value > 0
            values.append(value)
            assert not row['tariff_estimate_usd'] and row['cost_kind'] in {'reported','unknown'}
            if row['cost_kind'] == 'reported':
                amount=Decimal(row['reported_usd'])
                assert amount.is_finite() and amount >= 0
                money.append(amount)
            else:
                assert row['reported_usd'] == ''
        assert screen['status_counts'] == dict(statuses) and screen['collection_dates_toronto'] == dict(days)
        assert screen['category_count'] == len({q['family_id'] for q in (questions[i] for i in strict)})
        assert (screen['strict_usable'],screen['strict_correct']) == (sum(x[0] for x in strict.values()),sum(x[1] for x in strict.values()))
        assert (screen['choice_only_usable'],screen['choice_only_correct'],screen['probability_rounding_only']) == (choices,correct_choices,rounded)
        for key,fn in (('mean_ms',statistics.mean),('median_ms',statistics.median),('p95_ms',base.q95)):
            base.close(screen[key],fn(values))
        cost = screen['cost_summary']
        assert cost['n'] == n and cost['model_id'] == mid
        assert cost['reported_count'] == len(money)
        assert cost['actual_charge_unknown_count'] == cost['unknown_count'] == n-len(money)
        assert cost['tariff_estimate_count'] == cost['free_access_tariff_count'] == cost['local_unmeasured_count'] == 0
        total=sum(money,Decimal(0)) if money else None
        expected = {'reported_subtotal_usd':total,'known_subtotal_usd':total,
                    'known_usd_per_1000':total/Decimal(n)*1000 if money else None}
        for key, value in expected.items():
            assert (Decimal(cost[key]) if cost[key] is not None else None) == value
        refs = {PREVIOUS_ULTRA,'bison1','local_startlux_instant4b'} | new if mid == LINGDT else {PREVIOUS_ULTRA}
        assert set(screen['matched_comparisons']) == refs
        for ref,pair in screen['matched_comparisons'].items():
            validate_pair(pair,strict,{item:flags[ref][item] for item in strict})
        if mid == LINGDT:
            assert n == len(money) == choices == 100 and total == 0 and screen['precision'].casefold() == 'fp8'
            assert statuses['invalid_output'] == rounded == n-screen['strict_usable']
        else:
            marker=screen['stop']
            assert marker['n'] == n and marker['sha256'] == bound[f"{LIQUID}/{marker['marker']}"]
            check_phase_totals(screen['collection_phases'],data,bound)
    return screens


def validate(dest, prior, mirror=None, validate_parent=True):
    repo = Path(__file__).resolve().parents[1]
    if validate_parent:
        predecessor.validate(prior, repo/'results/releases/system1_v5_liquid12_2026-11-17')
    manifest = base.check_manifest(dest)
    assert manifest['version'] == VERSION
    assert manifest['frozen_nov22_v5_manifest_sha256'] == base.sha(prior/'manifest.json')
    expected_scripts = {'scripts/publish_system1_v5_liquid13_lingdt_2026_12_03.py',
                        'scripts/validate_system1_v5_liquid13_lingdt_2026_12_03.py'}
    assert set(manifest['source_files_sha256']) == expected_scripts
    for name, digest in manifest['source_files_sha256'].items():
        assert base.sha(repo / name) == digest
    old = base.load(prior/'statistics.json')
    stats = base.load(dest/'statistics.json')
    models = stats['models']
    new = models.keys() - old['models'].keys()
    assert new <= {LIQUID} and len(old['models']) == 50
    assert stats['version'] == VERSION and stats['questions'] == N and stats['categories'] == 43
    assert stats['inclusion_threshold'] == old['inclusion_threshold']
    assert stats['minimum_overall_accuracy'] == old['minimum_overall_accuracy'] == .45
    assert stats['inclusion_threshold']['minimum_correct'] == CUTOFF
    costs = base.load(dest/'cost_statistics.json')['models']
    old_costs = base.load(prior/'cost_statistics.json')['models']
    assert set(models) == set(costs)
    assert all(models[k] == v and costs[k] == old_costs[k] for k,v in old['models'].items())
    superseded = old['superseded_model_ids'] + ([PREVIOUS_ULTRA] if LIQUID in new else [])
    ranked = sorted((k for k,v in models.items() if v['correct'] >= CUTOFF and k not in superseded),
                    key=lambda k:(-models[k]['correct'], k))
    below = sorted((k for k,v in models.items() if v['correct'] < CUTOFF and k not in superseded),
                   key=lambda k:(-models[k]['correct'], k))
    assert (stats['ranked_model_ids'], stats['below_cutoff'], stats['superseded_model_ids']) == (ranked, below, superseded)
    earlier_decisions = old['supersession_decisions']
    decisions = stats['supersession_decisions']
    assert decisions[:len(earlier_decisions)] == earlier_decisions
    assert len(decisions) == len(earlier_decisions)+len(new)
    if LIQUID in new:
        choice=decisions[-1]
        assert (choice['previous_model_id'],choice['new_model_id'],choice['decision']) == (
            PREVIOUS_ULTRA,LIQUID,'supersede_previous_default_configuration')
    for field in ('questions','categories','minimum_overall_accuracy','inclusion_threshold','superseded_model_ids'):
        assert manifest[field] == stats[field]
    assert manifest['measured_models'] == len(models) and manifest['main_models'] == len(ranked)
    assert manifest['partial_screen_models'] == 3 and manifest['partial_records_per_ledger'] == 300
    for name in ('manifest.json','audit_receipt.json'):
        assert (dest / f'parent_nov22_{name}').read_bytes() == (prior / name).read_bytes()
    receipt = base.load(dest/'audit_receipt.json')
    assert receipt['status'] == 'pass' and receipt['readiness_excluded'] is True and receipt['no_scored_retries'] is True
    assert set(receipt['models_added']) == new and receipt['base_models_retained'] == 50
    assert receipt['source_manifest_sha256'] == base.sha(prior/'manifest.json')
    assert HASH.fullmatch(receipt['source_measurement_summary_sha256']) and HASH.fullmatch(receipt['approval_sha256'])
    source_hashes=receipt['collection_source_sha256']
    assert all(HASH.fullmatch(digest) for digest in source_hashes.values())
    assert source_hashes['model_results.json'] == receipt['source_measurement_summary_sha256']
    for label in ('timing','cost','correctness'):
        assert receipt[f'individual_{label}_records'] == len(models) * N
    assert (receipt['measured_configurations'], receipt['main_configurations'],
            receipt['below_cutoff_configurations'], receipt['superseded_configurations']) == (
           len(models), len(ranked), len(below), len(superseded))
    mutable = {*FILES, 'statistics.json', 'cost_statistics.json', 'manifest.json',
               'audit_receipt.json', 'README_V5.md', 'V5_SELECTION_NOTES.md', 'report.html'}
    protected = {str(p.relative_to(prior)) for p in prior.rglob('*')
                 if p.is_file() and p.suffix not in ('.png','.svg') and p.name not in mutable}
    assert protected == set(receipt['unchanged_files_sha256'])
    assert manifest['unchanged_files_sha256'] == receipt['unchanged_files_sha256']
    for name, digest in receipt['unchanged_files_sha256'].items():
        assert base.sha(prior/name) == base.sha(dest/name) == digest, name
    questions = {q['id']:q for q in base.jsonlines(dest/'questions_1456.jsonl')}
    groups = collections.defaultdict(list)
    for q in questions.values():
        groups[q['family_id']].append(q['id'])
    assert len(questions) == N and len(groups) == 43 and len(groups['F33']) == 200
    timing, fees, flags, cats = (
        read_table(dest, prior, receipt, name, set(models), set(groups) if name == FILES[3] else set(questions))
        for name in FILES)
    usable_correct = {mid:{k:(base.boolean(r['usable']),base.boolean(r['correct'])) for k,r in rr.items()}
                      for mid,rr in flags.items()}
    audits = base.load(dest/'dec3_model_audits.json')
    pairs = base.load(dest/'dec3_paired_comparisons.json')
    evidence = collections.defaultdict(dict)
    usage=dest/'dec3_usage_evidence.csv.gz'
    assert usage.is_file() == bool(new)
    if new:
        for row in base.rows(usage):
            assert row['item_id'] not in evidence[row['model_id']]
            evidence[row['model_id']][row['item_id']] = row
    assert set(audits) == set(pairs) == set(evidence) == new
    for mid in new:
        alias, snapshot, vendor, tag, ref = SPECS[mid]
        a,m,c = audits[mid],models[mid],costs[mid]
        assert a['source_item_evidence_sha256'] == source_hashes[f'{mid}/item_evidence.jsonl']
        assert a['first_primaries_only'] is True and a['scored_retries'] == 0 and a['readiness_excluded'] is True
        for key in ('source_item_evidence_sha256','run_manifest_sha256','readiness_sha256'):
            assert HASH.fullmatch(a[key])
        assert (a['requested_model'],a['declared_snapshot'],a['provider'],a['provider_tag']) == (alias,snapshot,vendor,tag)
        expected_api = 'https://openrouter.ai/api/alpha/decisions'
        assert a['route'] == expected_api and m['role'] == 'Hosted native'
        u_by_item = evidence[mid]
        assert set(u_by_item) == set(questions)
        assert {int(r['sequence']) for r in u_by_item.values()} == set(range(1,N+1))
        kinds = collections.Counter()
        statuses = collections.Counter()
        identities = collections.Counter()
        invalid_finish = collections.Counter()
        timestamps = collections.Counter()
        latencies = {}
        amounts = {'reported':Decimal(0), 'tariff_estimate':Decimal(0)}
        own = usable_correct[mid]
        for item,q in questions.items():
            t,fee,f,u = timing[mid][item],fees[mid][item],flags[mid][item],u_by_item[item]
            ok,right = own[item]
            assert not right or ok
            assert t['family_id'] == fee['family_id'] == f['family_id'] == u['family_id'] == q['family_id']
            assert t['input_sha256'] == fee['input_sha256'] == u['input_sha256'] == q['native_input_sha256']
            assert t['source_record_sha256'] == fee['source_record_sha256'] == u['source_record_sha256']
            assert HASH.fullmatch(t['source_record_sha256']) and payload_digest(mid,q) == u['payload_sha256']
            assert HASH.fullmatch(u['raw_response_sha256'])
            assert t['status'] == fee['status'] == u['status'] and (u['status'] == 'ok') == ok
            assert (u['requested_model'],u['provider_tag'],u['route'],u['attempt']) == (alias,tag,expected_api,'1')
            status = u['status']
            statuses[status] += 1
            assert status in {'ok','invalid_output','transport_failure','http_failure'}
            if status in {'ok','invalid_output'}:
                assert u['http_status']=='200' and u['provider'].casefold()==vendor.casefold()
                assert u['returned_model'] == snapshot
                identities[u['returned_model']] += 1
            assert u['reasoning_requested'] == ''
            assert u['output_tokens'] == t['output_counter']
            for key in ('input_tokens','output_tokens','reasoning_tokens'):
                assert not u[key] or u[key].isdigit(), (mid,item,key)
            assert t['collected_at_utc'] == u['collected_at_utc']
            done = datetime.fromisoformat(t['collected_at_utc'].replace('Z','+00:00'))
            assert done.utcoffset().total_seconds() == 0
            day = done.astimezone(ZoneInfo('America/Toronto')).date().isoformat()
            assert t['collection_date_toronto'] == fee['collection_date_toronto'] == day
            timestamps[day] += 1
            latencies[item] = seconds = float(t['latency_ms'])
            assert math.isfinite(seconds) and seconds >= 0
            kind = fee['evidence_kind']
            assert kind in {'reported','tariff_estimate','unknown'}
            assert (fee['reported_usd'],fee['tariff_estimate_usd'],kind) == (
                    u['reported_usd'],u['tariff_estimate_usd'],u['cost_kind'])
            assert bool(fee['reported_usd']) == (kind=='reported')
            assert bool(fee['tariff_estimate_usd']) == (kind=='tariff_estimate')
            kinds[kind] += 1
            if kind in amounts:
                amount = Decimal(fee['reported_usd'] or fee['tariff_estimate_usd'])
                assert amount.is_finite() and amount >= 0
                amounts[kind] += amount
        valid, right = sum(ok for ok,right in own.values()),sum(right for ok,right in own.values())
        assert a['n'] == m['n'] == N and a['correct'] == m['correct'] == right and a['usable'] == m['valid'] == valid
        assert m['new_request_failures'] == N-valid
        assert (a['statuses'],a['returned_model_counts'],a['invalid_finish_reasons']) == tuple(map(dict,(statuses,identities,invalid_finish)))
        assert a['collection_dates_toronto'] == m['collection_dates_toronto'] == dict(timestamps)
        for key,value in [('accuracy',right/N),('coverage',valid/N),('accuracy_upper_if_all_unusable_correct',(right+N-valid)/N)]:
            base.close(m[key],value)
        if valid:
            base.close(m['answer_accuracy_among_usable'],right/valid)
        else:
            assert m['answer_accuracy_among_usable'] is None
        for key,fn in [('mean_ms',statistics.mean),('median_ms',statistics.median),('p95_ms',base.q95)]:
            base.close(m[key],fn(latencies.values()))
            base.close(a[key],fn(latencies.values()))
        for family,items in groups.items():
            cr = cats[mid][family]
            total = len(items)
            correct = sum(own[item][1] for item in items)
            assert (int(cr['n']),int(cr['correct'])) == (total,correct)
            base.close(cr['accuracy'],correct/total)
            values = [latencies[item] for item in items]
            for key,fn in [('mean_ms',statistics.mean),('median_ms',statistics.median),('p95_ms',base.q95)]:
                base.close(cr[key],fn(values))
        base.close(m['macro_category_accuracy'],statistics.mean(float(x['accuracy']) for x in cats[mid].values()))
        assert c == a['cost_summary'] and c['n'] == N and c['model_id'] == mid
        assert (c['reported_count'],c['tariff_estimate_count'],c['unknown_count']) == (
                kinds['reported'],kinds['tariff_estimate'],kinds['unknown'])
        assert c['actual_charge_unknown_count'] == N-kinds['reported']
        assert c['local_unmeasured_count'] == c['free_access_tariff_count'] == 0
        expected_total = sum(amounts.values(),Decimal(0)) if kinds['reported'] or kinds['tariff_estimate'] else None
        money_fields = [('reported_subtotal_usd',amounts['reported'] if kinds['reported'] else None),
                        ('estimate_only_subtotal_usd',amounts['tariff_estimate'] if kinds['tariff_estimate'] else None),
                        ('known_subtotal_usd',expected_total),
                        ('known_usd_per_1000',expected_total/Decimal(N)*1000 if expected_total is not None else None)]
        for key,value in money_fields:
            assert (Decimal(c[key]) if c[key] is not None else None) == value, (mid,key)
        assert a['raw_output_tokens'] == sum(int(x['output_tokens'] or '0') for x in u_by_item.values())
        assert a['known_output_counter_count'] == sum(bool(x['output_tokens']) for x in u_by_item.values())
        assert a['reported_zero_reasoning_count'] == sum(x['reasoning_tokens']=='0' for x in u_by_item.values())
        assert a['nonzero_reasoning_count'] == sum(x['reasoning_tokens'] not in ('0','') for x in u_by_item.values())
        assert a['reasoning_text_count'] == sum(base.boolean(x['reasoning_text_present']) for x in u_by_item.values())
        check_phase_totals(a['collection_phases'],[
            {**row,'latency_ms':latencies[item]} for item,row in u_by_item.items()],source_hashes)
        assert pairs[mid]['primary_reference'] == ref
        analyses = pairs[mid]['all_measured_pairs']
        assert set(analyses) == set(models)-{mid}
        for other,table in analyses.items():
            validate_pair(table, own, usable_correct[other])
    screens = check_screens(dest,manifest,receipt,new,questions,usable_correct)
    page = (dest/'report.html').read_text()
    prior_page = (prior/'report.html').read_text()
    def content(document,anchor):
        return re.search(fr'<section id="{anchor}">.*?</section>',document,re.S).group()
    for anchor in ('nov22-update','asus-native-screens','nimble-subq-update'):
        assert content(page,anchor) == content(prior_page,anchor),anchor
    section=content(page,'dec3-update')
    assert html.escape(screens[LINGDT]['label'].removesuffix(' · free')) in section
    assert f"{screens[LINGDT]['strict_correct']}/100" in section and f"{screens[LINGDT]['choice_only_correct']}/100" in section
    if LIQUID in new:
        m=models[LIQUID]
        assert f"{m['correct']:,}/1,456 ({m['accuracy']:.2%})" in section
    else:
        assert stats['ranked_model_ids'] == old['ranked_model_ids']
        assert (dest/'cost_statistics.json').read_bytes() == (prior/'cost_statistics.json').read_bytes()
        for filename in FILES:
            assert (dest/filename).read_bytes() == (prior/filename).read_bytes()
    assert re.findall(r'<article class="mobile-card" data-overall-model="([^"]+)"',page) == ranked
    for name in ('comparison_accuracy','comparison_latency','comparison_cost'):
        assert f'src="{name}.png"' in page
        tree=ET.parse(dest/(name+'.svg'))
        metadata=json.loads(tree.find('.//{http://purl.org/dc/elements/1.1/}description').text)
        assert metadata['model_ids'] == ranked and metadata['inclusion_threshold'] == stats['inclusion_threshold']
    for p in dest.glob('dec3*.json'):
        assert not re.search(r'/Users/|OPENROUTER_API_KEY|sk-or-v1-|"choice"\s*:',p.read_text())
    base.check_markdown_links(dest)
    if mirror:
        assert base.check_manifest(mirror) == manifest
        assert (mirror/'manifest.json').read_bytes() == (dest/'manifest.json').read_bytes()
    print(f'PASS: {len(models)} complete, {len(ranked)} active, {len(new)*N:,} new full-bank primaries, {manifest["dec3_screen_records"]:,} separate screen records; '
          'historical prefixes, paired outcomes, exact cutoff, charges, payloads and strict versus choice-only screen outcomes verify.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('release',type=Path)
    parser.add_argument('parent',type=Path)
    parser.add_argument('--mirror',type=Path)
    args = parser.parse_args()
    validate(args.release,args.parent,args.mirror)
