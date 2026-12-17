"""Publish audited December 17 native decision measurements on the frozen v5 bank."""
import argparse
from collections import defaultdict
from decimal import Decimal
from html import escape
import json
from pathlib import Path
import re
import shutil
import sys
import textwrap

import system1_v5_native_2026_12_17_schema as v5
from publish_system1_v5_hy4_qwen4_2026_12_11 import excerpt, named_roles, replace_inner, replace_once, section


def load_evidence(args):
    meta=args.evidence/'native_sources.json'
    items=args.evidence/'native_evidence.jsonl'
    approval=v5.read(args.approval)
    assert approval['publication_approved'] is True
    assert approval['evidence_sha256']==v5.sha(items)
    assert approval['sources_sha256']==v5.sha(meta)
    assert approval['independent_review_sha256']==v5.sha(args.review)
    sources=v5.read(meta)
    assert sources['evidence_sha256']==approval['evidence_sha256']
    v5.check_source(sources,args.parent)
    records=v5.grouped(v5.jsonl(items),'model_id')
    assert records.keys()==sources['models'].keys()
    return sources,records


def new_cohort(stats,ids):
    superseded=list(stats['superseded_model_ids'])
    decisions=list(stats['supersession_decisions'])
    for mid in ids:
        spec=v5.BY_ID[mid]
        if spec.replaces:
            assert spec.reference in stats['models'] and spec.reference not in superseded
            superseded.append(spec.reference)
            reason='Separately measured current family version on the frozen bank. Prior evidence remains in the dated release.'
            if mid=='fastino_glide_ro27_bf16':
                reason='Same Fastino default alias now serves the measured 27B read-once BF16 engine glide_ro27. The original engine retains its own measurement and provenance.'
            decisions.append(dict(previous_model_id=spec.reference,new_model_id=mid,
                                  decision='supersede_previous_default_configuration',reason=reason))
    return superseded,decisions


def assemble(args,sources,records):
    parent,output=args.parent,args.output
    assert parent.name==v5.PARENT and not output.exists() and not output.is_relative_to(parent)
    old_manifest=v5.read(parent/'manifest.json')
    files=v5.inventory(parent)
    assert files=={**old_manifest['files_sha256'],'manifest.json':v5.sha(parent/'manifest.json')}
    stats=v5.read(parent/'statistics.json')
    costs=v5.read(parent/'cost_statistics.json')
    models=stats['models']
    assert len(models)==v5.ORIGINAL and models.keys()==costs['models'].keys()
    assert not models.keys() & records.keys()
    assert stats['questions']==v5.N and stats['categories']==43
    assert stats['inclusion_threshold']['minimum_correct']==v5.CUTOFF
    assert stats['minimum_overall_accuracy']==.45
    questions={q['id']:q for q in v5.jsonl(parent/'questions_1456.jsonl')}
    guide=v5.read(parent/'category_guide.json')
    flags=defaultdict(dict)
    for r in v5.rows(parent/v5.FILES[2]):
        flags[r['model_id']][r['item_id']]=(v5.truth(r['usable']),v5.truth(r['correct']))
    supplemental=[[] for _ in v5.FILES]
    audits={}
    for mid,primary in records.items():
        model,cost,audit,tables=v5.derive(mid,primary,questions,guide,sources['models'][mid])
        models[mid]=model
        costs['models'][mid]=cost
        audits[mid]=audit
        flags[mid]={r['item_id']:(r['usable'],r['correct']) for r in primary}
        for target,rows in zip(supplemental,tables):
            target.extend(rows)
    superseded,decisions=new_cohort(stats,records)
    active,below=v5.main_order(models,superseded)
    stats.update(version=v5.VERSION,ranked_model_ids=active,below_cutoff=below,
                 superseded_model_ids=superseded,supersession_decisions=decisions)
    costs['scope']=f'{len(models)} complete configurations on the frozen 1,456-question bank with item-level cost evidence.'
    comparisons=v5.matched(flags,questions,guide,records)
    shutil.copytree(parent,output)
    proofs={name:v5.append(parent,output,name,table) for name,table in zip(v5.FILES,supplemental)}
    usage=[r for primary in records.values() for r in primary]
    v5.put_table(output/v5.USAGE,v5.csv_bytes(usage,v5.FIELDS))
    for name,value in (('statistics.json',stats),('cost_statistics.json',costs),(v5.AUDITS,audits),
                       (v5.SOURCES,sources),(v5.MATCHES,comparisons)):
        v5.write(output/name,value)
    for name in ('manifest.json','audit_receipt.json'):
        shutil.copyfile(parent/name,output/f'parent_dec11_openrouter_{name}')
    protected={name:dig for name,dig in files.items() if name not in v5.MUTABLE}
    return stats,costs['models'],guide,audits,comparisons,proofs,protected


