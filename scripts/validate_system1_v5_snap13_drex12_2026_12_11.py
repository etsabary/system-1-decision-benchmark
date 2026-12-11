"""Verify the December 11 native-model successor and exact Pages mirror offline."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from decimal import Decimal
from hashlib import sha256
import html
from html.parser import HTMLParser
import json
import math
from pathlib import Path
import re
import statistics
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree
from zoneinfo import ZoneInfo

import validate_system1_v5_liquid13_lingdt_2026_12_03 as predecessor
import validate_system1_v5_provisional_2026_11_09 as base

REPO = Path(__file__).resolve().parents[1]
VERSION = 'v5-provisional-snap13-drex12'
SCRIPTS = {'scripts/publish_system1_v5_snap13_drex12_2026_12_11.py',
           'scripts/validate_system1_v5_snap13_drex12_2026_12_11.py'}
N, CUTOFF, ORIGINAL = 1456, 656, 51
TORONTO = ZoneInfo('America/Toronto')
HASH = re.compile('[a-f0-9]{64}')
FILES = predecessor.FILES
STATS = ('mean_ms','median_ms','p95_ms')
REDUCERS = (statistics.mean, statistics.median, base.q95)
SPECS = {
    'subq_snap13': ('snap13', 'subq-snap-1.3', 'Subquadratic', 'https://api.subq.ai/v1/systemone', 'subq_snap12'),
    'drex_max_v12': ('drex12', 'drex-max-v1.2', 'Nace', 'https://console.nace.ai/v1/systemone', 'drex_max_v11'),
}
MUTABLE = {*FILES, 'statistics.json', 'cost_statistics.json', 'manifest.json',
           'audit_receipt.json', 'README_V5.md', 'V5_SELECTION_NOTES.md', 'report.html'}


def read_table(dest, prior, receipt, name, model_ids, keys):
    before = predecessor.bytes_of(prior/name)
    assert predecessor.bytes_of(dest/name).startswith(before), name
    dimension = 'family_id' if name == FILES[3] else 'item_id'
    data = defaultdict(dict)
    for row in base.rows(dest/name):
        mid, item = row['model_id'], row[dimension]
        assert item not in data[mid], (name, mid, item)
        data[mid][item] = row
    assert data.keys() == model_ids and all(entries.keys() == keys for entries in data.values()), name
    assert receipt['csv_append_proofs'][name] == {
        'original_rows': ORIGINAL * len(keys), 'appended_rows': len(SPECS) * len(keys),
        'old_csv_bytes_exact_prefix': True, 'original_uncompressed_sha256': sha256(before).hexdigest()}
    return data


def check_latency(target, values):
    for field, reducer in zip(STATS, REDUCERS):
        base.close(target[field], reducer(list(values)))


def check_cohort(stats, old, pairs):
    models = stats['models']
    decisions = stats['supersession_decisions']
    old_decisions = old['supersession_decisions']
    assert decisions[:len(old_decisions)] == old_decisions
    current = decisions[len(old_decisions):]
    assert len(current) in (1, 2)
    assert len({d['new_model_id'] for d in current}) == len(current)
    superseded = old['superseded_model_ids'] + [d['previous_model_id'] for d in current]
    assert any(d['new_model_id'] == 'subq_snap13' for d in current)
    for d in current:
        mid, previous = d['new_model_id'], d['previous_model_id']
        assert previous == SPECS[mid][-1] and previous in old['ranked_model_ids']
        assert d['reason'] and d['decision'] == 'supersede_previous_default_configuration'
        assert pairs[mid]['replacement'] == {'previous_model_id':previous,'reason':d['reason']}
    for mid in SPECS.keys() - {d['new_model_id'] for d in current}:
        assert pairs[mid]['replacement'] is None
    assert stats['superseded_model_ids'] == superseded and len(superseded) == len(set(superseded))
    ordered = sorted(models, key=lambda mid: (-models[mid]['correct'],mid))
    active = [mid for mid in ordered if mid not in superseded and models[mid]['correct'] >= CUTOFF]
    below = [mid for mid in ordered if mid not in superseded and models[mid]['correct'] < CUTOFF]
    assert (active,below) == (stats['ranked_model_ids'],stats['below_cutoff'])
    return active, below, superseded


def verify_money(mid, records, cost):
    kinds = Counter(row['cost_kind'] for row in records)
    reported = sum((Decimal(r['reported_usd']) for r in records if r['reported_usd']), Decimal())
    estimated = sum((Decimal(r['tariff_estimate_usd']) for r in records if r['tariff_estimate_usd']), Decimal())
    observed = reported + estimated if kinds['reported'] + kinds['tariff_estimate'] else None
    assert set(kinds) <= {'reported', 'tariff_estimate', 'unknown'}
    assert (cost['reported_count'],cost['tariff_estimate_count'],cost['unknown_count']) == (
        kinds['reported'],kinds['tariff_estimate'],kinds['unknown'])
    assert cost['actual_charge_unknown_count'] == N-kinds['reported']
    assert cost['local_unmeasured_count'] == cost['free_access_tariff_count'] == 0
    assert cost['model_id'] == mid and cost['n'] == N
    if mid == 'subq_snap13':
        assert kinds == {'unknown':N}, 'Conflicting SubQ tariffs cannot price these requests'
    expected_telemetry = ('reported' if kinds['reported'] == N else
                          'partially reported' if kinds['reported'] else 'unreported')
    assert cost['actual_charge_telemetry'] == expected_telemetry
    for field, alternative in (
        ('reported_subtotal_usd',reported if kinds['reported'] else None),
        ('estimate_only_subtotal_usd',estimated if kinds['tariff_estimate'] else None),
        ('known_subtotal_usd', observed),
        ('known_usd_per_1000', observed/Decimal(N)*1000 if observed is not None else None),
    ):
        assert (Decimal(cost[field]) if cost[field] is not None else None) == alternative


def verify_item(mid, u, t, fee, q, flags):
    alias, provider, endpoint = SPECS[mid][1:4]
    payload = json.dumps({'model':alias, **q['native_input']}, ensure_ascii=False,
                         allow_nan=False, sort_keys=True, separators=(',',':')).encode()
    assert u['payload_sha256'] == sha256(payload).hexdigest()
    assert u['requested_model'] == alias and u['route'] == endpoint and u['provider'] == provider
    assert u['attempt'] == '1' and HASH.fullmatch(u['raw_response_sha256'])
    assert u['family_id'] == t['family_id'] == fee['family_id'] == q['family_id']
    assert u['input_sha256'] == t['input_sha256'] == fee['input_sha256'] == q['native_input_sha256']
    token_record = u['source_record_sha256']
    assert HASH.fullmatch(token_record) and token_record == t['source_record_sha256'] == fee['source_record_sha256']
    assert u['status'] == t['status'] == fee['status'] and flags[0] == (u['status']=='ok')
    assert not flags[1] or flags[0]
    if u['status'] in ('ok','invalid_output'):
        assert u['http_status'] == '200' and u['returned_model'] == alias
    assert u['status'] in {'ok','invalid_output','http_failure','transport_failure'}
    assert t['failure_kind'] == ('usable' if flags[0] else u['status'])
    assert u['collected_at_utc'] == t['collected_at_utc']
    when = datetime.fromisoformat(u['collected_at_utc'].replace('Z','+00:00'))
    assert when.utcoffset() == timedelta()
    assert when.astimezone(TORONTO).date().isoformat() == (
        u['collection_date_toronto']) == t['collection_date_toronto'] == fee['collection_date_toronto']
    assert t['output_counter'] == u['output_tokens']
    assert all(not u[field] or int(u[field]) >= 0 for field in ('input_tokens','output_tokens'))
    assert not (base.boolean(u['generated_text_observed']) and flags[0])
    assert (u['reported_usd'],u['tariff_estimate_usd'],u['cost_kind']) == (
        fee['reported_usd'],fee['tariff_estimate_usd'],fee['evidence_kind'])
    assert bool(u['reported_usd']) == (u['cost_kind']=='reported')
    assert bool(u['tariff_estimate_usd']) == (u['cost_kind']=='tariff_estimate')
    if u['reported_usd']:
        assert Decimal(u['reported_usd']).is_finite() and Decimal(u['reported_usd']) >= 0
    if u['tariff_estimate_usd']:
        assert mid == 'drex_max_v12' and u['http_status'] == '200' and u['input_tokens']
        assert Decimal(u['tariff_estimate_usd']) == Decimal('0.00000004')*int(u['input_tokens'])
    value = float(t['latency_ms'])
    assert math.isfinite(value) and value >= 0
    return value


class ReportLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.anchors = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.anchors.add(attrs['id'])
        for name in ('src','href'):
            if name in attrs:
                self.links.append(urlsplit(html.unescape(attrs[name])))


def verify_report(dest, prior, models, active, threshold):
    page = (dest/'report.html').read_text()
    old = (prior/'report.html').read_text()
    section = lambda body, name: re.search(fr'<section id="{name}">.*?</section>',body,re.S).group()
    new = section(page,'dec11-update')
    for mid in SPECS:
        model = models[mid]
        assert html.escape(model['label']) in new
        assert f"{model['correct']:,}/1,456 ({model['accuracy']:.2%})" in new
    historic_label_changes = {
        'nov22-update': ('<th>Active placement</th>','<th>November 22 placement</th>'),
        'nimble-subq-update': ('Today’s main comparison uses 33 active configurations; all measurements are unchanged.',
                              'The November 17 release had 33 active configurations.'),
    }
    for anchor, (before, after) in historic_label_changes.items():
        historic = section(old,anchor)
        assert historic.count(before) == 1
        assert section(page,anchor) == historic.replace(before,after,1), anchor
    assert section(page,'asus-native-screens') == section(old,'asus-native-screens')
    november_readme = re.compile(r'^## November 22[^\n]*\n.*?(?=^## |\Z)',re.S|re.M)
    old_notes = november_readme.search((prior/'README_V5.md').read_text()).group()
    assert old_notes.count('| Active placement |')==1
    actual_notes = november_readme.search((dest/'README_V5.md').read_text()).group().rstrip('\n')
    assert actual_notes == old_notes.replace('| Active placement |','| November 22 placement |',1).rstrip('\n')
    expected_dec3 = section(old,'dec3-update').replace(
        '<h2>December 3 hosted comparisons</h2>',
        '<h2>December 3 hosted comparisons</h2><p>Ranks in this section describe the December 3 release.</p>',1)
    assert section(page,'dec3-update') == expected_dec3
    assert re.findall(r'<article class="mobile-card" data-overall-model="([^"]+)"',page) == active
    for name in ('overview','comparison_accuracy','comparison_latency','comparison_cost'):
        tree = ElementTree.parse(dest/(name+'.svg'))
        metadata = json.loads(tree.find('.//{http://purl.org/dc/elements/1.1/}description').text)
        assert metadata['model_ids']==active and metadata['inclusion_threshold']==threshold
    parser = ReportLinks()
    parser.feed(page)
    for link in parser.links:
        if not link.scheme and not link.netloc:
            assert (dest/unquote(link.path)).is_file() if link.path else link.fragment in parser.anchors, link
    assert 'lists text input as free' in new and 'scenario' in new
    assert ('actual charge is unknown' in new or 'cost chart shows unknown' in new)
    assert 'Per-request monetary' in new


def verify_calibration(path, hashes, pairs):
    source='calibration_diagnostics.json'
    assert path.is_file()==(source in hashes)
    if source not in hashes:
        return
    assert base.sha(path)==hashes[source]
    summary=base.load(path)
    assert summary['models'].keys()==SPECS.keys() and summary['scope'] and summary['method']
    for mid, result in summary['models'].items():
        primary=pairs[mid]['primary_reference']
        paired=pairs[mid]['all_measured_pairs'][primary]
        shared=result['shared_n']
        assert shared==paired['commonly_usable'] and shared>0
        for version,field in (('predecessor','reference_correct_on_common'),('successor','new_correct_on_common')):
            measure=result[version]
            bins=measure['bins']
            assert len(bins)==10 and sum(b['n'] for b in bins)==measure['n']==shared
            assert sum(b['correct'] for b in bins)==paired[field]
            assert 0<=measure['multiclass_brier']<=2 and math.isfinite(measure['log_loss'])
            assert 0<=measure['incorrect_selected_probability_at_least_point9']<=shared-paired[field]
            assert all(0<=b['confidence_sum']<=b['n'] and 0<=b['correct']<=b['n'] for b in bins)
            expected_error=sum(abs(b['confidence_sum']-b['correct']) for b in bins)/shared
            base.close(measure['selected_probability_ece_10_equal_width_bins'],expected_error)


def validate(dest, prior, mirror=None, validate_parent=True):
    if validate_parent:
        predecessor.validate(prior, REPO/'results/releases/system1_v5_baseten_ms_deepseek_2026-11-22')
    manifest = base.check_manifest(dest)
    assert manifest['version'] == VERSION
    assert manifest['frozen_dec3_v5_manifest_sha256'] == base.sha(prior/'manifest.json')
    assert manifest['source_files_sha256'].keys() == SCRIPTS
    for name, digest in manifest['source_files_sha256'].items():
        assert base.sha(REPO/name) == digest
    old, stats = (base.load(root/'statistics.json') for root in (prior,dest))
    models = stats['models']
    assert len(old['models'])==ORIGINAL and models.keys()-old['models'].keys()==SPECS.keys()
    for field in ('questions','categories','minimum_overall_accuracy','inclusion_threshold','selection_bias','rights_warning'):
        assert stats[field] == old[field]
    assert stats['version']==VERSION and stats['questions']==N and stats['categories']==43
    assert stats['inclusion_threshold']['minimum_correct']==CUTOFF
    costs = base.load(dest/'cost_statistics.json')['models']
    old_costs = base.load(prior/'cost_statistics.json')['models']
    assert costs.keys()==models.keys()
    assert all(models[mid]==entry and costs[mid]==old_costs[mid] for mid,entry in old['models'].items())
    pairs = base.load(dest/'dec11_paired_comparisons.json')
    active, below, superseded = check_cohort(stats,old,pairs)
    for key in ('questions','categories','minimum_overall_accuracy','inclusion_threshold','superseded_model_ids'):
        assert manifest[key] == stats[key]
    assert (manifest['measured_models'],manifest['main_models']) == (len(models),len(active))
    old_manifest = base.load(prior/'manifest.json')
    for key in ('partial_screen_models','partial_records_per_ledger','dec3_screen_models','dec3_screen_records'):
        assert manifest[key] == old_manifest[key]
    for name in ('manifest.json','audit_receipt.json'):
        assert (dest/f'parent_dec3_{name}').read_bytes() == (prior/name).read_bytes()
    receipt=base.load(dest/'audit_receipt.json')
    assert receipt['status']=='pass' and receipt['no_scored_retries'] is True and receipt['readiness_excluded'] is True
    assert receipt['prior_primary_rows_and_objects_unchanged'] is True
    assert receipt['source_release']==prior.name and receipt['source_manifest_sha256']==base.sha(prior/'manifest.json')
    assert set(receipt['models_added'])==SPECS.keys() and receipt['base_models_retained']==ORIGINAL
    assert (receipt['main_configurations'],receipt['below_cutoff_configurations'],receipt['superseded_configurations']) == (
        len(active),len(below),len(superseded))
    for key in ('timing','cost','correctness'):
        assert receipt[f'individual_{key}_records']==len(models)*N
    hashes = receipt['collection_source_sha256']
    assert all(HASH.fullmatch(value) and not Path(name).is_absolute() and '..' not in Path(name).parts
               for name,value in hashes.items())
    assert receipt['source_measurement_summary_sha256']==hashes['model_results.json']
    assert HASH.fullmatch(receipt['approval_sha256'])
    protected={str(p.relative_to(prior)) for p in prior.rglob('*') if p.is_file()
               and p.suffix not in ('.png','.svg') and p.name not in MUTABLE}
    assert protected==receipt['unchanged_files_sha256'].keys()==manifest['unchanged_files_sha256'].keys()
    for name,digest in receipt['unchanged_files_sha256'].items():
        assert base.sha(prior/name)==base.sha(dest/name)==manifest['unchanged_files_sha256'][name]==digest
    questions={q['id']:q for q in base.jsonlines(dest/'questions_1456.jsonl')}
    families=defaultdict(list)
    for item,q in questions.items():
        families[q['family_id']].append(item)
    assert len(questions)==N and len(families)==43 and len(families['F33'])==200
    timing, fees, flags, categories = (
        read_table(dest,prior,receipt,name,models.keys(),families.keys() if name==FILES[3] else questions.keys())
        for name in FILES)
    truths={mid:{item:(base.boolean(row['usable']),base.boolean(row['correct']))
                 for item,row in model_rows.items()} for mid,model_rows in flags.items()}
    usage=defaultdict(dict)
    for row in base.rows(dest/'dec11_usage_evidence.csv.gz'):
        mid, item = row['model_id'], row['item_id']
        assert item not in usage[mid]
        usage[mid][item]=row
    audits=base.load(dest/'dec11_model_audits.json')
    assert audits.keys()==pairs.keys()==usage.keys()==SPECS.keys()
    for mid,(folder,alias,provider,endpoint,reference) in SPECS.items():
        a,m,c,p=audits[mid],models[mid],costs[mid],pairs[mid]
        data=usage[mid]
        assert data.keys()==questions.keys()
        assert [int(r['sequence']) for r in data.values()]==list(range(1,N+1))
        assert (a['requested_model'],a['declared_model'],a['provider'],a['route'],a['precision']) == (
            alias,alias,provider,endpoint,'unspecified')
        assert a['first_primaries_only'] is True and a['scored_retries']==0 and a['readiness_excluded'] is True
        assert a['source_item_evidence_sha256']==hashes[f'{folder}/item_evidence.jsonl']
        assert all(HASH.fullmatch(a[key]) for key in ('run_manifest_sha256','readiness_sha256'))
        elapsed={item:verify_item(mid,u,timing[mid][item],fees[mid][item],questions[item],truths[mid][item])
                 for item,u in data.items()}
        correct,valid=sum(flag[1] for flag in truths[mid].values()),sum(flag[0] for flag in truths[mid].values())
        assert a['n']==m['n']==N and m['correct']==a['correct']==correct and m['valid']==a['usable']==valid
        assert m['new_request_failures']==N-valid
        assert (a['statuses'],a['returned_model_counts']) == (
            dict(Counter(r['status'] for r in data.values())),
            dict(Counter(r['returned_model'] for r in data.values() if r['status'] in ('ok','invalid_output'))))
        assert a['collection_dates_toronto']==m['collection_dates_toronto']==dict(Counter(
            r['collection_date_toronto'] for r in data.values()))
        for key,value in (('accuracy',correct/N),('coverage',valid/N),
                          ('accuracy_upper_if_all_unusable_correct',(correct+N-valid)/N)):
            base.close(m[key],value)
        if valid:
            base.close(m['answer_accuracy_among_usable'],correct/valid)
        else:
            assert m['answer_accuracy_among_usable'] is None
        for target in (a,m):
            check_latency(target,elapsed.values())
        for fid, items in families.items():
            cat=categories[mid][fid]
            n=len(items)
            right=sum(truths[mid][item][1] for item in items)
            assert int(cat['n'])==n and int(cat['correct'])==right
            base.close(cat['accuracy'],right/n)
            check_latency(cat,[elapsed[item] for item in items])
        base.close(m['macro_category_accuracy'],statistics.mean(float(cat['accuracy']) for cat in categories[mid].values()))
        assert a['cost_summary']==c
        verify_money(mid,list(data.values()),c)
        for kind in ('input','output'):
            counters=[int(r[f'{kind}_tokens']) for r in data.values() if r[f'{kind}_tokens']]
            assert a[f'known_{kind}_counter_count']==len(counters) and a[f'raw_{kind}_tokens']==sum(counters)
        assert a['nonzero_output_counter_count']==sum(int(r['output_tokens'] or 0)>0 for r in data.values())
        assert a['generated_text_count']==sum(base.boolean(r['generated_text_observed']) for r in data.values())
        assert a['http_429_count']==sum(r['http_status']=='429' for r in data.values())
        assert p['primary_reference']==reference and p['all_measured_pairs'].keys()==models.keys()-{mid}
        for other, outcomes in p['all_measured_pairs'].items():
            predecessor.validate_pair(outcomes,truths[mid],truths[other])
        cat_refs={reference,'subq_snap_1_1'} if mid=='subq_snap13' else {reference}
        assert p['matched_category_pairs'].keys()==cat_refs
        for other,categories_by_family in p['matched_category_pairs'].items():
            assert categories_by_family.keys()==families.keys()
            for fid, outcome in categories_by_family.items():
                ids=families[fid]
                predecessor.validate_pair(outcome,{i:truths[mid][i] for i in ids},{i:truths[other][i] for i in ids})
    verify_calibration(dest/'dec11_calibration_diagnostics.json',hashes,pairs)
    verify_report(dest,prior,models,active,stats['inclusion_threshold'])
    for p in dest.glob('dec11*.json'):
        assert not re.search(r'/Users/|SUBQ_API|NACE_API_KEY|sk-or-v1-|"choice"\s*:',p.read_text())
    base.check_markdown_links(dest)
    if mirror:
        assert base.check_manifest(mirror)==manifest
        assert (mirror/'manifest.json').read_bytes()==(dest/'manifest.json').read_bytes()
    print(f'PASS: {len(models)} complete, {len(active)} active, {len(SPECS)*N:,} new primaries; exact predecessor prefixes, '
          'costs, dates, payloads, paired category outcomes and report links validated')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('release',type=Path)
    cli.add_argument('parent',type=Path)
    cli.add_argument('--mirror',type=Path)
    args=cli.parse_args()
    validate(args.release,args.parent,args.mirror)
