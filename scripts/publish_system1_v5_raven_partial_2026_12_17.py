"""Build and verify a presentation successor for an independently audited Raven prefix."""
import argparse
from collections import Counter
from decimal import Decimal
from html import escape
import math
import statistics
from pathlib import Path
from shutil import copytree

from system1_v5_hy4_qwen4_schema import (
    BANK_SHA, N, canonical, csv_bytes, digest, inventory, jsonl, put_table, raw_table, read, rows, sha, truth, write,
)

PARENT = 'system1_v5_native_2026-12-17'
PARENT_COMMIT = '704e867e745d0457ead698949812e166f9f52265'
PARENT_MANIFEST = '35b68ca793003d4e1dfcc15805a7f19e20cd07ea2d62a575c46abea37d64908b'
RELEASE = 'system1_v5_raven_partial_2026-12-17'
VERSION = 'v5-provisional-dec17-raven-partial'
SUMMARY = 'raven_partial_summary.json'
EVIDENCE = 'raven_partial_evidence.csv.gz'
RUN = Path(__file__).resolve().parents[2]
PENDING = ' The free Raven trajectory run was still collecting at publication.'
ANCHOR = 'raven-partial'
APPROVED_ATTEMPTS = 373
APPROVED_AUDIT = '8dba5a5b5c93ae5fb7e039e8d04596638c0b891e42bd121990a37f1441052995'
APPROVED_BINDINGS = '702850a89bbebffd3734f8180eb53bba52d7eed89a0a2e1c2c6351f361a00c17'
APPROVED_CSV = '18daa6a37655db77eb874ee136eb2c4b4fe870411374695027a558c8c86bb024'

UPDATED = {'report.html','README_V5.md','manifest.json'}
FIELDS = (
    'item_id','sequence','family_id','attempt','input_sha256','payload_sha256','source_record_sha256',
    'raw_response_sha256','http_status','status','limit_source','usable','correct','reported_usd','latency_ms',
)


def parent_inventory(parent):
    assert parent.name==PARENT and sha(parent/'manifest.json')==PARENT_MANIFEST
    assert sha(parent/'questions_1456.jsonl')==BANK_SHA
    files=inventory(parent)
    assert files=={**read(parent/'manifest.json')['files_sha256'],'manifest.json':PARENT_MANIFEST}
    return files


def summarize(primaries,outcome):
    n=len(primaries)
    assert 0<n<N
    assert [r['sequence'] for r in primaries]==list(range(1,n+1))
    assert len({r['item_id'] for r in primaries})==n and all(r['attempt']==1 for r in primaries)
    assert all((r['usable'] or not r['correct']) and r['usable']==(r['status']=='ok') for r in primaries)
    amounts=[Decimal(r['reported_usd']) for r in primaries if r['reported_usd'] is not None]
    assert all(a.is_finite() and a>=0 for a in amounts)
    durations=[r['latency_ms'] for r in primaries]
    assert all(math.isfinite(ms) and ms>=0 for ms in durations)
    limits=[r for r in primaries if r['http_status']==429 and r['limit_source']=='langchain_upstream_shared_pool']
    assert all(not r['usable'] for r in limits)
    return dict(
        state=outcome,scope='Unstratified prefix of the fixed full-bank order',
        attempted=n,planned=N,usable=sum(r['usable'] for r in primaries),correct=sum(r['correct'] for r in primaries),
        upstream_langchain_http_429=len(limits),http_status_counts=dict(Counter(
            str(r['http_status']) if r['http_status'] is not None else 'missing' for r in primaries)),
        reported_usd_subtotal=str(sum(amounts,Decimal(0))) if amounts else None,
        reported_cost_rows=len(amounts),unknown_charge_rows=n-len(amounts),
        median_ms=statistics.median(durations),
        p95_ms=statistics.quantiles(durations,n=20,method='inclusive')[-1] if n>1 else durations[0],
        route='https://openrouter.ai/api/v1/decisions',
        model='langchain/raven-1:free',provider='LangChain',returned_model='langchain/raven-1-20261208',
        state_protocol='Original text encoded as a string under state.input. Question and option set preserved.',
        parent_release=PARENT,parent_commit=PARENT_COMMIT,parent_manifest_sha256=PARENT_MANIFEST,
    )


def wrapped_request(question):
    native=question['native_input']
    return {'model':'langchain/raven-1:free','state':{'input':native['state']},'questions':native['questions'],
            'provider':{'only':['langchain'],'allow_fallbacks':False,'require_parameters':True}}


def check_bank_row(row,question):
    assert row['item_id']==question['id'] and row['family_id']==question['family_id']
    assert row['input_sha256']==question['native_input_sha256']==digest(canonical(question['native_input']))
    assert row['payload_sha256']==digest(canonical(wrapped_request(question)))


def verify_approval_data(summary,path):
    assert summary['state']=='ended' and summary['attempted']==APPROVED_ATTEMPTS
    assert summary['independent_audit_sha256']==APPROVED_AUDIT
    assert summary['independent_bindings_sha256']==APPROVED_BINDINGS
    assert digest(raw_table(path))==APPROVED_CSV