def seal(args,result,sources):
    stats,_,_,audits,_,proofs,protected=result
    old=v5.read(args.parent/'manifest.json')
    n=len(stats['models'])
    receipt=dict(
        status='pass',source_release=v5.PARENT,source_manifest_sha256=v5.sha(args.parent/'manifest.json'),
        base_models_retained=v5.ORIGINAL,models_added=list(audits),questions=v5.N,categories=43,
        measured_configurations=n,main_configurations=len(stats['ranked_model_ids']),
        below_cutoff_configurations=len(stats['below_cutoff']),superseded_configurations=len(stats['superseded_model_ids']),
        csv_append_proofs=proofs,unchanged_files_sha256=protected,prior_primary_rows_and_objects_unchanged=True,
        readiness_excluded=True,no_scored_retries=True,approval_sha256=v5.sha(args.approval),
        independent_raw_review_sha256=v5.sha(args.review),source_item_evidence_sha256=sources['evidence_sha256'],
        source_metadata_sha256=v5.sha(args.output/v5.SOURCES),
        **{f'individual_{label}_records':n*v5.N for label in ('timing','cost','correctness')},
    )
    v5.write(args.output/'audit_receipt.json',receipt)
    files=v5.inventory(args.output)
    files.pop('manifest.json')
    assert all(files[k]==d for k,d in protected.items())
    manifest=dict(
        version=v5.VERSION,frozen_parent_release=v5.PARENT,frozen_parent_manifest_sha256=receipt['source_manifest_sha256'],
        measured_models=n,main_models=len(stats['ranked_model_ids']),
        **{k:stats[k] for k in ('questions','categories','minimum_overall_accuracy','inclusion_threshold','superseded_model_ids')},
        **{k:old[k] for k in ('partial_screen_models','partial_records_per_ledger','dec3_screen_models',
                             'dec3_screen_records','t_decision_screen_models','t_decision_screen_records')},
        unchanged_files_sha256=protected,
        source_files_sha256={f'scripts/{name}':v5.sha(args.repo/'scripts'/name) for name in v5.CODE},
        files_sha256=files,
    )
    v5.write(args.output/'manifest.json',manifest)


def facts(mid,models,audit,fees,previous_fees,comparisons,lookup,guide,ranked):
    spec=v5.BY_ID[mid]
    m=models[mid]
    other=models[spec.reference]
    p=comparisons['all_model_pairs'][spec.reference]
    result=(f'{m["correct"]:,}/{v5.N:,} correct ({m["accuracy"]:.2%}), {m["valid"]:,} usable. '
            f'Median {m["median_ms"]:.2f} ms and p95 {m["p95_ms"]:.2f} ms.')
    result+=(f' Rank {ranked.index(mid)+1} of {len(ranked)} qualifying configurations.'
              if mid in ranked else ' Score below the 45% main comparison threshold.')
    parts=[]
    if fees['reported_count']:
        parts.append(f'API reported USD {fees["reported_subtotal_usd"]} across {fees["reported_count"]:,} rows')
    if fees['tariff_estimate_count']:
        parts.append(f'captured tariffs estimate USD {fees["estimate_only_subtotal_usd"]} across {fees["tariff_estimate_count"]:,} rows')
    if fees['free_access_tariff_count']:
        parts.append(f'published free access covers {fees["free_access_tariff_count"]:,} rows without reported charges')
    if fees['unknown_count']:
        parts.append(f'{fees["unknown_count"]:,} charges lack usable cost evidence')
    result+=' '+'. '.join(p[0].upper()+p[1:] for p in parts)+'.'
    if 'aggregate_debit' in audit:
        balance=audit['aggregate_debit']
        result+=(f' The aggregate Nace debit of USD {balance["debit_usd"]} reconciled to the scored tariff estimate '
                 f'plus USD {balance["readiness_tariff_estimate_usd"]} estimated for the unscored readiness calls. '
                 'The API omitted per-request dollar charges.')
    comparison=(f'{other["label"]} scored {other["correct"]:,}/{v5.N:,} at {other["median_ms"]:.2f} ms median '
                f'and {other["p95_ms"]:.2f} ms p95. On the same inputs, {p["new_only_correct"]} were correct only '
                f'for {m["label"]} and {p["reference_only_correct"]} only for {other["label"]}. '
                f'Both returned usable answers on {p["commonly_usable"]:,} inputs.')
    if mid=='drex_max_v2':
        gap=other['correct']-m['correct']
        median_delta=other['median_ms']-m['median_ms']
        tail_delta=other['p95_ms']-m['p95_ms']
        comparison+=(f' Drex Max v2 answered {gap} fewer questions correctly. It reduced median and p95 '
                     f'latency by {median_delta:.2f} ms and {tail_delta:.2f} ms.')
        if Decimal(fees['estimate_only_subtotal_usd'])==Decimal(previous_fees[spec.reference]['estimate_only_subtotal_usd']):
            comparison+=' The two captured tariff estimates were equal on this bank.'
    by_family=comparisons['category_pairs'][spec.reference]
    candidates=sorted((fid for fid in guide if guide[fid]['questions']>=20),key=lambda fid:(
        (by_family[fid]['new_only_correct']-by_family[fid]['reference_only_correct'])/by_family[fid]['n'],fid))
    def changes(fid):
        row=lookup[mid,fid]
        prev=lookup[spec.reference,fid]
        return f'{row["family"]} ({row["correct"]}/{row["n"]} versus {prev["correct"]}/{prev["n"]})'
    strength=candidates[-1]
    weakness=candidates[0]
    comparison+=(f' Among categories with at least 20 inputs, the largest relative gain was {changes(strength)}.'
                 if by_family[strength]['new_only_correct']>by_family[strength]['reference_only_correct'] else
                 f' Among categories with at least 20 inputs, its closest relative result was {changes(strength)}.')
    comparison+=(f' The largest relative deficit was {changes(weakness)}.'
                 if by_family[weakness]['new_only_correct']<by_family[weakness]['reference_only_correct'] else
                 f' The smallest relative gain was {changes(weakness)}.')
    configuration=(f'Requested {spec.alias} via {spec.url}, pinned to {spec.provider}'
                   + (f' ({spec.tag})' if spec.tag else '')
                   + f'. The declared response identity was {spec.snapshot}. Precision was {audit["precision"]}. '
                   f'Provider output accounting was zero on {audit["zero_output_counter_rows"]:,}, '
                   f'nonzero on {audit["nonzero_output_counter_rows"]:,}, and unavailable on '
                   f'{audit["unknown_output_counter_rows"]:,} first attempts. '
                   f'Response bodies showed generated text on {audit["generated_text_rows"]:,} attempts.')
    unknown_reasoning=audit['unknown_reasoning_counter_rows']
    if unknown_reasoning==v5.N:
        configuration+=' The responses omitted a separate reasoning-token counter.'
    else:
        configuration+=(f' The reasoning-token counter was zero on {audit["zero_reasoning_counter_rows"]:,}, '
                        f'nonzero on {audit["nonzero_reasoning_counter_rows"]:,}, and unavailable on '
                        f'{unknown_reasoning:,} first attempts.')
    if audit['invalid_probability_rows'] or audit['argmax_disagreements']:
        configuration+=(f' Probability checks flagged {audit["invalid_probability_rows"]:,} usable distributions '
                        f'and {audit["argmax_disagreements"]:,} choice/argmax disagreements. '
                        f'The strict probability diagnostic scored {audit["strict_correct"]:,}/{v5.N:,}.')
    if mid=='fastino_glide_ro27_bf16':
        configuration+=' Fastino’s catalogue declares a 27B looped, read-once BF16 B200 configuration. Its mapping to the marketed GLiDE v1.3 name remains unverified.'
    if mid=='raven1_trajectory_free':
        configuration+=' The original text was carried as a string under state.input while the question stayed unchanged. Rounded probabilities can affect the strict diagnostic.'
    return result,comparison,configuration


