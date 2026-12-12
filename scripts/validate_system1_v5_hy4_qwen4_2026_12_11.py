"""Recalculate new v5 hosted reference scores and verify the sealed presentation offline."""
import argparse
from collections import defaultdict
import csv
from html import unescape
import io
from pathlib import Path
import re

import system1_v5_hy4_qwen4_schema as v5

MODEL_ORDER=re.compile(r'<tr data-overall-model="([^"]+)">')
CARD_ORDER=re.compile(r'<article class="mobile-card" data-overall-model="([^"]+)">')
MATRIX=re.compile(r'data-model="([^"]+)" data-category="([^"]+)" data-correct="(\d+)" data-n="(\d+)"')
FIGURE_COLORS=('#16728c','#7c3aed','#b2364b','#806100')
KEY=('Teal · hosted decision','Purple · single-computer local',
     'Rose · two-computer Ethernet local','Gold · reasoning-off LLM')


def sealed(path):
    manifest=v5.read(path/'manifest.json')
    files=v5.inventory(path)
    files.pop('manifest.json')
    assert files==manifest['files_sha256']
    return manifest


def main_tables(release,parent,extra,receipt):
    for i,name in enumerate(v5.FILES):
        before=v5.raw_table(parent/name)
        columns=next(csv.reader(io.StringIO(before.decode())))
        assert v5.raw_table(release/name)==before+v5.csv_bytes(extra[i],columns,header=False),name
        assert receipt['csv_append_proofs'][name]==dict(
            original_rows=(v5.ORIGINAL*v5.N if i<3 else v5.ORIGINAL*43),
            appended_rows=len(extra[i]),old_csv_bytes_exact_prefix=True,
            original_uncompressed_sha256=v5.digest(before),
        )


def presentation(release,stats,aliases,category_rows):
    report=(release/'report.html').read_text()
    markdown=(release/'README_V5.md').read_text()
    mids=stats['ranked_model_ids']
    figures=tuple(release/(stem+'.svg') for stem in v5.FIGURES)
    assert len(mids) and len(figures)==12
    for mid,label in aliases.items():
        old=stats['models'][mid]['label']
        assert label in report and label in markdown and old not in report and old not in markdown
    assert 'RTX 2060 and 6 GB' in report and 'ETHERNET' not in aliases.values()
    start=report.index('<p id="model-deployment-key">')
    assert start < report.index('src="comparison_accuracy.png"')
    assert KEY[0] in report[start:report.index('</p>',start)] and all(k in report for k in KEY)
    assert 'Speed and known cost use fixed' in report
    assert v5.LABEL_TITLE in report and v5.LABEL_TITLE in markdown
    ranks=v5.hosted_refresh_rank_text(stats)
    refresh=report.split('<section id="hosted-refresh">',1)[1].split('</section>',1)[0]
    assert ranks in unescape(refresh) and ranks in markdown
    assert 'Current active ranks:' not in refresh and 'Current active ranks:' not in markdown
    for fact in ('11 invalid replies had a length finish at the shared 16-token cap.',
                 'One HY4 Flash reply finished normally and returned an option ID outside the allowed set.',
                 'QwenCloud’s native decision-model is a separate service outside this evaluation.'):
        assert fact in unescape(report) and fact in markdown
    command,=re.findall(r'^python3 scripts/validate_system1_v5_hy4_qwen4_2026_12_11.py .*$',markdown,re.M)
    assert '--mirror' not in command
    assert 'exact weights' in report.lower() or 'served weights' in report.lower()
    assert MODEL_ORDER.findall(report)==mids+mids
    assert CARD_ORDER.findall(report)==mids
    assert len(MATRIX.findall(report))==len(mids)*43
    assert {(mid,fid):(int(right),int(n)) for mid,fid,right,n in MATRIX.findall(report)}=={
        (r['model_id'],r['family_id']):(int(r['correct']),int(r['n'])) for r in category_rows if r['model_id'] in mids
    }
    for mid,spec in v5.MODELS.items():
        shown=stats['models'][mid]
        assert spec.label in report and spec.label in markdown
        assert spec.endpoint in report and spec.tag in report
        if mid in mids:
            assert shown['correct']>=v5.CUTOFF
            assert spec.label in unescape((release/'comparison_accuracy.svg').read_text())
        else:
            assert shown['correct']<v5.CUTOFF
            assert spec.label in report.split('<section id="below-cutoff">',1)[1].split('</section>',1)[0]
    for svg in figures:
        text=unescape(svg.read_text())
        assert 'id="model-deployment-key"' in text and all(k in text for k in KEY)
        assert all(c in text for c in FIGURE_COLORS)
        assert all(label in text for label in aliases.values()) and ' · 2×RTX 2060' not in text
        with svg.with_suffix('.png').open('rb') as f:
            assert f.read(16)==b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'


