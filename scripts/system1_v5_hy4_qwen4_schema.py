"""Offline schema for the two December 11 OpenRouter reference runs."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from zoneinfo import ZoneInfo
import csv
import gzip
import io
import json
import math
import re
import statistics

VERSION = 'v5-provisional-hy4-qwen4'
PARENT = 'system1_v5_local_labels_2026-12-11'
RELEASE = 'system1_v5_hy4_qwen4_2026-12-11'
N = 1456
BANK_SHA = 'd6d7e830447c95b35e0b37f2c2dc46e29a6233ec59fac3569615606ef62715f3'
ORIGINAL = 54
CUTOFF = 656
API = 'https://openrouter.ai/api/v1/chat/completions'
TORONTO = ZoneInfo('America/Toronto')
HASH = re.compile(r'[a-f0-9]{64}\Z')
LABEL_TITLE = 'HY4 Flash and Qwen 4 Max with reasoning disabled'
FILES = ('timing_evidence.csv.gz', 'cost_evidence.csv.gz',
         'correctness_evidence.csv.gz', 'all_category_scores.csv')
USAGE = 'dec11_openrouter_usage_evidence.csv.gz'
SOURCES = 'dec11_openrouter_sources.json'
AUDITS = 'dec11_openrouter_model_audits.json'
MATCHED = 'dec11_openrouter_matched_results.json'
USAGE_FIELDS = (
    'model_id','item_id','family_id','sequence','attempt','input_sha256','payload_sha256',
    'source_record_sha256','raw_response_sha256','started_utc','completed_utc',
    'collection_date_toronto','http_status','status','provider','returned_model',
    'finish_reason','reasoning_tokens','generated_reasoning_present','input_tokens',
    'output_tokens','latency_ms','reported_usd','usable','correct',
)
FIGURES = (
    'overview','comparison_accuracy','comparison_latency','comparison_cost','categories_rules',
    'categories_ordering','categories_state','categories_causes','categories_uncertainty',
    'categories_practical_actions','categories_practical_evidence','categories_numerical',
)
MUTABLE = {*FILES, 'statistics.json', 'cost_statistics.json', 'manifest.json', 'audit_receipt.json',
           'README_V5.md', 'report.html', 'V5_SELECTION_NOTES.md',
           *(f'{figure}.{ext}' for figure in FIGURES for ext in ('png','svg'))}
CODE = ('system1_v5_hy4_qwen4_schema.py','publish_system1_v5_hy4_qwen4_2026_12_11.py',
        'validate_system1_v5_hy4_qwen4_2026_12_11.py')
COMPARED = ('reference_terra61','reference_deepseek41_flash1017','drex_max_v12',
            't_decision_1_9b_q5km_llamacpp_ctx4096_lan')
HOSTED_REFRESH = (
    'pplx_decider13_native_20261112',
    'heygen_decision1_turbo_openrouter_20261112',
    'heygen_decision1_openrouter_20261112',
    'pplx_decider_flash13_native_20261112',
)
STATUS = {'ok','invalid_output','transport_failure','http_failure'}


@dataclass(frozen=True)
class Model:
    directory: str
    label: str
    alias: str
    endpoint: str
    provider: str
    tag: str
    precision: str


MODELS = {
    'hy4_flash_or': Model('hy4','HY4 Flash · no reasoning','tencent/hy4-flash',
                          'tencent/hy4-flash-20261116','Tencent','tencent/fp8','fp8'),
    'qwen4_max_or': Model('qwen4','Qwen 4 Max · no reasoning','qwen/qwen4-max',
                          'qwen/qwen4-max-20261115','Alibaba','alibaba/us-east-1','unknown'),
}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()


def digest(data):
    return sha256(data).hexdigest()


def sha(path):
    return digest(path.read_bytes())


def read(path):
    return json.loads(path.read_bytes())


def jsonl(path):
    return [json.loads(line) for line in path.read_bytes().splitlines() if line]


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def raw_table(path):
    blob = path.read_bytes()
    return gzip.decompress(blob) if path.suffix == '.gz' else blob


def rows(path):
    return list(csv.DictReader(io.StringIO(raw_table(path).decode())))


def csv_bytes(records, columns, header=True):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=columns, lineterminator='\n')
    if header:
        writer.writeheader()
    writer.writerows(records)
    return stream.getvalue().encode()


def put_table(path, blob):
    path.write_bytes(gzip.compress(blob,mtime=0) if path.suffix == '.gz' else blob)


def append(parent, output, name, records):
    before = raw_table(parent/name)
    assert before.endswith(b'\n')
    columns = next(csv.reader(io.StringIO(before.decode())))
    put_table(output/name, before + csv_bytes(records, columns, header=False))
    return dict(original_rows=before.count(b'\n')-1,appended_rows=len(records),
                old_csv_bytes_exact_prefix=True,original_uncompressed_sha256=digest(before))


def truth(value):
    assert value in ('True','False')
    return value == 'True'


def decimal(value):
    amount = Decimal(value)
    assert amount.is_finite() and amount >= 0
    return amount


def datestring(value):
    timestamp = datetime.fromisoformat(value.replace('Z','+00:00'))
    assert timestamp.utcoffset() == timedelta()
    return timestamp


def timing(times):
    assert times and all(math.isfinite(t) and t>=0 for t in times)
    return dict(mean_ms=statistics.mean(times),median_ms=statistics.median(times),
                p95_ms=statistics.quantiles(times,n=20,method='inclusive')[-1] if len(times)>1 else times[0])


def paired(one,two):
    assert one.keys()==two.keys()
    counts = Counter((flags[1],two[key][1]) for key,flags in one.items())
    common = [key for key,flags in one.items() if flags[0] and two[key][0]]
    return dict(n=len(one),both_correct=counts[True,True],
                new_only_correct=counts[True,False],reference_only_correct=counts[False,True],
                neither_correct=counts[False,False],commonly_usable=len(common),
                new_correct_on_common=sum(one[key][1] for key in common),
                reference_correct_on_common=sum(two[key][1] for key in common))


def grouped(records, key):
    result=defaultdict(list)
    for record in records:
        result[record[key]].append(record)
    return result


def inventory(path):
    return {p.relative_to(path).as_posix():sha(p) for p in sorted(path.rglob('*')) if p.is_file()}


def cost_summary(mid, records):
    amounts = [decimal(r['reported_usd']) for r in records if r['reported_usd'] is not None]
    known = sum(amounts,Decimal(0)) if amounts else None
    missing = len(records)-len(amounts)
    return dict(model_id=mid,n=len(records),reported_count=len(amounts),tariff_estimate_count=0,
                free_access_tariff_count=0,unknown_count=missing,local_unmeasured_count=0,
                reported_subtotal_usd=str(known) if known is not None else None,
                estimate_only_subtotal_usd=None,known_subtotal_usd=str(known) if known is not None else None,
                known_usd_per_1000=str(known/Decimal(len(records))*1000) if known is not None else None,
                actual_charge_unknown_count=missing,actual_charge_telemetry=(
                    'reported' if not missing else 'partially reported' if amounts else 'unreported'))


def validate_sources(source, parent):
    assert source['parent_manifest_sha256']==sha(parent/'manifest.json')
    assert source['question_count']==N and source['question_sha256']==BANK_SHA
    assert source['scored_retries']==0 and source['readiness_excluded'] is True
    assert hash_values(source,('evidence','order','gold','terra_message_source','adapter'))
    assert source['models'].keys()==MODELS.keys()
    for mid,spec in MODELS.items():
        data=source['models'][mid]
        assert (data['requested_model'],data['declared_endpoint'],data['provider'],data['provider_tag'])==(
            spec.alias,spec.endpoint,spec.provider,spec.tag)
        ep=data['endpoint']
        assert ep['name'].split(' | ')[-1]==spec.endpoint and ep['quantization']==spec.precision
        assert ep['tag']==spec.tag and ep['provider_name']==spec.provider
        assert data['n']==N and data['scored_retries']==0 and data['workers']==3
        assert hash_values(data,('plan','run_manifest','readiness','terminal','catalogue_before','catalogue_after'))


def hash_values(obj,names):
    return all(HASH.fullmatch(obj[f'{key}_sha256']) for key in names)


def parse_usage_row(row):
    result=dict(row)
    for name in ('sequence','attempt','http_status','reasoning_tokens','input_tokens','output_tokens'):
        result[name]=int(row[name]) if row[name] else None
    for name in ('generated_reasoning_present','usable','correct'):
        result[name]=truth(row[name])
    for name in ('raw_response_sha256','finish_reason','provider','returned_model','reported_usd'):
        result[name]=row[name] or None
    result['latency_ms']=float(row['latency_ms'])
    return result


def check_records(mid,records,questions,complete=True):
    spec=MODELS[mid]
    if complete:
        assert len(records)==N and {r['item_id'] for r in records}==questions.keys()
    for seq,r in enumerate(records,1):
        q=questions[r['item_id']]
        assert set(r)==set(USAGE_FIELDS)
        assert r['model_id']==mid and r['attempt']==1 and r['sequence']==seq
        assert r['family_id']==q['family_id'] and r['input_sha256']==q['native_input_sha256']
        assert hash_values(r,('input','payload','source_record')) and (
            r['raw_response_sha256'] is None or HASH.fullmatch(r['raw_response_sha256']))
        assert r['status'] in STATUS
        assert type(r['usable']) is type(r['correct']) is type(r['generated_reasoning_present']) is bool
        assert r['usable']==(r['status']=='ok') and (r['usable'] or not r['correct'])
        if r['status'] in ('ok','invalid_output'):
            assert r['http_status']==200 and r['raw_response_sha256']
            assert r['returned_model'] in (spec.alias,spec.endpoint)
            assert r['provider'].casefold() in (spec.provider.casefold(),spec.provider.casefold()+' cloud')
            assert type(r['reasoning_tokens']) is int and r['reasoning_tokens']==0 and not r['generated_reasoning_present']
        if r['usable']:
            assert r['finish_reason']=='stop'
        assert r['http_status'] is None or type(r['http_status']) is int
        for name in ('reasoning_tokens','input_tokens','output_tokens'):
            assert r[name] is None or (type(r[name]) is int and r[name]>=0)
        if r['reported_usd'] is not None:
            assert isinstance(r['reported_usd'],str) and r['raw_response_sha256']
            decimal(r['reported_usd'])
        assert math.isfinite(r['latency_ms']) and r['latency_ms']>=0
        start,end=map(datestring,(r['started_utc'],r['completed_utc']))
        assert end>=start and r['collection_date_toronto']==end.astimezone(TORONTO).date().isoformat()


def derive(mid,records,questions,guide,source):
    check_records(mid,records,questions)
    spec=MODELS[mid]
    counts=Counter(r['status'] for r in records)
    days=dict(Counter(r['collection_date_toronto'] for r in records))
    usable=counts['ok']
    correct=sum(r['correct'] for r in records)
    measured=timing([r['latency_ms'] for r in records])
    by_family=grouped(records,'family_id')
    assert by_family.keys()==guide.keys()
    categories=[]
    for fid,definition in guide.items():
        measured_group=by_family[fid]
        n,right=len(measured_group),sum(r['correct'] for r in measured_group)
        assert n==definition['questions']
        categories.append(dict(model_id=mid,model=spec.label,family_id=fid,family=definition['display_name'],
                               n=n,correct=right,accuracy=right/n,
                               **timing([r['latency_ms'] for r in measured_group])))
    stated_precision = 'FP8' if spec.precision=='fp8' else 'precision undisclosed'
    costs = cost_summary(mid,records)
    zero=sum(r['reasoning_tokens']==0 and not r['generated_reasoning_present'] for r in records)
    missing_usage=sum(any(r[k] is None for k in ('input_tokens','output_tokens','reasoning_tokens')) for r in records)
    audit = dict(
        model_id=mid,label=spec.label,route=API,request_reasoning={'enabled':False,'effort':'none'},
        first_primaries_only=True,readiness_excluded=True,score_policy='Exact allowed option, stop finish, no refusal.',
        input_tokens=sum(r['input_tokens'] or 0 for r in records),
        output_tokens=sum(r['output_tokens'] or 0 for r in records),raw_usage_unknown_count=missing_usage,
        explicit_zero_reasoning=zero,reasoning_counter_rows=sum(r['reasoning_tokens'] is not None for r in records),
        generated_reasoning_present=sum(r['generated_reasoning_present'] for r in records),
        nonzero_output_counter_responses=sum(bool(r['output_tokens']) for r in records),
        n=N,correct=correct,usable=usable,collection_dates_toronto=days,
        returned_model_counts=dict(Counter(r['returned_model'] for r in records if r['returned_model'] is not None)),
        statuses=dict(counts),invalid_finish_reasons=dict(Counter(
            r['finish_reason'] or 'missing' for r in records if r['status']=='invalid_output')),
        unknown_cost_count=costs['unknown_count'],**measured,**{
            k:v for k,v in source.items() if k!='n'
        },
    )
    summary = dict(
        model_id=mid,label=spec.label,role='LLM reference',
        configuration=f'{spec.endpoint} · OpenRouter Chat Completions · {spec.tag} · {stated_precision} · reasoning off',
        n=N,correct=correct,accuracy=correct/N,valid=usable,coverage=usable/N,
        accuracy_upper_if_all_unusable_correct=(correct+N-usable)/N,
        answer_accuracy_among_usable=correct/usable if usable else None,
        macro_category_accuracy=statistics.mean(x['accuracy'] for x in categories),
        collection_dates_toronto=days,new_request_failures=N-usable,reported_zero_reasoning_count=zero,
        **measured,input_tokens=audit['input_tokens'],raw_output_tokens=audit['output_tokens'],
        raw_usage_unknown_count=missing_usage,nonzero_output_counter_responses=audit['nonzero_output_counter_responses'],
        zero_generation_attested=False,no_generated_reasoning_text_observed=audit['generated_reasoning_present']==0,
        identity_limit='OpenRouter catalogue declared the dated endpoint and precision. Returned identities and providers are retained per item; exact weights are not independently attested.',
        new_collection_limit='One first Chat Completions request per frozen input. Routing was pinned with no fallback, 16 completion tokens and reasoning disabled. Readiness and time between calls are excluded.',
        cost_qualification='USD amounts come from OpenRouter usage cost. Missing charges remain unknown.',
    )
    timing_rows,cost_rows,flags=[],[],[]
    for r in records:
        shared={k:r[k] for k in ('model_id','item_id','family_id','input_sha256','status',
                                 'source_record_sha256','collection_date_toronto')}
        shared['component']=f'v5_{mid}'
        timing_rows.append(dict(
            **shared,failure_kind='usable' if r['usable'] else r['status'],latency_ms=r['latency_ms'],
            output_counter=r['output_tokens'],collected_at_utc=r['completed_utc'],
            collection_date_basis='Record completion UTC converted to America/Toronto',
            source_origin=f'{spec.alias} via OpenRouter Chat Completions, pinned {spec.tag}, reasoning off. First primary.',
        ))
        cost_rows.append(dict(
            **shared,reported_usd=r['reported_usd'],tariff_estimate_usd='',
            evidence_kind='reported' if r['reported_usd'] is not None else 'unknown',
            evidence_basis='OpenRouter usage.cost USD' if r['reported_usd'] is not None else 'OpenRouter usage.cost missing',
        ))
        flags.append({k:r[k] for k in ('model_id','item_id','family_id','usable','correct')})
    return summary,costs,audit,(timing_rows,cost_rows,flags,categories)


def compute_matches(flags,questions,guide):
    assert len(flags)==ORIGINAL+len(MODELS)
    families={fid:[q['id'] for q in questions.values() if q['family_id']==fid] for fid in guide}
    result={}
    for mid in MODELS:
        left=flags[mid]
        refs=sorted({*COMPARED,*MODELS}-{mid})
        result[mid]=dict(
            all_measured_pairs={other:paired(left,right) for other,right in flags.items() if other!=mid},
            category_pairs={
                other:{fid:paired({qid:left[qid] for qid in ids},{qid:flags[other][qid] for qid in ids})
                       for fid,ids in families.items()} for other in refs
            },
        )
    return result


def main_order(models,superseded):
    ordered=sorted(models,key=lambda mid:(-models[mid]['correct'],mid))
    return ([mid for mid in ordered if mid not in superseded and models[mid]['correct']>=CUTOFF],
            [mid for mid in ordered if mid not in superseded and models[mid]['correct']<CUTOFF])



def hosted_refresh_rank_text(stats):
    ranked=stats['ranked_model_ids']
    models=stats['models']
    positions=[f'{ranked.index(mid)+1}/{len(ranked)} for {models[mid]["label"]}' for mid in HOSTED_REFRESH]
    return 'Current ranks are '+', '.join(positions[:-1])+', and '+positions[-1]+'.'