def present(args,stats,cost,guide,audits,matches):
    """Regenerate the active displays; carry the previous report's dated notes forward."""
    sys.path.insert(0,str(args.repo/'scripts'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch, Rectangle
    import numpy as np
    import publish_system1_v2_presentation as style

    style.ROLE_COLORS={**style.ROLE_COLORS,'Local distributed':'#b2364b'}
    groups=style.GROUPS+[('numerical','IQ sequences and admissions-style mathematics',['F32','F33'])]
    style.GROUPS=groups
    OUT=args.output
    s={**stats,'models':{mid:dict(model) for mid,model in stats['models'].items()}}
    models=s['models']
    aliases=v5.read(OUT/'display_names.json')
    for mid,label in aliases.items():
        models[mid]['label']=label
    mids=s['ranked_model_ids']
    threshold=s['inclusion_threshold']
    cutoff=s['minimum_overall_accuracy']
    threshold_label='45% (at least 656/1,456 correct)'
    lookup={(r['model_id'],r['family_id']):r for r in v5.rows(OUT/'all_category_scores.csv')}
    assert len(lookup)==len(models)*43
    cost_floor=min([.001]+[float(cost[mid]['known_usd_per_1000'])*.5 for mid in mids
                         if cost[mid]['known_usd_per_1000'] is not None and Decimal(cost[mid]['known_usd_per_1000'])>0])
    esc=lambda value: escape(str(value),quote=True)
    def has_estimate(c):return bool(c['tariff_estimate_count'] or c.get('fx_estimate_count',0))

    def cv(mid):
     c=cost[mid]
     if c['local_unmeasured_count']:return 'Unmetered local', 'Hardware and electricity unmeasured'
     if c['known_usd_per_1000'] is None:return 'Unknown',f"{c['unknown_count']} charges unknown"
     value=Decimal(c['known_usd_per_1000']);suffix=' + ?' if c['unknown_count'] else ''
     basis=f"{c['reported_count']} reported; {c['tariff_estimate_count']} estimates; {c['free_access_tariff_count']} free-access; {c['unknown_count']} no-price/usage"
     if c.get('actual_charge_telemetry')=='unreported':basis+='; actual API charges unreported'
     if c.get('fx_estimate_count',0):
      basis=f"EUR {c['native_reported_subtotal']} reported ({c['native_reported_count']} records); {c['fx_estimate_count']} USD FX estimates; {c['unknown_count']} unknown"
      return '$'+f'{value:.5f}'+' FX est.'+suffix,basis
     if not value and c['free_access_tariff_count'] and c['unknown_count']:return 'Free access + ?',basis
     return '$'+f'{value:.5f}'+suffix,basis

    def total_cost(mid):
     c=cost[mid]
     if c['local_unmeasured_count']:return 'Unmetered local'
     if c['known_subtotal_usd'] is None:return 'Unknown'
     value=Decimal(c['known_subtotal_usd'])
     if c.get('fx_estimate_count',0):return '$'+f'{value:.5f}'+' FX est.'+(' + ?' if c['unknown_count'] else '')
     if not value and c['free_access_tariff_count'] and c['unknown_count']:return 'Free access + ?'
     if not value and c['free_access_tariff_count'] and not c['reported_count'] and not c['tariff_estimate_count']:return 'Free access*'
     return '$'+f'{value:.5f}'+(' + ?' if c['unknown_count'] else '')

    def cost_band(mid):
     c=cost[mid];value=c['known_usd_per_1000']
     if c['local_unmeasured_count'] or value is None:return None
     if Decimal(value)==0 and c['free_access_tariff_count'] and not c['reported_count'] and not c['tariff_estimate_count']:return None
     return style.cost_band(Decimal(value))

    def cost_cell(mid, total=False, verbose=True):
     value,basis=cv(mid);value=total_cost(mid) if total else value;band=cost_band(mid)
     bg=style.GRAY if band is None else style.BANDS[band]
     label='Unmetered / unknown' if band is None else style.BAND_NAMES[band]
     if verbose:detail=label+' · '+basis
     else:
      c=cost[mid]
      evidence='reported + estimated' if c['reported_count'] and c['tariff_estimate_count'] else 'estimate' if c['tariff_estimate_count'] else 'reported' if c['reported_count'] else 'access terms' if c['free_access_tariff_count'] else 'unmeasured'
      if c.get('fx_estimate_count',0):evidence=f"FX estimate · EUR {c['native_reported_subtotal']} reported"
      detail=label+' · '+evidence+(' · actual API charges unreported' if c.get('actual_charge_telemetry')=='unreported' else '')+(' · missing charges' if c['unknown_count'] else '')
     return f'<td class="cost {"incomplete" if cost[mid]["unknown_count"] else ""}" style="background:{bg}" data-cost-band="{band if band is not None else "unknown"}">{esc(value)}<small>{esc(detail)}</small></td>'

    def cost_mark(mid):
     band=cost_band(mid)
     return '⬜' if band is None else ['🟩','🟨','🟧','🟥'][band]

    def speed_mark(ms):return ['🟩','🟨','🟧','🟥'][style.speed_band(ms)]


    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'svg.hashsalt':'system1-v5-native-2026-12-17'})
    def save(fig,name):
     roles=named_roles()
     colors=[style.ROLE_COLORS[role] for role,_ in roles]
     labels=[name for _,name in roles]
     key=fig.legend([Patch(facecolor=c,edgecolor=c) for c in colors],labels,
                    loc='lower left',bbox_to_anchor=(.025,1.006),ncol=4,frameon=False,
                    fontsize=10,labelcolor=colors,columnspacing=1.9,handlelength=1)
     key.set_gid('model-deployment-key')
     fig.savefig(OUT/(name+'.png'),dpi=150,bbox_inches='tight',metadata={'Description':json.dumps({'model_ids':mids,'minimum_overall_accuracy':cutoff,'inclusion_threshold':threshold,'version':v5.VERSION})})
     fig.savefig(OUT/(name+'.svg'),bbox_inches='tight',metadata={'Date':None,'Description':json.dumps({'model_ids':mids,'minimum_overall_accuracy':cutoff,'inclusion_threshold':threshold,'version':v5.VERSION})})
     plt.close(fig)
     svg=OUT/(name+'.svg');svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n')

    fig,axes=plt.subplots(1,3,figsize=(21,13*len(mids)/26),sharey=True,gridspec_kw={'width_ratios':[1.1,1.15,1.15]});a,b,c=axes;y=np.arange(len(mids))
    colors=[style.ROLE_COLORS[models[mid]['role']] for mid in mids];a.barh(y,[100*models[mid]['accuracy'] for mid in mids],color=colors,height=.64);a.set_yticks(y,[models[mid]['label'] for mid in mids]);a.invert_yaxis();a.set_xlim(0,105)
    for lab,mid in zip(a.get_yticklabels(),mids):lab.set_color(style.ROLE_COLORS[models[mid]['role']]);lab.set_fontweight('bold')
    for iy,mid in enumerate(mids):
     m=models[mid];a.text(100*m['accuracy']+.7,iy,f"{m['accuracy']:.2%}",va='center',fontsize=9)
     b.plot([m['median_ms'],m['p95_ms']],[iy,iy],color='#9ca7b0',lw=1)
     for v,mark in [(m['median_ms'],'o'),(m['p95_ms'],'D')]:b.scatter(v,iy,marker=mark,s=48,facecolor=style.BANDS[style.speed_band(v)],edgecolor='#263d48',linewidth=.5,zorder=3)
     b.text(1.02,iy,f"{m['median_ms']:,.0f} / {m['p95_ms']:,.0f}",transform=b.get_yaxis_transform(),va='center',fontsize=8)
     val,_=cv(mid);cs=cost[mid];amount=cs['known_usd_per_1000']
     if amount is None or float(amount)==0:c.text(.02,iy,val,transform=c.get_yaxis_transform(),va='center',fontsize=8)
     else:
      k=float(amount);c.scatter(k,iy,marker='D' if has_estimate(cs) else 'o',s=48,facecolor=style.BANDS[style.cost_band(k)],edgecolor='#263d48',linewidth=.5)
      c.annotate(val,(k,iy),xytext=(5,0),textcoords='offset points',va='center',fontsize=8,color='#8e440c' if cs['unknown_count'] else '#17212c')
    a.set_title('ACCURACY',loc='left',fontweight='bold');a.set_xlabel('Correct / 1,456 · operational accuracy (%)')
    b.set_title('COMPLETE RESPONSE',loc='left',fontweight='bold');b.set_xscale('log');b.set_xlabel('Milliseconds · ● median / ◆ p95')
    c.set_title('COST / 1,000 QUESTIONS',loc='left',fontweight='bold');c.set_xscale('log');c.set_xlim(cost_floor,35);c.set_xlabel('USD · ● reported / ◆ estimated')
    for ax in axes:ax.spines[['top','right','left']].set_visible(False);ax.grid(axis='x',alpha=.16);ax.set_axisbelow(True);ax.tick_params(axis='y',length=0)
    fig.subplots_adjust(left=.24,right=.97,top=.91,bottom=.11,wspace=.55);fig.suptitle('System 1 Decision Benchmark · provisional v5',x=.04,y=.98,ha='left',fontsize=24,fontweight='bold');fig.text(.04,.945,f'1,456 questions · 43 categories · inclusion ≥{threshold_label}',fontsize=13)
    fig.text(.04,.045,'Speed/cost colours retain fixed bands.',fontsize=10)
    fig.text(.04,.023,'+ ? = known subtotal with unknown charges; unmetered local excludes hardware/electricity. Fixed subset of retained v4 records; cohort-conditioned selection. Full v4 remains archived.',fontsize=10)
    save(fig,'overview')

    # A single three-column image shrinks labels on the GitHub page and phones.
    # These three full-width companions keep the same ordering and colour bands.
    for kind,title in [('accuracy','Accuracy'),('latency','Response time'),('cost','Cost per 1,000 questions')]:
     fig,ax=plt.subplots(figsize=(11.5,14.8*len(mids)/26));yy=np.arange(len(mids))
     ax.set_yticks(yy,[models[mid]['label'] for mid in mids],fontsize=13);ax.invert_yaxis()
     for lab,mid in zip(ax.get_yticklabels(),mids):lab.set_color(style.ROLE_COLORS[models[mid]['role']]);lab.set_fontweight('bold')
     if kind=='accuracy':
      ax.barh(yy,[100*models[mid]['accuracy'] for mid in mids],color=[style.ROLE_COLORS[models[mid]['role']] for mid in mids],height=.66)
      ax.set_xlim(0,110);ax.set_xlabel('Correct / 1,456 · operational accuracy (%)',fontsize=13)
      for iy,mid in enumerate(mids):ax.text(100*models[mid]['accuracy']+1,iy,f"{models[mid]['accuracy']:.2%}",va='center',fontsize=12)
     elif kind=='latency':
      ax.set_xscale('log');ax.set_xlabel('Milliseconds · ● median / ◆ p95',fontsize=13)
      for iy,mid in enumerate(mids):
       m=models[mid];ax.plot([m['median_ms'],m['p95_ms']],[iy,iy],color='#7b8e98',lw=1.5)
       for value,marker in [(m['median_ms'],'o'),(m['p95_ms'],'D')]:ax.scatter(value,iy,marker=marker,s=65,facecolor=style.BANDS[style.speed_band(value)],edgecolor='#263d48',linewidth=.8,zorder=3)
       ax.text(1.02,iy,f"{m['median_ms']:,.0f} / {m['p95_ms']:,.0f}",transform=ax.get_yaxis_transform(),va='center',fontsize=11)
      ax.set_xlim(min(models[mid]['median_ms'] for mid in mids)*.75,max(models[mid]['p95_ms'] for mid in mids)*1.2)
     else:
      ax.set_xscale('log');ax.set_xlim(cost_floor,35);ax.set_xlabel('USD / 1,000 · ● reported / ◆ USD estimate',fontsize=13)
      for iy,mid in enumerate(mids):
       value,_=cv(mid);c=cost[mid];known=c['known_usd_per_1000'];band=cost_band(mid)
       if known is None or Decimal(known)==0:ax.text(.02,iy,value,transform=ax.get_yaxis_transform(),va='center',fontsize=11)
       else:
        v=float(known);ax.scatter(v,iy,marker='D' if has_estimate(c) else 'o',s=65,facecolor=style.GRAY if band is None else style.BANDS[band],edgecolor='#263d48',linewidth=.8)
        ax.annotate(value,(v,iy),xytext=(6,0),textcoords='offset points',va='center',fontsize=11,color='#8e440c' if c['unknown_count'] else '#17212c')
     ax.spines[['top','right','left']].set_visible(False);ax.grid(axis='x',alpha=.16);ax.set_axisbelow(True);ax.tick_params(axis='y',length=0);ax.tick_params(axis='x',labelsize=11)
     fig.subplots_adjust(left=.41,right=.87 if kind=='latency' else .94,top=.91,bottom=.10)
     fig.suptitle(title,x=.04,y=.975,ha='left',fontsize=22,fontweight='bold');fig.text(.04,.945,f'Provisional v5 · 1,456 questions · inclusion ≥{threshold_label}',fontsize=12)
     save(fig,'comparison_'+kind)

    for slug,title,fids in groups:
     a=np.array([[float(lookup[mid,fid]['accuracy']) for fid in fids] for mid in mids]);best=a.max(axis=0)
     fig,ax=plt.subplots(figsize=(13,15*len(mids)/26));im=ax.imshow(a,vmin=0,vmax=1,cmap='YlGnBu',aspect='auto');ax.set_yticks(range(len(mids)),[models[mid]['label'] for mid in mids],fontsize=12)
     for label,mid in zip(ax.get_yticklabels(),mids):label.set_color(style.ROLE_COLORS[models[mid]['role']]);label.set_fontweight('bold')
     names=[fid+'\n'+'\n'.join(textwrap.wrap(guide[fid]['display_name'],16))+f"\nn = {guide[fid]['questions']}" for fid in fids];ax.set_xticks(range(len(fids)),names,fontsize=11);ax.tick_params(top=True,labeltop=True,bottom=False,labelbottom=False,length=0,pad=10)
     ax.set_xticks(np.arange(-.5,len(fids)),minor=True);ax.set_yticks(np.arange(-.5,len(mids)),minor=True);ax.grid(which='minor',color='white',linewidth=1);ax.tick_params(which='minor',bottom=False,left=False)
     for iy,mid in enumerate(mids):
      for ix,fid in enumerate(fids):
       row=lookup[mid,fid];_,fg=style.accuracy_colors(a[iy,ix]);lead=a[iy,ix]==best[ix]
       ax.text(ix,iy,f"{row['correct']}/{row['n']}"+(' ★' if lead else '')+f"\n{a[iy,ix]:.1%}",ha='center',va='center',fontsize=12,color=fg)
       if lead:ax.add_patch(Rectangle((ix-.46,iy-.45),.92,.90,fill=False,edgecolor=fg,linewidth=1.1))
     bar=fig.colorbar(im,ax=ax,orientation='horizontal',fraction=.025,pad=.025,ticks=[0,.2,.4,.6,.8,1]);bar.ax.set_xticklabels(['0%','20%','40%','60%','80%','100%']);bar.set_label('Absolute accuracy · fixed scale across every group · ★ tied leaders')
     fig.suptitle(title,x=.02,y=.995,fontsize=19,fontweight='bold',ha='left');fig.text(.02,.008,f'Same overall model order. Inclusion ≥{threshold_label} overall; category counts vary.',fontsize=10);fig.subplots_adjust(left=.37,top=.86,bottom=.065,right=.985);save(fig,'categories_'+slug)

    overall=[];more_rows=[];mobile_cards=[];costrows=[]
    for mid in mids:
     m=models[mid];value,basis=cv(mid);coverage=f"{m['valid']}/{m['n']} ({m['coverage']:.2%})"
     detail=f"{m['accuracy']:.2%}"+(f"–{m['accuracy_upper_if_all_unusable_correct']:.2%} possible" if m['valid']<m['n'] else '')
     overall.append('<tr data-overall-model="'+esc(mid)+'"><td>'+style.model_name(mid,models)+'</td><td>'+f"{m['correct']:,}/{m['n']:,}<small>{detail}</small></td>"+style.speed_cell(m['median_ms'])+style.speed_cell(m['p95_ms'])+cost_cell(mid,True,False)+cost_cell(mid,False,False)+f"<td>{coverage}</td></tr>")
     more_rows.append('<tr data-overall-model="'+esc(mid)+'"><td>'+style.model_name(mid,models)+f"</td><td>{m['macro_category_accuracy']:.2%}</td><td>{m['answer_accuracy_among_usable']:.2%}</td><td>{coverage}</td></tr>")
     medband=style.speed_band(m['median_ms']);tailband=style.speed_band(m['p95_ms']);band=cost_band(mid)
     med=style.BANDS[medband];tail=style.BANDS[tailband];moneybg=style.GRAY if band is None else style.BANDS[band]
     costlabel='Unmetered / unknown' if band is None else style.BAND_NAMES[band]
     mobile_cards.append('<article class="mobile-card" data-overall-model="'+esc(mid)+'"><h3>'+style.model_name(mid,models)+'</h3><div class="mobile-grid"><div><strong>'+f"{m['accuracy']:.2%}</strong><span>Accuracy · {m['correct']:,}/{m['n']:,}</span></div>"+f'<div><strong>{m["valid"]:,}/{m["n"]:,}</strong><span>Usable responses</span></div><div style="background:{med}" data-mobile-speed-band="{medband}"><strong>{m["median_ms"]:,.0f} ms</strong><span>Median · {style.BAND_NAMES[medband]}</span></div><div style="background:{tail}" data-mobile-speed-band="{tailband}"><strong>{m["p95_ms"]:,.0f} ms</strong><span>p95 · {style.BAND_NAMES[tailband]}</span></div><div style="background:{moneybg}" data-mobile-cost-band="{band if band is not None else "unknown"}"><strong>{esc(total_cost(mid))}</strong><span>Selected-record cost · {costlabel}</span></div><div style="background:{moneybg}" data-mobile-cost-band="{band if band is not None else "unknown"}"><strong>{esc(value)}</strong><span>Cost per 1,000 · {costlabel}</span></div></div><p>'+esc(basis)+'</p></article>')
    for mid in sorted(models,key=lambda x:(-models[x]['accuracy'],x)):
     cs=cost[mid];value,basis=cv(mid)
     costrows.append('<tr><td>'+style.model_name(mid,models)+'</td>'+cost_cell(mid)+cost_cell(mid,True)+'<td>'+esc(basis)+'</td></tr>')
    def table(head,rows):
     return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+esc(x)+'</th>' for x in head)+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>'

    group_html,rank_html=style.category_html(s,guide,lookup,'')

    previous=v5.read(args.parent/'statistics.json')
    n,active,len_superseded=len(models),len(mids),len(s['superseded_model_ids'])
    title='December 17 hosted decision models'
    intro=(f'{len(audits)} native configurations completed all {v5.N:,} frozen text inputs. '
           'Operational accuracy scores the typed choice from the first attempt, when valid. Probability normalization and argmax '
           'agreement are reported separately. Raw output accounting and observed generated text are distinct measures.')
    if 'raven1_trajectory_free' not in audits:
        intro+=' The free Raven trajectory run was still collecting at publication.'
    nav='https://etsabary.github.io/system-1-decision-benchmark/v5/report.html#dec17-native'
    downloads=[
        (v5.AUDITS,'Native configuration and usage audits'),(v5.USAGE,'Item-level usage, status and source hashes'),
        (v5.SOURCES,'Catalogue and independent audit provenance'),(v5.MATCHES,'Matched model and category outcomes'),
        ('parent_dec11_openrouter_manifest.json','Frozen preceding release manifest'),
    ]
    facts_by_id={mid:facts(mid,models,audits[mid],cost[mid],cost,matches[mid],lookup,guide,mids) for mid in audits}
    ordered=sorted(audits,key=lambda mid:(-models[mid]['correct'],mid))
    readiness='Telnyx Decision Flash and Pro each returned HTTP 403 during readiness. Both have zero scored attempts.'
    access=('Jina Decision v1 and Solon 1.0 require provider API access for hosted testing. Both have zero scored attempts.')
    access_links=[
        ('https://jina.ai/models/jina-decision-v1','Jina Decision v1'),
        ('https://www.sciforium.ai/models/solon-1-0','Sciforium Solon 1.0'),
        ('https://developers.telnyx.com/docs/inference/decision-models','Telnyx decision access'),
    ]
    access_html=' · '.join(f'<a href="{href}">{esc(label)}</a>' for href,label in access_links)
    access_md=' · '.join(f'[{label}]({href})' for href,label in access_links)
    new_html=(f'<section id="dec17-native"><h2>{esc(title)}</h2><p>{esc(intro)}</p>'+''.join(
        f'<h3>{style.model_name(mid,models)}</h3>'+''.join(f'<p>{esc(text)}</p>' for text in facts_by_id[mid])
        for mid in ordered
    )+f'<h3>Readiness checks</h3><p>{esc(readiness)} {esc(access)} {access_html}</p><p>'
      +' · '.join(f'<a href="{href}">{esc(label)}</a>' for href,label in downloads)+'</p></section>')
    new_md=(f'## {title}\n\n{intro}\n\n'+''.join(
        f'### {models[mid]["label"]}\n\n'+'\n\n'.join(facts_by_id[mid])+'\n\n' for mid in ordered
    )+f'### Readiness checks\n\n{readiness} {access} {access_md}\n\n'
      +' · '.join(f'[{label}]({href})' for href,label in downloads)+'\n\n')

    report=(args.parent/'report.html').read_text()
    report=replace_once(report,'with two new reasoning-disabled LLM references from OpenRouter.',
                        f'with {len(audits)} newly measured hosted native configurations.')
    report=replace_once(report,'<nav><a href="#openrouter-references">',
                        '<nav><a href="#dec17-native">December 17 hosted models</a><a href="#openrouter-references">')
    marker='<section id="openrouter-references">'
    report=replace_once(report,marker,new_html+marker)
    historical=section(report,'openrouter-references')
    report=replace_once(report,historical,historical.replace('</h2>','</h2><p>Ranks in this section describe the December 11 release.</p>',1))
    overview=section(report,'overview')
    table_html=('<div class="comparison-table">'+table(
        ['Configuration','Correct / tested · possible range','Median','p95','Selected-record known USD','USD / 1,000','Usable'],
        overall
    )+'</div><div class="mobile-cards">'+''.join(mobile_cards)+'</div>'
      '<details><summary>Additional accuracy and coverage measures</summary>'+table(
        ['Configuration','Equal-category accuracy','Accuracy among usable','Usable'],more_rows
    )+'</details>')
    report=replace_once(report,overview,replace_inner(overview,'<div class="comparison-table">',
                                                     '<h3>Response time</h3>',table_html))
    categories=section(report,'categories')
    report=replace_once(report,categories,replace_inner(categories,'<h3 id="group-rules">','</section>',group_html))
    ranks=section(report,'rankings')
    report=replace_once(report,ranks,replace_inner(ranks,'<details class="category"','</section>',rank_html))
    costs=section(report,'cost')
    costs_new=replace_inner(costs,'<div class="scroll"><table>','</section>',
                            table(['Configuration','USD / 1,000','Selected-record known USD','Evidence'],costrows))
    costs_new=replace_once(costs_new,
        'The prior 54 configurations preserve their historical cost records. The two new references use OpenRouter usage charges in USD.',
        'The prior 56 configurations preserve their historical costs. The new configurations distinguish reported charges, captured tariff estimates and missing telemetry.')
    report=replace_once(report,costs,costs_new)
    method=section(report,'method')
    method_rows=[]
    for mid in sorted(models,key=lambda mid:(-models[mid]['correct'],mid)):
        m=models[mid]
        dates=', '.join(f'{day}: {count}' for day,count in sorted(m['collection_dates_toronto'].items()))
        method_rows.append('<tr><td>'+style.model_name(mid,models)+'</td><td>'+esc(m['configuration'])+'</td><td>'
                           +esc(dates)+'</td><td>'+esc(m['identity_limit'])+' '+esc(m['new_collection_limit'])+'</td></tr>')
    updated=replace_inner(method,'<tbody>','</tbody>','<tbody>'+''.join(method_rows))
    updated=replace_once(updated,
        'All 54 preceding configurations retain their recorded answers. Both OpenRouter references use the frozen v5 bank.',
        'All 56 preceding configurations retain their recorded answers. The December 17 native runs use the frozen v5 bank.')
    updated=replace_once(updated,
        'All 56 complete configurations are retained in the downloads; the active graph has 38 configurations after the threshold and explicit version-selection decision, with 11 superseded reference(s).',
        f'The downloads include {n} complete configurations. The active graph includes {active} after applying the threshold and version choices. The archive has {len_superseded} superseded configurations.')
    report=replace_once(report,method,updated)

    readme=(args.parent/'README_V5.md').read_text()
    readme=replace_once(readme,'All 54 preceding configurations retain their recorded answers. Both OpenRouter references use the frozen v5 bank.',
                        'All 56 preceding configurations retain their recorded answers. The December 17 native runs use the frozen v5 bank.')
    readme=replace_once(readme,
        'All 56 complete configurations are retained and 38 configurations appear in the active graph after the threshold and explicit version-selection decision, with 11 superseded reference(s).',
        f'The downloads include {n} complete configurations. The active graph includes {active} after applying the threshold and version choices. The archive has {len_superseded} superseded configurations.')
    readme=replace_once(readme,'[HY4 Flash and Qwen 4 Max]',f'[{title}]({nav}) · [HY4 Flash and Qwen 4 Max]')
    readme=replace_once(readme,'All 54 preceding configurations retain the same selected records.',
                        'All 56 preceding configurations retain the same selected records.')
    marker='## HY4 Flash and Qwen 4 Max with reasoning disabled'
    head=excerpt(readme,'| Configuration | Correct / 1,456','\n\n'+marker).splitlines()[:2]
    for mid in mids:
        m=models[mid]
        value,basis=cv(mid)
        mark=cost_mark(mid)
        head.append(f'| {m["label"]} | {m["correct"]}/1,456 | {m["accuracy"]:.2%} | '
                    f'{speed_mark(m["median_ms"])} {m["median_ms"]:,.0f} ms | '
                    f'{speed_mark(m["p95_ms"])} {m["p95_ms"]:,.0f} ms | '
                    f'{mark} {total_cost(mid)} | {mark} {value} | {m["valid"]}/1,456 | {basis} |')
    readme=replace_inner(readme,'| Configuration | Correct / 1,456','\n\n'+marker,'\n'.join(head))
    readme=replace_once(readme,marker+'\n\n',new_md+marker+'\n\nRanks in this section describe the December 11 release.\n\n')

    labels=[previous['models'][mid]['label'] for mid in (
        'pplx_decider13_native_20261112','heygen_decision1_turbo_openrouter_20261112',
        'heygen_decision1_openrouter_20261112','pplx_decider_flash13_native_20261112'
    )]
    ids=tuple(next(mid for mid,m in models.items() if m['label']==label) for label in labels)
    positions=[f'{mids.index(mid)+1}/{active} for {models[mid]["label"]}' for mid in ids]
    new_rank_sentence='Current ranks are '+', '.join(positions[:-1])+', and '+positions[-1]+'.'
    old_rank,=re.findall(r'^Current ranks are [^\n]+$',readme,re.M)
    readme=replace_once(readme,old_rank,new_rank_sentence)
    refresh=section(report,'hosted-refresh')
    report=replace_once(report,refresh,replace_once(refresh,esc(old_rank),esc(new_rank_sentence)))

    old_below=section(report,'below-cutoff')
    my_below=excerpt(readme,'## Below the 45% cutoff','## Superseded versions')
    old_ids=previous['below_cutoff']
    by_html=dict(zip(old_ids,re.findall(r'<li>.*?</li>',old_below),strict=True))
    by_md=dict(zip(old_ids,re.findall(r'^- \*\*.*$',my_below,re.M),strict=True))
    for mid in s['below_cutoff']:
        if mid not in by_html:
            m=models[mid]
            by_html[mid]=(f'<li>{esc(m["label"])}: <strong>v5 {m["correct"]}/1,456 ({m["accuracy"]:.2%})</strong>'
                          f'. Coverage {m["coverage"]:.2%}.</li>')
            by_md[mid]=f'- **{m["label"]}: v5 {m["correct"]}/1,456 ({m["accuracy"]:.2%})**. Coverage {m["coverage"]:.2%}.'
    new_below='<ul>'+''.join(by_html[mid] for mid in s['below_cutoff'])
    report=replace_once(report,old_below,replace_inner(old_below,'<ul>','</ul>',new_below))
    updated_md=my_below.split(by_md[old_ids[0]])[0]+'\n'.join(by_md[mid] for mid in s['below_cutoff'])+'\n\n'
    readme=replace_once(readme,my_below,updated_md)

    old_sup=section(report,'superseded')
    sup_md=excerpt(readme,'## Superseded versions','## Historical v4 exploratory screens')
    old_sup_ids=set(previous['superseded_model_ids'])
    added=[]
    for mid in ordered:
        spec=v5.BY_ID[mid]
        if spec.replaces and spec.reference not in old_sup_ids:
            m=models[spec.reference]
            added.append(f'{m["label"]} scored {m["correct"]:,}/1,456 ({m["accuracy"]:.2%}). '
                         f'The active version choice is {models[mid]["label"]}.')
    report=replace_once(report,old_sup,old_sup.replace('</ul>',''.join(f'<li>{esc(x)}</li>' for x in added)+'</ul>'))
    readme=replace_once(readme,sup_md,sup_md.rstrip()+'\n'+''.join(f'- {x}\n' for x in added)+'\n')

    rank_note='Ranks in this section refer to the preceding 37-model comparison.'
    dated_note='Ranks in this section describe the December 11 T-Decision presentation, with 37 qualifying configurations.'
    assert report.count(rank_note)==readme.count(rank_note)==4
    report=replace_once(report.replace(rank_note,dated_note),'and now ranks 33rd','and ranked 33rd')
    readme=replace_once(readme.replace(rank_note,dated_note),'and now ranks 33rd','and ranked 33rd')

    old_validator='python3 scripts/validate_system1_v5_hy4_qwen4_2026_12_11.py'
    new_validator=f'python3 scripts/{v5.CODE[2]} results/releases/{v5.RELEASE} results/releases/{v5.PARENT}'
    command,=re.findall(r'^'+re.escape(old_validator)+r' [^\n]+$',readme,re.M)
    readme=replace_once(readme,command,new_validator)
    selection=(args.parent/'V5_SELECTION_NOTES.md').read_text()
    selection=replace_once(selection,'has 56 complete configurations and 38 active graph models.',
                           f'has {n} complete configurations and {active} active graph models.')
    selection=replace_once(selection,'adds the two audited OpenRouter reasoning-disabled LLM references.',
                           'adds audited December 17 hosted native configurations.')
    assert ' · 2×RTX 2060' not in readme and ' · 2×RTX 2060' not in report
    (OUT/'report.html').write_text(report)
    (OUT/'README_V5.md').write_text(readme)
    (OUT/'V5_SELECTION_NOTES.md').write_text(selection)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('parent','output','evidence','approval','review','repo'):
        cli.add_argument(f'--{name}',type=Path,required=True)
    args=cli.parse_args()
    for name,value in vars(args).items():
        setattr(args,name,value.resolve())
    sources,records=load_evidence(args)
    result=assemble(args,sources,records)
    present(args,*result[:5])
    seal(args,result,sources)
    print(f'Frozen {len(result[0]["models"])} complete configurations and {len(result[0]["ranked_model_ids"])} qualifying configurations.')


if __name__=='__main__':
    main()