def load_audit(parent,run,audit_file,bindings,outcome):
    audit=read(audit_file)
    assert audit['route']=='raven' and audit['verdict']=='PASS' and audit['scored_retries']==0
    assert audit['answer_free_bindings_sha256']==sha(bindings)
    folder=run/'additional/raven'
    assert all(sha(folder/name)==value for name,value in audit['file_hashes'].items())
    plan=jsonl(folder/'plan.jsonl')
    bound=jsonl(bindings)
    bank={r['id']:r for r in jsonl(parent/'questions_1456.jsonl')}
    assert len(bound)==audit['totals']['n'] and len(plan)==len(bank)==N
    primaries=[]
    for record,planned in zip(bound,plan):
        row={key:record[key] for key in FIELDS}
        qid=row['item_id']
        q=bank[qid]
        assert record['model_route']=='raven' and planned['request']==wrapped_request(q)
        assert row['item_id']==planned['item_id'] and row['sequence']==planned['sequence']
        assert row['family_id']==planned['family_id'] and row['payload_sha256']==planned['payload_sha256']
        check_bank_row(row,q)
        if row['usable']:
            assert record['returned_model']=='langchain/raven-1-20261208' and record['returned_provider']=='LangChain'
        job=folder/'jobs'/qid
        assert sha(job/'result.json')==record['result_file_sha256']
        assert sha(job/'dispatch.json')==record['dispatch_file_sha256']
        primaries.append(row)
    summary=summarize(primaries,outcome)
    check=audit['totals']
    assert (summary['correct'],summary['usable'],summary['reported_cost_rows'],summary['unknown_charge_rows'])==(
        check['correct'],check['usable'],check['api_reported_rows'],check['unpriced_rows'])
    assert summary['http_status_counts']==audit['http_status_counts']
    assert summary['upstream_langchain_http_429']==audit['limit_source_counts'].get('langchain_upstream_shared_pool',0)
    assert summary['reported_usd_subtotal']==check['known_api_usd']
    assert (summary['median_ms'],summary['p95_ms'])==(check['median_ms'],check['p95_ms'])
    assert check['estimated_rows']==0
    return primaries,summary


def prose(s):
    text=(f' Raven-1 returned {s["correct"]:,} correct answers in {s["attempted"]:,} first attempts, '
          f'with {s["usable"]:,} usable responses. This is an unstratified prefix of the fixed '
          f'{s["planned"]:,}-question order. The original text was wrapped as a string under state.input, '
          'with each question and option set preserved.')
    if s['upstream_langchain_http_429']:
        text+=f' The upstream LangChain shared pool returned HTTP 429 on {s["upstream_langchain_http_429"]:,} attempts.'
    amount=s['reported_usd_subtotal']
    if amount is not None:
        text+=f' OpenRouter reported a USD {amount} subtotal across {s["reported_cost_rows"]:,} requests.'
    if s['unknown_charge_rows']:
        text+=f' Charges are unknown for {s["unknown_charge_rows"]:,} requests.'
    if (s['state']=='ended' and s['attempted']==APPROVED_ATTEMPTS
            and s.get('independent_audit_sha256')==APPROVED_AUDIT):
        text+=' Upstream LangChain throttling recurred after two cooldowns and again after OpenRouter’s daily allowance reset at midnight UTC.'
    latency=(f' Latency was {s["median_ms"]:.2f} ms median and {s["p95_ms"]:.2f} ms p95 '
             f'across all {s["attempted"]:,} first attempts')
    if s['http_status_counts'].get('429'):
        latency+=', including HTTP 429 responses'
    text+=latency+'.'
    text+=(' Testing is paused.' if s['state']=='paused' else
           ' Testing ended after repeated upstream rate limits.' if s['upstream_langchain_http_429'] else
           ' Testing ended after this prefix.')
    text+=' The main ranking and cutoff apply to completed full-bank results.'
    return text


def update_docs(parent,out,summary):
    text=prose(summary)
    for name in ('report.html','README_V5.md'):
        original=(parent/name).read_text()
        assert original.count(PENDING)==1
        if name=='report.html':
            replacement=(f' <span id="{ANCHOR}">'+escape(text.strip())+
                         f' <a href="{SUMMARY}">Partial audit</a> · <a href="{EVIDENCE}">Answer-free evidence</a>.</span>')
        else:
            replacement=text+f' [Partial audit]({SUMMARY}) · [Answer-free evidence]({EVIDENCE}).'
        (out/name).write_text(original.replace(PENDING,replacement))


