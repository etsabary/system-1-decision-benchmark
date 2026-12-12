"""Validate the full T-Decision result and separately denominated speed screens offline."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from statistics import mean, median
from urllib.parse import unquote
from xml.etree import ElementTree
from zoneinfo import ZoneInfo

import validate_system1_v5_provisional_2026_11_09 as base
import validate_system1_v5_snap13_drex12_2026_12_11 as previous
from validate_system1_v5_liquid13_lingdt_2026_12_03 import bytes_of, validate_pair

REPO = Path(__file__).resolve().parents[1]
PARENT_NAME = 'system1_v5_snap13_drex12_2026-12-11'
VERSION = 'v5-provisional-t-decision'
SCRIPTS = ('scripts/publish_system1_v5_t_decision_2026_12_11.py',
           'scripts/validate_system1_v5_t_decision_2026_12_11.py')
FULL = 't_decision_1_9b_q5km_llamacpp_ctx4096_lan'
SPECS = {
    't_decision_1_2b_q8_0_llamacpp_ctx4096_lan': ('t-decision-1-2b-q8-0','Q8_0',50,16,50,[0.47,0.53]),
    't_decision_1_4b_q4km_llamacpp_ctx4096_lan': ('t-decision-1-4b-q4-k-m','Q4_K_M',50,27,26,[0.47,0.53]),
    FULL: ('t-decision-1-9b-q5-k-m','Q5_K_M',1456,807,209,[0.55,0.45]),
}
N, CUTOFF, ORIGINAL = 1456, 656, 53
SCREENS = SPECS.keys()-{FULL}
REFERENCES = {'d3_flash_9b_q4km_llamacpp_ctx4096_lan','singvl_s1_4b_q4km_llamacpp_ctx4096_lan','local_startlux_instant4b'}
TABLES = ('timing_evidence.csv.gz','cost_evidence.csv.gz','correctness_evidence.csv.gz','all_category_scores.csv')
MUTABLE = {*TABLES,'statistics.json','cost_statistics.json','manifest.json','audit_receipt.json',
           'README_V5.md','V5_SELECTION_NOTES.md','report.html'}
USAGE_COLUMNS = {'model_id','item_id','family_id','sequence','attempt','input_sha256','payload_sha256',
                 'source_record_sha256','raw_response_sha256','completed_utc','collection_date_toronto',
                 'requested_model','returned_model','http_status','status','input_tokens','output_tokens',
                 'generated_text_observed','cost_kind'}
HASH = re.compile(r'[a-f0-9]{64}')
TORONTO = ZoneInfo('America/Toronto')


def grouped(path,key='item_id'):
    result=defaultdict(dict)
    for row in base.rows(path):
        group=row['model_id']
        assert row[key] not in result[group],(path.name,group,row[key])
        result[group][row[key]]=row
    return result


def check_timing(summary,values):
    values=list(values)
    for key,metric in (('median_ms',median),('p95_ms',base.q95),('mean_ms',mean)):
        base.close(summary[key],metric(values))


def check_append(dest, prior, receipt, models, questions, families):
    result=[]
    for name in TABLES:
        prior_csv=bytes_of(prior/name)
        assert bytes_of(dest/name).startswith(prior_csv),name
        category=name==TABLES[-1]
        actual=grouped(dest/name,'family_id' if category else 'item_id')
        keys=families.keys() if category else questions.keys()
        assert actual.keys()==models.keys() and all(group.keys()==keys for group in actual.values()),name
        assert receipt['csv_append_proofs'][name]=={
            'original_rows':ORIGINAL*len(keys),'appended_rows':len(keys),'old_csv_bytes_exact_prefix':True,
            'original_uncompressed_sha256':sha256(prior_csv).hexdigest()},name
        result.append(actual)
    return result


def check_cost(summary,mid,n):
    assert summary['model_id']==mid and summary['n']==summary['local_unmeasured_count']==n
    assert all(summary[k]==0 for k in ('reported_count','tariff_estimate_count','free_access_tariff_count','unknown_count'))
    assert all(summary[k] is None for k in
        ('reported_subtotal_usd','estimate_only_subtotal_usd','known_subtotal_usd','known_usd_per_1000'))


def check_rows(mid, audit, usage, timing, fees, correctness, questions):
    alias,precision,n,correct,slow,split=SPECS[mid]
    assert len(usage)==n and usage.keys()==timing.keys()==fees.keys()==correctness.keys()
    assert list(int(row['sequence']) for row in usage.values())==list(range(1,n+1))
    assert (audit['n'],audit['correct'],audit['usable'])==(n,correct,n)
    assert audit['model_id']==mid and audit['endpoint']=='LAN router /v1/systemone'
    assert audit['requested_model']==audit['returned_model']==alias and audit['precision']==precision
    assert audit['readiness_excluded'] is audit['first_primaries_only'] is True and audit['scored_retries']==0
    assert audit['zero_generation_attested'] is False and audit['raw_output_tokens']==audit['generated_text_count']==0
    assert audit['scope']==('full_bank' if mid==FULL else 'partial_speed_stop')
    serving=audit['serving_configuration']
    assert all(serving[k]==4096 for k in ('context_tokens','batch_tokens','microbatch_tokens'))
    assert serving['devices']==['CUDA0','RPC0'] and serving['tensor_split']==split
    assert serving['cache_prompt'] is serving['context_shift'] is False
    assert serving['parallel_slots']==1 and serving['gpu_layer_setting']==99
    assert serving['weight_preset_filename']==f'T-Decision-1-{alias.split("-")[3].upper()}-{precision}-rpc-compat.gguf'
    assert all(HASH.fullmatch(audit[k]) for k in
               ('source_run_manifest_sha256','source_admission_sha256','source_terminal_sha256'))
    assert audit['publisher_token_lengths']['matched']==audit['publisher_token_lengths']['reported']==n
    assert audit['publisher_token_lengths']['max_all_inputs']==1614
    check_cost(audit['cost_summary'],mid,n)
    dates=Counter()
    elapsed={}
    for item,u in usage.items():
        q=questions[item]
        t,c,f=timing[item],fees[item],correctness[item]
        assert set(u)==USAGE_COLUMNS and u['attempt']=='1'
        assert u['requested_model']==u['returned_model']==alias and u['status']=='ok' and u['http_status']=='200'
        assert base.boolean(f['usable']) and t['failure_kind']=='usable'
        assert not base.boolean(u['generated_text_observed']) and u['output_tokens']==t['output_counter']=='0'
        assert 0<int(u['input_tokens'])<=1614
        for row in (u,t,c,f):
            assert row['model_id']==mid and row['family_id']==q['family_id']
        for row in (u,t,c):
            assert row['status']=='ok' and row['input_sha256']==q['native_input_sha256']
            assert row['source_record_sha256']==u['source_record_sha256']
            assert row['collection_date_toronto']==u['collection_date_toronto']
        assert all(HASH.fullmatch(u[k]) for k in ('source_record_sha256','raw_response_sha256'))
        payload=json.dumps({'model':alias,**q['native_input']},ensure_ascii=False,allow_nan=False,
                           sort_keys=True,separators=(',',':')).encode()
        assert u['payload_sha256']==sha256(payload).hexdigest()
        assert u['completed_utc']==t['collected_at_utc']
        when=datetime.fromisoformat(u['completed_utc'].replace('Z','+00:00'))
        assert when.utcoffset()==timedelta()
        day=when.astimezone(TORONTO).date().isoformat()
        assert day==u['collection_date_toronto']=='2026-12-11'
        dates[day]+=1
        assert u['cost_kind']==c['evidence_kind']=='local_unmeasured'
        assert c['reported_usd']==c['tariff_estimate_usd']=='' and c['evidence_basis']=='Local hardware and electricity unmetered'
        elapsed[item]=float(t['latency_ms'])
        assert math.isfinite(elapsed[item]) and elapsed[item]>0
    assert sum(base.boolean(r['correct']) for r in correctness.values())==correct
    assert audit['raw_input_tokens']==sum(int(u['input_tokens']) for u in usage.values())
    assert sum(t>5000 for t in elapsed.values())==audit['elapsed_above_five_seconds']==slow
    assert dict(dates)==audit['collection_dates_toronto']
    if mid in SCREENS:
        assert median(elapsed.values())>5000 and n==50 and 'speed screen' in audit['stopping_rule']
    else:
        assert audit['stopping_rule'] is None
    check_timing(audit,elapsed.values())
    return elapsed


def check_presentation(dest, prior, active, threshold):
    page=(dest/'report.html').read_text()
    old=(prior/'report.html').read_text()
    section=lambda body,id:re.search(fr'<section id="{id}">.*?</section>',body,re.S).group()
    new=section(page,'t-decision-update')
    for text in ('807/1,456 (55.43%)','highest score among recorded local',
                 '16/50','27/50','28/50','209 requests','9.28 s','55/45','47/53','unmetered',
                 'ASUS Ethernet router','declared layer splitting'):
        assert text in new,text
    assert 'href="#t-decision-update"' in page
    historic_hosted=section(old,'dec11-update')
    note='Ranks in this section describe the December 11 hosted release, which had 36 active configurations.'
    heading='<h2>December 11 hosted results</h2>'
    assert section(page,'dec11-update')==historic_hosted.replace(heading,heading+'<p>'+note+'</p>',1)
    assert note in (dest/'README_V5.md').read_text()
    for id in ('dec3-update','nov22-update','nimble-subq-update','liquid12-update'):
        assert section(page,id)==section(old,id),id
    historic=section(old,'asus-native-screens').replace('This successor adds only full-bank hosted versions; the three partial screens',
                                                        'The three partial screens')
    assert section(page,'asus-native-screens')==historic
    assert re.findall(r'<article class="mobile-card" data-overall-model="([^"]+)"',page)==active
    assert re.findall(r'<div class="comparison-table">.*?<tbody>(.*?)</tbody>',page,re.S)
    ranked_section=section(page,'rankings')
    assert re.findall(r'data-family="([^"]+)"',ranked_section) and ranked_section.count('data-family=')==43
    for p in sorted(dest.glob('*.svg')):
        if p.stem in ('overview','comparison_accuracy','comparison_latency','comparison_cost') or p.stem.startswith('categories_'):
            tree=ElementTree.parse(p)
            meta=json.loads(tree.find('.//{http://purl.org/dc/elements/1.1/}description').text)
            assert meta['model_ids']==active and meta['inclusion_threshold']==threshold,p.name
    parser=previous.ReportLinks()
    parser.feed(page)
    for link in parser.links:
        if not link.scheme and not link.netloc:
            assert (dest/unquote(link.path)).is_file() if link.path else link.fragment in parser.anchors,link
    assert base.check_markdown_links(dest)


def validate(dest, prior, mirror=None, validate_parent=True, repo=REPO):
    if validate_parent:
        previous.validate(prior,repo/'results/releases/system1_v5_liquid13_lingdt_2026-12-03',validate_parent=False)
    manifest=base.check_manifest(dest)
    old_manifest=base.load(prior/'manifest.json')
    assert manifest['version']==VERSION and manifest['frozen_dec11_hosted_manifest_sha256']==base.sha(prior/'manifest.json')
    assert set(manifest['source_files_sha256'])==set(SCRIPTS)
    for name,digest in manifest['source_files_sha256'].items():
        assert base.sha(Path(__file__).with_name(Path(name).name))==digest,name
    for key in ('partial_screen_models','partial_records_per_ledger','dec3_screen_models','dec3_screen_records'):
        assert manifest[key]==old_manifest[key]
    assert (manifest['measured_models'],manifest['main_models'],manifest['t_decision_screen_models'],
            manifest['t_decision_screen_records'])==(54,37,2,100)
    for name in ('manifest.json','audit_receipt.json'):
        assert (dest/f'parent_dec11_hosted_{name}').read_bytes()==(prior/name).read_bytes()
    old,stats=(base.load(path/'statistics.json') for path in (prior,dest))
    models=stats['models']
    assert len(old['models'])==ORIGINAL and models.keys()-old['models'].keys()=={FULL}
    for field in ('questions','categories','minimum_overall_accuracy','inclusion_threshold','selection_bias',
                  'rights_warning','superseded_model_ids','supersession_decisions','below_cutoff'):
        assert stats[field]==old[field],field
    assert stats['version']==VERSION and stats['questions']==N and stats['categories']==43
    assert stats['inclusion_threshold']['minimum_correct']==CUTOFF
    active=sorted((mid for mid,m in models.items() if mid not in stats['superseded_model_ids'] and m['correct']>=CUTOFF),
                  key=lambda mid:(-models[mid]['correct'],mid))
    assert active==stats['ranked_model_ids'] and (len(active),active.index(FULL)+1)==(37,25)
    assert all(models[mid]==m for mid,m in old['models'].items())
    local=[m['correct'] for m in old['models'].values() if m['role'].startswith('Local')]
    assert max(local)==704 and models[FULL]['correct']==807
    old_costs,costs=(base.load(path/'cost_statistics.json')['models'] for path in (prior,dest))
    assert costs.keys()==models.keys() and all(costs[mid]==m for mid,m in old_costs.items())
    check_cost(costs[FULL],FULL,N)
    receipt=base.load(dest/'audit_receipt.json')
    assert (receipt['status'],receipt['source_release'],receipt['source_manifest_sha256'])==(
        'pass',PARENT_NAME,base.sha(prior/'manifest.json'))
    assert receipt['readiness_excluded'] is receipt['no_scored_retries'] is receipt['prior_primary_rows_and_objects_unchanged'] is True
    assert set(receipt['models_added'])=={FULL} and set(receipt['screen_model_ids'])==SCREENS
    assert (receipt['base_models_retained'],receipt['measured_configurations'],receipt['main_configurations'],
            receipt['below_cutoff_configurations'],receipt['superseded_configurations'],
            receipt['screen_rows_per_table'])==(53,54,37,6,11,100)
    for key in ('timing','cost','correctness'):
        assert receipt[f'individual_{key}_records']==78_624
    assert all(HASH.fullmatch(receipt[k]) for k in ('source_item_evidence_sha256','source_measurement_summary_sha256','approval_sha256','build_code_sha256'))
    independent=receipt['independently_verified_artifacts_sha256']
    expected_independent={*TABLES,'cost_statistics.json','statistics.json','t_decision_model_audits.json',
        't_decision_paired_comparisons.json','t_decision_usage_evidence.csv.gz',
        *(f't_decision_screen_{table}.csv.gz' for table in ('timing','cost','correctness','usage'))}
    assert set(independent)==expected_independent
    assert all(independent[name]==manifest['files_sha256'][name] for name in independent)
    assert all(HASH.fullmatch(receipt[key]) for key in ('independent_raw_audit_sha256','independent_staged_audit_sha256'))
    bound={str(p.relative_to(prior)) for p in prior.rglob('*') if p.is_file() and
           p.suffix not in ('.png','.svg') and p.name not in MUTABLE}
    assert bound==manifest['unchanged_files_sha256'].keys()==receipt['unchanged_files_sha256'].keys()
    for name,digest in receipt['unchanged_files_sha256'].items():
        assert base.sha(dest/name)==base.sha(prior/name)==manifest['unchanged_files_sha256'][name]==digest,name
    questions={q['id']:q for q in base.jsonlines(dest/'questions_1456.jsonl')}
    families=defaultdict(list)
    for item,q in questions.items():
        families[q['family_id']].append(item)
    assert len(questions)==N and len(families)==43 and len(families['F33'])==200
    timing, fees, flags, categories=check_append(dest,prior,receipt,models,questions,families)
    usage=grouped(dest/'t_decision_usage_evidence.csv.gz')
    assert usage.keys()=={FULL}
    screen_groups=[grouped(dest/f't_decision_screen_{table}.csv.gz') for table in ('usage','timing','cost','correctness')]
    assert all(group.keys()==SCREENS for group in screen_groups)
    audits=base.load(dest/'t_decision_model_audits.json')
    assert audits.keys()==SPECS.keys()
    elapsed=check_rows(FULL,audits[FULL],usage[FULL],timing[FULL],fees[FULL],flags[FULL],questions)
    m=models[FULL]
    assert (m['n'],m['valid'],m['role'],m['input_tokens'],m['raw_output_tokens'])==(N,N,'Local distributed',audits[FULL]['raw_input_tokens'],0)
    for key in ('accuracy','answer_accuracy_among_usable','accuracy_upper_if_all_unusable_correct'):
        base.close(m[key],807/N)
    assert m['coverage']==1.0 and m['zero_generation_attested'] is False and m['no_generated_reasoning_text_observed'] is True
    assert m['collection_dates_toronto']==audits[FULL]['collection_dates_toronto']
    check_timing(m,elapsed.values())
    outcome={mid:{item:(base.boolean(record['usable']),base.boolean(record['correct'])) for item,record in group.items()}
             for mid,group in flags.items()}
    for fid,items in families.items():
        group=categories[FULL][fid]
        right=sum(outcome[FULL][item][1] for item in items)
        assert int(group['n'])==len(items) and int(group['correct'])==right
        base.close(group['accuracy'],right/len(items))
        check_timing(group,[elapsed[item] for item in items])
    base.close(m['macro_category_accuracy'],mean(float(c['accuracy']) for c in categories[FULL].values()))
    pairs=base.load(dest/'t_decision_paired_comparisons.json')
    assert pairs['full_model_id']==FULL and pairs['prior_model_count']==ORIGINAL
    assert pairs['all_measured_pairs'].keys()==old['models'].keys()
    for mid,pair in pairs['all_measured_pairs'].items():
        validate_pair(pair,outcome[FULL],outcome[mid])
    assert pairs['matched_local_categories'].keys()==REFERENCES
    for mid,groups in pairs['matched_local_categories'].items():
        assert groups.keys()==families.keys()
        for fid,items in families.items():
            validate_pair(groups[fid],{i:outcome[FULL][i] for i in items},{i:outcome[mid][i] for i in items})
    first50=list(usage[FULL])[:50]
    assert pairs['matched_first_50'].keys()==SPECS.keys()
    assert pairs['matched_first_50'][FULL]['correct']==sum(outcome[FULL][item][1] for item in first50)==28
    check_timing(pairs['matched_first_50'][FULL],[elapsed[item] for item in first50])
    assert pairs['matched_first_50'][FULL]['elapsed_above_five_seconds']==sum(elapsed[item]>5000 for item in first50)==3
    for mid in SCREENS:
        u,t,c,f=(group[mid] for group in screen_groups)
        assert list(u)==first50
        check_rows(mid,audits[mid],u,t,c,f,questions)
        assert all(pairs['matched_first_50'][mid][k]==audits[mid][k] for k in
                   ('n','correct','usable','median_ms','p95_ms','mean_ms','elapsed_above_five_seconds'))
    for p in dest.glob('t_decision*'):
        raw=gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes()
        assert not re.search(rb'/(?:Users|home)/|\b192\.168\.|\b127\.0\.0\.1|API_KEY|sk-or-v1-|"(?:choice|expected_answer|raw_response_text)"\s*:',raw),p.name
    check_presentation(dest,prior,active,stats['inclusion_threshold'])
    if mirror:
        assert base.check_manifest(mirror)==manifest and (mirror/'manifest.json').read_bytes()==(dest/'manifest.json').read_bytes()
    print('PASS: 54 complete, 37 active, 78,624 rows per main ledger and two 50-question speed screens.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('release',type=Path)
    cli.add_argument('parent',type=Path)
    cli.add_argument('--mirror',type=Path)
    cli.add_argument('--repo',type=Path,default=REPO)
    args=cli.parse_args()
    validate(args.release,args.parent,args.mirror,repo=args.repo)