def verify(release,parent,repo,mirror=None):
    assert parent.name==v5.PARENT
    old,sealed_new=sealed(parent),sealed(release)
    assert sealed_new['version']==v5.VERSION and sealed_new['frozen_parent_release']==v5.PARENT
    assert sealed_new['frozen_parent_manifest_sha256']==v5.sha(parent/'manifest.json')
    assert sealed_new['source_files_sha256']=={f'scripts/{name}':v5.sha(repo/'scripts'/name) for name in v5.CODE}
    preserved={n:d for n,d in old['files_sha256'].items() if n not in v5.MUTABLE}
    assert sealed_new['unchanged_files_sha256']==preserved
    assert all(sealed_new['files_sha256'][n]==d for n,d in preserved.items())
    for name in ('manifest.json','audit_receipt.json'):
        assert (release/f'parent_local_labels_{name}').read_bytes()==(parent/name).read_bytes()
    assert v5.sha(release/'questions_1456.jsonl')==v5.BANK_SHA

    source=v5.read(release/v5.SOURCES)
    v5.validate_sources(source,parent)
    receipt=v5.read(release/'audit_receipt.json')
    assert v5.hash_values(receipt,('approval','independent_raw_review','source_item_evidence','source_metadata'))
    assert receipt['source_item_evidence_sha256']==source['evidence_sha256']
    assert receipt['source_metadata_sha256']==v5.sha(release/v5.SOURCES)
    assert receipt['status']=='pass' and receipt['source_release']==v5.PARENT
    assert receipt['source_manifest_sha256']==v5.sha(parent/'manifest.json')
    assert receipt['base_models_retained']==v5.ORIGINAL and receipt['models_added']==list(v5.MODELS)
    assert receipt['prior_primary_rows_and_objects_unchanged'] is True
    assert receipt['readiness_excluded'] is True and receipt['no_scored_retries'] is True
    assert receipt['unchanged_files_sha256']==preserved
    stats=v5.read(release/'statistics.json')
    prev=v5.read(parent/'statistics.json')
    cost=v5.read(release/'cost_statistics.json')['models']
    old_cost=v5.read(parent/'cost_statistics.json')['models']
    assert len(prev['models'])==v5.ORIGINAL and len(cost)==len(stats['models'])==v5.ORIGINAL+len(v5.MODELS)
    assert set(stats['models'])==set(prev['models'])|v5.MODELS.keys()
    assert all(stats['models'][k]==row and cost[k]==old_cost[k] for k,row in prev['models'].items())
    for field in ('questions','categories','minimum_overall_accuracy','inclusion_threshold','superseded_model_ids'):
        assert stats[field]==prev[field]==sealed_new[field]
    for field in ('partial_screen_models','partial_records_per_ledger','dec3_screen_models','dec3_screen_records',
                  't_decision_screen_models','t_decision_screen_records'):
        assert sealed_new[field]==old[field]
    assert stats['version']==v5.VERSION and stats['questions']==v5.N and stats['categories']==43
    assert stats['inclusion_threshold']['minimum_correct']==v5.CUTOFF and stats['minimum_overall_accuracy']==.45
    ranked,below=v5.main_order(stats['models'],stats['superseded_model_ids'])
    assert ranked==stats['ranked_model_ids'] and below==stats['below_cutoff']
    assert sealed_new['measured_models']==len(stats['models']) and sealed_new['main_models']==len(ranked)
    for key,count in (
        ('measured_configurations',len(stats['models'])),('main_configurations',len(ranked)),
        ('below_cutoff_configurations',len(below)),('superseded_configurations',len(stats['superseded_model_ids'])),
        ('questions',v5.N),('categories',43),
    ):
        assert receipt[key]==count
    for kind in ('timing','cost','correctness'):
        assert receipt[f'individual_{kind}_records']==len(stats['models'])*v5.N

    questions={q['id']:q for q in v5.jsonl(release/'questions_1456.jsonl')}
    guide=v5.read(release/'category_guide.json')
    records=[v5.parse_usage_row(row) for row in v5.rows(release/v5.USAGE)]
    assert len(records)==v5.N*len(v5.MODELS)
    assert v5.digest(b''.join(v5.canonical(row)+b'\n' for row in records))==source['evidence_sha256']
    items=v5.grouped(records,'model_id')
    assert items.keys()==v5.MODELS.keys()
    audits=v5.read(release/v5.AUDITS)
    assert audits.keys()==v5.MODELS.keys()
    extra=[[] for _ in v5.FILES]
    for mid in v5.MODELS:
        summary,fees,audit,tables=v5.derive(mid,items[mid],questions,guide,source['models'][mid])
        assert (summary,fees,audit)==(stats['models'][mid],cost[mid],audits[mid])
        for combined,table in zip(extra,tables):
            combined.extend(table)
    main_tables(release,parent,extra,receipt)
    flags=defaultdict(dict)
    for row in v5.rows(release/v5.FILES[2]):
        flags[row['model_id']][row['item_id']]=v5.truth(row['usable']),v5.truth(row['correct'])
    assert v5.read(release/v5.MATCHED)==v5.compute_matches(flags,questions,guide)
    aliases=v5.read(release/'display_names.json')
    assert aliases==v5.read(parent/'display_names.json')
    presentation(release,stats,aliases,v5.rows(release/'all_category_scores.csv'))
    if mirror:
        assert v5.inventory(release)==v5.inventory(mirror)
        root_doc=(repo/'README.md').read_text()
        command,=re.findall(r'^python3 scripts/validate_system1_v5_hy4_qwen4_2026_12_11.py .*$',root_doc,re.M)
        assert command.count('--mirror')==1 and command.endswith('--mirror docs/v5')
        assert v5.hosted_refresh_rank_text(stats) in root_doc
    print(f'PASS: {len(stats["models"])} complete models; {len(ranked)} qualifying; preserved measurements; validated report and 12 chart pairs.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release',type=Path)
    parser.add_argument('parent',type=Path)
    parser.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--mirror',type=Path)
    args=parser.parse_args()
    verify(args.release,args.parent,args.repo,args.mirror)
