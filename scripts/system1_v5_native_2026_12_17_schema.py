"""Contracts and calculations for the December 17 native text benchmark."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from decimal import Decimal

from system1_v5_hy4_qwen4_schema import (
    BANK_SHA, CUTOFF, FILES, FIGURES, MUTABLE, N, TORONTO, canonical, csv_bytes, datestring,
    decimal, digest, grouped, hash_values, inventory, jsonl, main_order, paired, put_table,
    raw_table, read, rows, sha, timing, truth, write, append,
)

PARENT = 'system1_v5_hy4_qwen4_2026-12-11'
RELEASE = 'system1_v5_native_2026-12-17'
VERSION = 'v5-provisional-dec17-native'
ORIGINAL = 56
USAGE = 'dec17_native_usage.csv.gz'
SOURCES = 'dec17_native_sources.json'
AUDITS = 'dec17_native_model_audits.json'
MATCHES = 'dec17_native_matched_results.json'
CODE = ('system1_v5_native_2026_12_17_schema.py', 'publish_system1_v5_native_2026_12_17.py',
        'validate_system1_v5_native_2026_12_17.py')
COMMON = ('item_id','sequence','family_id','input_sha256','payload_sha256','attempt')
BOOL = ('usable','correct','probability_labels_valid','probabilities_normalized','confidence_valid',
        'argmax_disagrees','generated_text_observed','truncated')
NUMBERS = ('sequence','attempt','http_status','input_tokens','output_tokens','reasoning_tokens','wire_token_usage')
OPTIONAL = ('returned_model','returned_provider','reported_usd','raw_response_sha256')
FIELDS = ('model_id',*COMMON,'started_utc','completed_utc','collection_date_toronto','status','latency_ms',
          'source_record_sha256','result_file_sha256','dispatch_file_sha256','http_status',
          'input_tokens','output_tokens','reasoning_tokens','wire_token_usage',*OPTIONAL,*BOOL)
STATUS = {'ok','invalid_output','http_failure','transport_failure'}
OPENROUTER = 'https://openrouter.ai/api/v1/decisions'


@dataclass(frozen=True)
class Model:
    model_id: str
    label: str
    alias: str
    snapshot: str
    provider: str
    tag: str
    reference: str
    replaces: bool = False
    url: str = OPENROUTER


MODELS = {
    'clef2': Model('clef2','Cloudflare Clef 2','cloudflare/clef-2','cloudflare/clef-2-20261211',
                   'Cloudflare','cloudflare','clef',True),
    'drex_v2': Model('drex_max_v2','Drex Max v2','drex-max-v2','drex-max-v2','Nace','',
                     'drex_max_v12',True,'https://console.nace.ai/v1/systemone'),
    'fastino_full': Model('fastino_glide_ro27_bf16','Fastino GLiDE 27B read-once BF16','fastino/GLiDE','glide_ro27',
                          'Fastino','','fastino_glide_v23_bf16',True,'https://api.fastino.ai/v1/systemone'),
    'gemini2': Model('gemini_decision2','Gemini Decision 2','google/gemini-decision-2','google/gemini-decision-2-20261215',
                     'Google AI Studio','google-ai-studio','gemini_decision1_openrouter_20261111',True),
    'guardian': Model('perplexity_guardian1','Perplexity Guardian 1 Decider','perplexity/guardian-1-decider',
                      'perplexity/guardian-1-decider-20261216','Perplexity','perplexity','pplx_decider13_native_20261112'),
    'jev116': Model('jev116','Jev 1.16','typesafe/jev-1.16','typesafe/jev-1.16-20261216','TypeSafe','typesafe','jev114',True),
    'liquid13': Model('liquid13','Liquid d1.3','liquid/d1.3','liquid/d1.3-20261210','Liquid','liquid','liquid12',True),
    'nemotron': Model('nemotron35_decision_8b_bf16','Nemotron 3.5 Decision 8B BF16','nvidia/nemotron-3.5-decision-8b',
                      'nvidia/nemotron-3.5-decision-8b-20261208','DeepInfra','deepinfra/bf16','bison1'),
    'raven': Model('raven1_trajectory_free','LangChain Raven-1 · free trajectory','langchain/raven-1:free',
                   'langchain/raven-1-20261208','LangChain','langchain','jev114'),
}
BY_ID={spec.model_id:spec for spec in MODELS.values()}


def parse_usage(row):
    parsed=dict(row)
    for key in NUMBERS:
        parsed[key]=int(row[key]) if row[key] else None
    for key in OPTIONAL:
        parsed[key]=row[key] or None
    for key in BOOL:
        parsed[key]=truth(row[key])
    parsed['latency_ms']=float(row['latency_ms'])
    return parsed


def fee(record,source):
    reported=record['reported_usd']
    if reported is not None:
        decimal(reported)
        return 'reported',reported,None
    if any(record[k] is None for k in ('input_tokens','output_tokens')):
        return 'unknown',None,None
    rate=source['rates_usd_per_token']
    if source['model_id']=='raven1_trajectory_free':
        assert decimal(rate['prompt'])==decimal(rate['completion'])==0
        return 'free_access_tariff',None,'0'
    estimate=record['input_tokens']*decimal(rate['prompt'])+record['output_tokens']*decimal(rate['completion'])
    return 'tariff_estimate',None,str(estimate)


def cost_summary(mid,fees):
    groups=grouped(fees,'evidence_kind')
    reported=groups['reported']
    estimated=groups['tariff_estimate']
    free=groups['free_access_tariff']
    missing=len(groups['unknown'])
    actual=sum((Decimal(r['reported_usd']) for r in reported),Decimal(0))
    estimate=sum((Decimal(r['tariff_estimate_usd']) for r in estimated),Decimal(0))
    known=actual+estimate if reported or estimated or free else None
    return dict(model_id=mid,n=N,reported_count=len(reported),tariff_estimate_count=len(estimated),
                free_access_tariff_count=len(free),unknown_count=missing,local_unmeasured_count=0,
                reported_subtotal_usd=str(actual) if reported else None,
                estimate_only_subtotal_usd=str(estimate) if estimated else None,
                known_subtotal_usd=str(known) if known is not None else None,
                known_usd_per_1000=str(known*1000/N) if known is not None else None,
                actual_charge_unknown_count=N-len(reported),actual_charge_telemetry=(
                    'reported' if len(reported)==N else 'partially reported' if reported else 'unreported'))


def check_source(source,parent):
    assert source['parent_manifest_sha256']==sha(parent/'manifest.json')
    assert source['question_sha256']==BANK_SHA and source['scored_retries']==0
    assert source['readiness_excluded'] is True and hash_values(source,('evidence','order'))
    assert source['models'] and source['models'].keys() <= BY_ID.keys()
    blocked=source['blocked_readiness']
    assert blocked.keys()=={'telnyx_flash','telnyx_pro'}
    for case in blocked.values():
        assert case['scored_rows']==0 and case['http_status']==403
        assert hash_values(case,('readiness','terminal'))

    for mid,m in source['models'].items():
        spec=BY_ID[mid]
        assert (m['model_id'],m['requested_model'],m['declared_checkpoint'],m['provider'],m['provider_tag'],m['route'])==(
            mid,spec.alias,spec.snapshot,spec.provider,spec.tag,spec.url)
        assert m['readiness_hashes'] and m['collection_state']=='complete'
        assert all(len(d)==64 for d in m['readiness_hashes'].values())
        assert hash_values(m,('plan','manifest','terminal','audit_receipt','audit_bindings','catalogue_before','catalogue_after'))
        if mid in ('fastino_glide_ro27_bf16','nemotron35_decision_8b_bf16'):
            assert m['precision'].lower()=='bf16'
        if mid=='raven1_trajectory_free':
            assert m['state_protocol']=='Original text preserved as a string under state.input'
        if mid=='drex_max_v2':
            bill=m['aggregate_debit']
            assert hash_values(bill,('receipt',))
            datestring(bill['postflight_utc'])
            assert decimal(bill['debit_usd'])==(
                decimal(bill['scored_tariff_estimate_usd'])+decimal(bill['readiness_tariff_estimate_usd'])
            )



def derive(mid,records,questions,guide,source):
    spec=BY_ID[mid]
    assert len(records)==N and {row['item_id'] for row in records}==questions.keys()
    timings,fees,flags=[],[],[]
    for sequence,row in enumerate(records,1):
        q=questions[row['item_id']]
        assert set(row)==set(FIELDS) and row['sequence']==sequence and row['attempt']==1 and row['model_id']==mid
        assert row['family_id']==q['family_id'] and row['input_sha256']==q['native_input_sha256']
        assert hash_values(row,('input','payload','source_record','result_file','dispatch_file'))
        assert row['raw_response_sha256'] is None or hash_values(row,('raw_response',))
        assert row['status'] in STATUS and row['usable']==(row['status']=='ok')
        assert all(type(row[k]) is bool for k in BOOL) and (not row['correct'] or row['usable'])
        for key in ('input_tokens','output_tokens','reasoning_tokens','wire_token_usage'):
            assert row[key] is None or (type(row[key]) is int and row[key]>=0)
        start,end=map(datestring,(row['started_utc'],row['completed_utc']))
        assert end>=start and row['collection_date_toronto']==str(start.astimezone(TORONTO).date())
        if row['usable']:
            assert row['http_status']==200 and row['returned_model']==spec.snapshot
            assert not row['generated_text_observed'] and not row['truncated']
            if spec.tag:
                assert row['returned_provider']==spec.provider
        group={k:row[k] for k in ('model_id','item_id','family_id','input_sha256','status',
                                   'source_record_sha256','collection_date_toronto')}
        group['component']=f'v5_{mid}'
        timings.append(dict(
            **group, failure_kind='usable' if row['usable'] else row['status'], latency_ms=row['latency_ms'],
            output_counter=row['output_tokens'],collected_at_utc=row['started_utc'],
            collection_date_basis='Request start UTC converted to America/Toronto',
            source_origin=f'{spec.alias} via {spec.url}. First typed native primary.',
        ))
        kind,reported,estimate=fee(row,source)
        basis={'reported':'Provider-reported USD','tariff_estimate':'Captured token tariff estimate in USD',
               'free_access_tariff':'Captured zero-priced free route terms','unknown':'Charge and usable tariff basis unavailable'}
        fees.append(dict(**group,reported_usd=reported,tariff_estimate_usd=estimate,
                        evidence_kind=kind,evidence_basis=basis[kind]))
        flags.append({k:row[k] for k in ('model_id','item_id','family_id','usable','correct')})
    known_cost=cost_summary(mid,fees)
    if mid=='drex_max_v2':
        assert known_cost['reported_count']==0
        assert decimal(known_cost['estimate_only_subtotal_usd'])==decimal(
            source['aggregate_debit']['scored_tariff_estimate_usd'])

    by_family=grouped(records,'family_id')
    categories=[]
    assert by_family.keys()==guide.keys()
    for fid,definition in guide.items():
        bucket=by_family[fid]
        n,right=len(bucket),sum(row['correct'] for row in bucket)
        assert n==definition['questions']
        categories.append(dict(model_id=mid,model=spec.label,family_id=fid,family=definition['display_name'],
                               n=n,correct=right,accuracy=right/n,**timing([r['latency_ms'] for r in bucket])))
    correct,usable=sum(row['correct'] for row in records),sum(row['usable'] for row in records)
    audit=dict(
        **source,label=spec.label,n=N,correct=correct,usable=usable,
        **timing([r['latency_ms'] for r in records]),scored_retries=0,readiness_excluded=True,
        statuses=dict(Counter(r['status'] for r in records)),
        collection_dates_toronto=dict(Counter(r['collection_date_toronto'] for r in records)),
        returned_model_counts=dict(Counter(r['returned_model'] for r in records if r['returned_model'])),
        strict_correct=sum(r['correct'] and r['probabilities_normalized'] for r in records),
        invalid_probability_rows=sum(r['usable'] and not r['probabilities_normalized'] for r in records),
        argmax_disagreements=sum(r['argmax_disagrees'] for r in records),
        generated_text_rows=sum(r['generated_text_observed'] for r in records),
        zero_output_counter_rows=sum(r['output_tokens']==0 for r in records),
        nonzero_output_counter_rows=sum(bool(r['output_tokens']) for r in records),
        unknown_output_counter_rows=sum(r['output_tokens'] is None for r in records),
        zero_reasoning_counter_rows=sum(r['reasoning_tokens']==0 for r in records),
        nonzero_reasoning_counter_rows=sum(bool(r['reasoning_tokens']) for r in records),
        unknown_reasoning_counter_rows=sum(r['reasoning_tokens'] is None for r in records),
        input_tokens=sum(r['input_tokens'] or 0 for r in records),
        output_tokens=sum(r['output_tokens'] or 0 for r in records),
        wire_token_usage=sum(r['wire_token_usage'] or 0 for r in records),
    )
    cost_note='API-reported USD and captured tariff estimates are distinguished. Missing cost evidence remains unknown.'
    config=f'{spec.snapshot} · {spec.provider}'+(f' · {spec.tag}' if spec.tag else '')
    config+=f' · {source["precision"].upper()}'+(' · trajectory-wrapped text' if mid=='raven1_trajectory_free' else '')
    summary=dict(
        model_id=mid,label=spec.label,role='Hosted native',configuration=config,n=N,correct=correct,
        valid=usable,accuracy=correct/N,coverage=usable/N,answer_accuracy_among_usable=correct/usable if usable else None,
        accuracy_upper_if_all_unusable_correct=(correct+N-usable)/N,
        macro_category_accuracy=sum(r['accuracy'] for r in categories)/len(categories),
        **{k:audit[k] for k in ('mean_ms','median_ms','p95_ms','input_tokens','collection_dates_toronto')},
        raw_output_tokens=audit['output_tokens'],nonzero_output_counter_responses=audit['nonzero_output_counter_rows'],
        no_generated_reasoning_text_observed=audit['generated_text_rows']==0,
        zero_generation_attested=False,new_request_failures=N-usable,
        identity_limit=source['identity_limit'],new_collection_limit=source['collection_limit'],
        cost_qualification=cost_note,
    )
    return summary,known_cost,audit,(timings,fees,flags,categories)


def matched(all_flags,questions,guide,new):
    families={fid:[qid for qid,q in questions.items() if q['family_id']==fid] for fid in guide}
    return {mid:{
        'all_model_pairs':{other:paired(all_flags[mid],rows) for other,rows in all_flags.items() if other!=mid},
        'category_pairs':{
            other:{fid:paired({qid:all_flags[mid][qid] for qid in ids},{qid:all_flags[other][qid] for qid in ids})
                   for fid,ids in families.items()}
            for other in sorted({BY_ID[mid].reference,'reference_terra61',*new}-{mid})
        },
    } for mid in new}
