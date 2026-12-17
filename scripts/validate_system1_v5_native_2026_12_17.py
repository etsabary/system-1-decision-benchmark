"""Verify audited December 17 native runs and historical v5 evidence offline."""
import argparse
from collections import defaultdict
import csv
from html import unescape
from html.parser import HTMLParser
import io
from pathlib import Path
import re
from urllib.parse import urlsplit

import system1_v5_native_2026_12_17_schema as v5


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=set()
        self.targets=[]

    def handle_starttag(self,tag,attrs):
        fields=dict(attrs)
        if 'id' in fields:
            assert fields['id'] not in self.ids
            self.ids.add(fields['id'])
        self.targets.extend(fields[k] for k in ('href','src') if k in fields)

    def verify(self,directory):
        for target in self.targets:
            href=urlsplit(target)
            if href.scheme or href.netloc:
                continue
            if href.path:
                assert (directory/href.path).is_file(),target
            elif href.fragment:
                assert href.fragment in self.ids,target


def sealed(path):
    manifest=v5.read(path/'manifest.json')
    inventory=v5.inventory(path)
    inventory.pop('manifest.json')
    assert manifest['files_sha256']==inventory
    return manifest


def verify_tables(release,parent,extra,receipt):
    for i,name in enumerate(v5.FILES):
        before=v5.raw_table(parent/name)
        cols=next(csv.reader(io.StringIO(before.decode())))
        assert v5.raw_table(release/name)==before+v5.csv_bytes(extra[i],cols,header=False),name
        assert receipt['csv_append_proofs'][name]=={
            'original_rows':v5.ORIGINAL*(v5.N if i<3 else 43),'appended_rows':len(extra[i]),
            'old_csv_bytes_exact_prefix':True,'original_uncompressed_sha256':v5.digest(before),
        }


def verify_cohort(stats,old,ids):
    assert stats['models'].keys()==old['models'].keys()|set(ids)
    assert all(stats['models'][m]==data for m,data in old['models'].items())
    previous=old['supersession_decisions']
    new=stats['supersession_decisions']
    assert new[:len(previous)]==previous
    expected=[(v5.BY_ID[mid].reference,mid) for mid in ids if v5.BY_ID[mid].replaces]
    assert [(d['previous_model_id'],d['new_model_id']) for d in new[len(previous):]]==expected
    assert stats['superseded_model_ids']==old['superseded_model_ids']+[mid for mid,_ in expected]
    assert {'liquid13_ultra','pplx_decider13_native_20261112','pplx_decider_flash13_native_20261112'}<=set(stats['ranked_model_ids'])
    main,below=v5.main_order(stats['models'],stats['superseded_model_ids'])
    assert main==stats['ranked_model_ids'] and below==stats['below_cutoff']


def presentation(release,stats,ids,aliases,categories):
    report=(release/'report.html').read_text()
    md=(release/'README_V5.md').read_text()
    mids=stats['ranked_model_ids']
    assert re.findall(r'<tr data-overall-model="([^"]+)">',report)==mids+mids
    assert re.findall(r'<article class="mobile-card" data-overall-model="([^"]+)">',report)==mids
    found=re.findall(r'data-model="([^"]+)" data-category="([^"]+)" data-correct="(\d+)" data-n="(\d+)"',report)
    assert len(found)==len(mids)*43
    expected={(r['model_id'],r['family_id']):(r['correct'],r['n']) for r in categories if r['model_id'] in mids}
    assert {(m,fam):(correct,n) for m,fam,correct,n in found}==expected
    parser=Links()
    parser.feed(report)
    parser.verify(release)
    assert {'dec17-native','model-deployment-key'}<=parser.ids
    assert report.index('id="model-deployment-key"')<report.index('src="comparison_accuracy.png"')
    assert 'Speed and known cost use fixed' in report
    assert ' · 2×RTX 2060' not in report and ' · 2×RTX 2060' not in md
    assert {a for a in aliases.values()}<=set(re.findall(r'class="model-name"[^>]*>([^<]+)',report))
    for mid in ids:
        spec=v5.BY_ID[mid]
        assert spec.label in report and spec.label in md and spec.alias in report
        shown=v5.read(release/'dec17_native_model_audits.json')[mid]
        assert 'Provider output accounting' in md and shown['declared_checkpoint'] in report
        if mid in stats['below_cutoff']:
            assert spec.label in report.split('<section id="below-cutoff">',1)[1].split('</section>',1)[0]
    labels=('Teal · hosted decision','Purple · single-computer local',
            'Rose · two-computer Ethernet local','Gold · reasoning-off LLM')
    for stem in v5.FIGURES:
        text=unescape((release/(stem+'.svg')).read_text())
        assert all(label in text for label in (*labels,*aliases.values()))
        assert 'id="model-deployment-key"' in text and ' · 2×RTX 2060' not in text
        assert all(color in text for color in ('#16728c','#7c3aed','#b2364b','#806100'))
        with (release/(stem+'.png')).open('rb') as picture:
            assert picture.read(16)==b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'