def build(args):
    parent,out=args.parent.resolve(),args.output.resolve()
    base=parent_inventory(parent)
    assert not out.exists() and not out.is_relative_to(parent)
    rows,summary=load_audit(parent,args.run,args.audit,args.bindings,args.outcome)
    audit_hash,binding_hash=sha(args.audit),sha(args.bindings)
    if args.approval:
        approval=read(args.approval)
        assert approval==dict(
            publication_approved=True,outcome=args.outcome,audit_sha256=audit_hash,
            bindings_sha256=binding_hash,parent_commit=PARENT_COMMIT,
        )
    else:
        assert out.is_relative_to(Path(__file__).resolve().parent)
    copytree(parent,out)
    put_table(out/EVIDENCE,csv_bytes(rows,FIELDS))
    summary.update(independent_audit_sha256=audit_hash,independent_bindings_sha256=binding_hash,
                   public_evidence_sha256=sha(out/EVIDENCE))
    if args.approval:
        verify_approval_data(summary,out/EVIDENCE)
    write(out/SUMMARY,summary)
    update_docs(parent,out,summary)
    files=inventory(out)
    files.pop('manifest.json')
    protected={name:value for name,value in base.items() if name not in UPDATED}
    assert all(files[k]==v for k,v in protected.items())
    manifest={
        **read(parent/'manifest.json'),'version':VERSION,'frozen_parent_release':PARENT,
        'frozen_parent_commit':PARENT_COMMIT,'frozen_parent_manifest_sha256':PARENT_MANIFEST,
        'raven_partial_attempts':summary['attempted'],'raven_partial_summary_sha256':sha(out/SUMMARY),
        'publication_status':'approved' if args.approval else 'private preview',
        'approval_sha256':sha(args.approval) if args.approval else None,
        'source_files_sha256':{f'scripts/{Path(__file__).name}':sha(Path(__file__))},
        'unchanged_files_sha256':protected,'files_sha256':files,
    }
    write(out/'manifest.json',manifest)
    verify(parent,out,allow_preview=not bool(args.approval))


def verify(parent,release,mirror=None,allow_preview=False):
    base=parent_inventory(parent)
    manifest=read(release/'manifest.json')
    original=read(parent/'manifest.json')
    assert manifest['version']==VERSION and manifest['frozen_parent_release']==PARENT
    assert manifest['frozen_parent_commit']==PARENT_COMMIT and manifest['frozen_parent_manifest_sha256']==PARENT_MANIFEST
    assert manifest['publication_status']=='approved' or (allow_preview and manifest['publication_status']=='private preview')
    assert manifest['source_files_sha256']=={f'scripts/{Path(__file__).name}':sha(Path(__file__))}
    for key in original.keys()-{'version','frozen_parent_release','frozen_parent_manifest_sha256',
                                 'source_files_sha256','unchanged_files_sha256','files_sha256'}:
        assert manifest[key]==original[key]
    actual=inventory(release)
    actual.pop('manifest.json')
    assert manifest['files_sha256']==actual
    assert actual.keys()==(base.keys()-{'manifest.json'})|{SUMMARY,EVIDENCE}
    protected={name:value for name,value in base.items() if name not in UPDATED}
    assert manifest['unchanged_files_sha256']==protected
    assert all(actual[k]==v for k,v in protected.items())
    assert sha(release/SUMMARY)==manifest['raven_partial_summary_sha256']
    summary=read(release/SUMMARY)
    assert summary['attempted']==manifest['raven_partial_attempts']
    assert summary['public_evidence_sha256']==sha(release/EVIDENCE)
    if manifest['publication_status']=='approved':
        verify_approval_data(summary,release/EVIDENCE)
    bank={row['id']:row for row in jsonl(parent/'questions_1456.jsonl')}
    assert len(bank)==N
    records=rows(release/EVIDENCE)
    for row in records:
        assert row.keys()==set(FIELDS)
        check_bank_row(row,bank[row['item_id']])
        for key in ('usable','correct'):
            row[key]=truth(row[key])
        for key in ('sequence','attempt','http_status'):
            row[key]=int(row[key]) if row[key] else None
        row['reported_usd']=row['reported_usd'] or None
        row['latency_ms']=float(row['latency_ms'])
    totals=summarize(records,summary['state'])
    assert all(summary[key]==value for key,value in totals.items())
    for name in ('report.html','README_V5.md'):
        original=(parent/name).read_text()
        after=(release/name).read_text()
        assert PENDING not in after
        start=original.index(PENDING)
        assert after.startswith(original[:start]) and after.endswith(original[start+len(PENDING):])
        assert (escape(prose(summary).strip()) if name=='report.html' else prose(summary)) in after
        if name=='report.html':
            assert after.count(f'id="{ANCHOR}"')==1
        assert SUMMARY in after and EVIDENCE in after
    if mirror:
        assert inventory(mirror)==inventory(release)
    print(f'PASS {summary["attempted"]} audited Raven first attempts kept separate from the full-bank benchmark.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    mode=cli.add_subparsers(dest='mode',required=True)
    make=mode.add_parser('build')
    for name in ('parent','audit','bindings','output'):
        make.add_argument(f'--{name}',type=Path,required=True)
    make.add_argument('--run',type=Path,default=RUN)
    make.add_argument('--outcome',choices=('paused','ended'),required=True)
    make.add_argument('--approval',type=Path)
    check=mode.add_parser('verify')
    check.add_argument('release',type=Path)
    check.add_argument('parent',type=Path)
    check.add_argument('--mirror',type=Path)
    check.add_argument('--allow-preview',action='store_true')
    args=cli.parse_args()
    if args.mode=='build':
        build(args)
    else:
        verify(args.parent,args.release,args.mirror,args.allow_preview)