def verify(release,parent,repo,mirror=None):
    assert parent.name==v5.PARENT
    old_manifest,manifest=sealed(parent),sealed(release)
    assert manifest['version']==v5.VERSION and manifest['frozen_parent_release']==v5.PARENT
    assert manifest['frozen_parent_manifest_sha256']==v5.sha(parent/'manifest.json')
    assert manifest['source_files_sha256']=={f'scripts/{name}':v5.sha(repo/'scripts'/name) for name in v5.CODE}
    protected={name:dig for name,dig in old_manifest['files_sha256'].items() if name not in v5.MUTABLE}
    assert manifest['unchanged_files_sha256']==protected
    assert all(manifest['files_sha256'][k]==d for k,d in protected.items())
    for name in ('manifest.json','audit_receipt.json'):
        assert (release/f'parent_dec11_openrouter_{name}').read_bytes()==(parent/name).read_bytes()
    source=v5.read(release/v5.SOURCES)
    v5.check_source(source,parent)
    ids=list(source['models'])
    receipt=v5.read(release/'audit_receipt.json')
    assert receipt['status']=='pass' and receipt['base_models_retained']==v5.ORIGINAL
    assert receipt['models_added']==ids and receipt['unchanged_files_sha256']==protected
    assert receipt['source_release']==v5.PARENT and receipt['source_manifest_sha256']==v5.sha(parent/'manifest.json')
    assert receipt['prior_primary_rows_and_objects_unchanged'] is True
    assert receipt['readiness_excluded'] is True and receipt['no_scored_retries'] is True
    assert v5.hash_values(receipt,('approval','independent_raw_review','source_item_evidence','source_metadata'))
    assert receipt['source_item_evidence_sha256']==source['evidence_sha256']
    assert receipt['source_metadata_sha256']==v5.sha(release/v5.SOURCES)
    assert v5.sha(release/'questions_1456.jsonl')==v5.BANK_SHA
    stats=v5.read(release/'statistics.json')
    old=v5.read(parent/'statistics.json')
    cost=v5.read(release/'cost_statistics.json')['models']
    old_cost=v5.read(parent/'cost_statistics.json')['models']
    n=len(stats['models'])
    assert stats['version']==v5.VERSION and n==v5.ORIGINAL+len(ids)==len(cost)
    assert all(cost[mid]==data for mid,data in old_cost.items())
    verify_cohort(stats,old,ids)
    for key in ('questions','categories','minimum_overall_accuracy','inclusion_threshold'):
        assert stats[key]==old[key]==manifest[key]
    assert manifest['superseded_model_ids']==stats['superseded_model_ids']
    assert manifest['measured_models']==n and manifest['main_models']==len(stats['ranked_model_ids'])
    for key in ('partial_screen_models','partial_records_per_ledger','dec3_screen_models','dec3_screen_records',
                't_decision_screen_models','t_decision_screen_records'):
        assert manifest[key]==old_manifest[key]
    assert (receipt['questions'],receipt['categories'],receipt['measured_configurations'],receipt['main_configurations'],
            receipt['below_cutoff_configurations'],receipt['superseded_configurations'])==(
        v5.N,43,n,len(stats['ranked_model_ids']),len(stats['below_cutoff']),len(stats['superseded_model_ids']))
    for label in ('timing','cost','correctness'):
        assert receipt[f'individual_{label}_records']==n*v5.N
    questions={q['id']:q for q in v5.jsonl(release/'questions_1456.jsonl')}
    guide=v5.read(release/'category_guide.json')
    rows=[v5.parse_usage(r) for r in v5.rows(release/v5.USAGE)]
    assert v5.digest(b''.join(v5.canonical(r)+b'\n' for r in rows))==source['evidence_sha256']
    items=v5.grouped(rows,'model_id')
    assert list(items)==ids
    audits=v5.read(release/v5.AUDITS)
    extra=[[] for _ in v5.FILES]
    for mid,records in items.items():
        m,c,a,tables=v5.derive(mid,records,questions,guide,source['models'][mid])
        assert (m,c,a)==(stats['models'][mid],cost[mid],audits[mid])
        for dest,table in zip(extra,tables):
            dest.extend(table)
    verify_tables(release,parent,extra,receipt)
    flags=defaultdict(dict)
    for row in v5.rows(release/v5.FILES[2]):
        flags[row['model_id']][row['item_id']]=(v5.truth(row['usable']),v5.truth(row['correct']))
    assert v5.read(release/v5.MATCHES)==v5.matched(flags,questions,guide,ids)
    presentation(release,stats,ids,v5.read(parent/'display_names.json'),v5.rows(release/'all_category_scores.csv'))
    if mirror:
        assert v5.inventory(mirror)==v5.inventory(release)
    print(f'PASS {n} complete configurations, {len(stats["ranked_model_ids"])} active, {n*v5.N:,} rows in each main ledger.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('release',type=Path)
    cli.add_argument('parent',type=Path)
    cli.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[1])
    cli.add_argument('--mirror',type=Path)
    args=cli.parse_args()
    verify(args.release,args.parent,args.repo,args.mirror)
