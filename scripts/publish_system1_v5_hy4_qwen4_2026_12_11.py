"""Assemble and render both full-bank, independently audited OpenRouter LLM references."""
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

import system1_v5_hy4_qwen4_schema as v5


def load_approved(args):
    source_file=args.evidence/'hosted_sources.json'
    item_file=args.evidence/'hosted_evidence.jsonl'
    approval=v5.read(args.approval)
    assert approval['publication_approved'] is True
    assert v5.hash_values(approval,('independent_review','evidence','sources'))
    assert approval['independent_review_sha256']==v5.sha(args.review)
    assert approval['evidence_sha256']==v5.sha(item_file)
    assert approval['sources_sha256']==v5.sha(source_file)
    sources=v5.read(source_file)
    assert sources['evidence_sha256']==approval['evidence_sha256']
    v5.validate_sources(sources,args.parent)
    records=v5.grouped(v5.jsonl(item_file),'model_id')
    assert records.keys()==v5.MODELS.keys()
    return sources,records


def assemble(args):
    parent,output=args.parent,args.output
    assert parent.name==v5.PARENT and not output.exists() and not output.is_relative_to(parent)
    sources,records=load_approved(args)
    old_manifest=v5.read(parent/'manifest.json')
    parent_files=v5.inventory(parent)
    assert parent_files=={**old_manifest['files_sha256'],'manifest.json':v5.sha(parent/'manifest.json')}
    stats,costs=v5.read(parent/'statistics.json'),v5.read(parent/'cost_statistics.json')
    models=stats['models']
    assert len(models)==v5.ORIGINAL and set(models)==set(costs['models'])
    assert not set(models)&v5.MODELS.keys()
    assert stats['questions']==v5.N and stats['categories']==43
    assert stats['inclusion_threshold']['minimum_correct']==v5.CUTOFF
    assert stats['minimum_overall_accuracy']==.45 and v5.sha(parent/'questions_1456.jsonl')==v5.BANK_SHA
    questions={q['id']:q for q in v5.jsonl(parent/'questions_1456.jsonl')}
    guide=v5.read(parent/'category_guide.json')
    flags=defaultdict(dict)
    for row in v5.rows(parent/v5.FILES[2]):
        flags[row['model_id']][row['item_id']]=v5.truth(row['usable']),v5.truth(row['correct'])
    extra=[[] for _ in v5.FILES]
    audits={}
    for mid in v5.MODELS:
        model,cost,audit,tables=v5.derive(mid,records[mid],questions,guide,sources['models'][mid])
        models[mid]=model
        costs['models'][mid]=cost
        audits[mid]=audit
        flags[mid]={row['item_id']:(row['usable'],row['correct']) for row in records[mid]}
        for all_rows,model_rows in zip(extra,tables):
            all_rows.extend(model_rows)
    active,below=v5.main_order(models,stats['superseded_model_ids'])
    stats.update(version=v5.VERSION,ranked_model_ids=active,below_cutoff=below)
    costs['scope']=(f'{len(models)} complete configurations on the frozen 1,456-question bank. '
                    'New OpenRouter references use API-reported USD with missing charges identified.')
    matches=v5.compute_matches(flags,questions,guide)
    shutil.copytree(parent,output)
    proof={name:v5.append(parent,output,name,table) for name,table in zip(v5.FILES,extra)}
    usage=[row for mid in v5.MODELS for row in records[mid]]
    v5.put_table(output/v5.USAGE,v5.csv_bytes(usage,v5.USAGE_FIELDS))
    for name,value in (('statistics.json',stats),('cost_statistics.json',costs),
                       (v5.SOURCES,sources),(v5.AUDITS,audits),(v5.MATCHED,matches)):
        v5.write(output/name,value)
    for name in ('manifest.json','audit_receipt.json'):
        shutil.copyfile(parent/name,output/f'parent_local_labels_{name}')
    protected={name:dig for name,dig in parent_files.items() if name not in v5.MUTABLE}
    receipt=dict(
        status='pass',source_release=parent.name,source_manifest_sha256=v5.sha(parent/'manifest.json'),
        base_models_retained=v5.ORIGINAL,models_added=list(v5.MODELS),questions=v5.N,categories=43,
        measured_configurations=len(models),main_configurations=len(active),below_cutoff_configurations=len(below),
        superseded_configurations=len(stats['superseded_model_ids']),csv_append_proofs=proof,
        unchanged_files_sha256=protected,prior_primary_rows_and_objects_unchanged=True,
        readiness_excluded=True,no_scored_retries=True,approval_sha256=v5.sha(args.approval),
        independent_raw_review_sha256=v5.sha(args.review),source_item_evidence_sha256=sources['evidence_sha256'],
        source_metadata_sha256=v5.sha(output/v5.SOURCES),
        **{f'individual_{label}_records':len(models)*v5.N for label in ('timing','cost','correctness')},
    )
    v5.write(output/'audit_receipt.json',receipt)
    return stats,costs['models'],guide,audits,matches,receipt


def seal(args,stats,receipt):
    files=v5.inventory(args.output)
    assert all(files[name]==dig for name,dig in receipt['unchanged_files_sha256'].items())
    files.pop('manifest.json')
    old=v5.read(args.parent/'manifest.json')
    provenance={k:old[k] for k in (
        'partial_screen_models','partial_records_per_ledger','dec3_screen_models','dec3_screen_records',
        't_decision_screen_models','t_decision_screen_records',
    )}
    manifest=dict(
        version=v5.VERSION,frozen_parent_release=v5.PARENT,
        frozen_parent_manifest_sha256=v5.sha(args.parent/'manifest.json'),
        measured_models=len(stats['models']),main_models=len(stats['ranked_model_ids']),
        **{k:stats[k] for k in ('questions','categories','minimum_overall_accuracy','inclusion_threshold','superseded_model_ids')},
        **provenance,unchanged_files_sha256=receipt['unchanged_files_sha256'],
        source_files_sha256={f'scripts/{name}':v5.sha(args.repo/'scripts'/name) for name in v5.CODE},
        files_sha256=files,
    )
    v5.write(args.output/'manifest.json',manifest)


def replace_once(text, old, new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def excerpt(text, begin, end):
    offset=text.index(begin)
    return text[offset:text.index(end,offset)]


def replace_inner(text,start,finish,value):
    old=excerpt(text,start,finish)
    return replace_once(text,old,value)


def section(text,key):
    start=f'<section id="{key}">'
    return excerpt(text,start,'</section>')+'</section>'


def named_roles():
    return (
        ('Hosted native','Teal · hosted decision'),
        ('Local native','Purple · single-computer local'),
        ('Local distributed','Rose · two-computer Ethernet local'),
        ('LLM reference','Gold · reasoning-off LLM'),
    )


def fact_text(mid, stats, costs, audit, comparisons, lookup, guide):
    models=stats['models']
    m=models[mid]
    cost=costs[mid]
    ranked=stats['ranked_model_ids']
    placement=(f'Rank {ranked.index(mid)+1} of {len(ranked)} among qualifying configurations.'
               if mid in ranked else 'Below the 45% main comparison threshold.')
    known=cost['known_subtotal_usd']
    charge=(f'OpenRouter reported ${known} USD for {cost["reported_count"]:,} requests.'
            if known is not None else 'OpenRouter reported no USD costs.')
    if cost['unknown_count']:
        charge+=f' Charges are unknown for {cost["unknown_count"]:,} requests.'
    spec=v5.MODELS[mid]
    precision='FP8' if spec.precision=='fp8' else 'precision undisclosed'
    invalid=audit['statuses'].get('invalid_output',0)
    http=audit['statuses'].get('http_failure',0)
    transport=audit['statuses'].get('transport_failure',0)
    config=(f'OpenRouter Chat Completions routed {spec.alias} through {spec.tag} '
            f'with catalogue endpoint {spec.endpoint} and {precision}. '
            f'{audit["explicit_zero_reasoning"]:,}/{v5.N:,} first attempts reported zero reasoning tokens with '
            f'no reasoning text. {audit["nonzero_output_counter_responses"]:,} recorded nonzero answer output tokens. '
            f'Unusable attempts include {invalid} invalid outputs, {http} HTTP/API failures and {transport} transport failures.')
    reasons=audit['invalid_finish_reasons']
    if reasons.get('length'):
        config+=f' {reasons["length"]} invalid replies had a length finish at the shared 16-token cap.'
    if reasons.get('stop'):
        assert mid=='hy4_flash_or' and reasons['stop']==1
        config+=' One HY4 Flash reply finished normally and returned an option ID outside the allowed set.'
    overview=(f'{m["correct"]:,}/{v5.N:,} correct ({m["accuracy"]:.2%}), {m["valid"]:,} usable. '
              f'Median {m["median_ms"]:.2f} ms, p95 {m["p95_ms"]:.2f} ms. {placement} {charge}')
    sizeable=[lookup[mid,fid] for fid in guide if guide[fid]['questions']>=20]
    ordered=sorted(sizeable,key=lambda r:(float(r['accuracy']),r['family_id']))
    def category_label(r):
        return f'{r["family"]} ({r["correct"]}/{r["n"]})'
    weak=', '.join(map(category_label,ordered[:2]))
    strong=', '.join(map(category_label,ordered[-2:][::-1]))
    categories=(f'Among categories with at least 20 questions, its highest scores were {strong}. '
                f'Its lowest were {weak}. Category scores describe this bank and its selection history.')
    who='reference_terra61'
    pair=comparisons[mid]['all_measured_pairs'][who]
    terra=models[who]
    terra_cost=costs[who]
    matched=(f'Against GPT-6.1 Terra on the same inputs, it got {pair["new_only_correct"]} right that Terra missed '
             f'and missed {pair["reference_only_correct"]} that Terra got right. '
             f'Terra answered {terra["correct"]:,}/{v5.N:,} correctly at {terra["median_ms"]:.2f} ms median '
             f'and {terra["p95_ms"]:.2f} ms p95. Terra’s known charge subtotal was '
             f'US${terra_cost["known_subtotal_usd"]} with {terra_cost["unknown_count"]} unreported charges. '
             'The routing, collection dates, and model configurations differ.')
    closest=min((other for other in v5.COMPARED if other!=who),
                key=lambda other:abs(models[other]['correct']-m['correct']))
    other=models[closest]
    peer=comparisons[mid]['all_measured_pairs'][closest]
    matched+=(f' Its closest score among the selected DeepSeek, T-Decision and Drex comparisons was '
              f'{other["label"]} at {other["correct"]:,}/{v5.N:,} correct and a {other["median_ms"]:.2f} ms median. '
              f'Their paired outcome included {peer["new_only_correct"]} correct only here and '
              f'{peer["reference_only_correct"]} correct only for {other["label"]}.')
    other_cost=costs[closest]
    if other_cost['local_unmeasured_count']:
        matched+=' That local run’s hardware and electricity costs are unmetered.'
    elif other_cost['known_subtotal_usd'] is not None:
        matched+=(f' Its known USD subtotal was ${other_cost["known_subtotal_usd"]}, '
                  f'with {other_cost["unknown_count"]} unknown charges.')
    return overview,config,categories,matched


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


    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'svg.hashsalt':'system1-v5-hy4-qwen4-2026-12-11'})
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
    old_stats=v5.read(args.parent/'statistics.json')
    old_active=old_stats['ranked_model_ids']
    assert old_active==[mid for mid in mids if mid in old_active]
    facts={mid:fact_text(mid,s,cost,audits[mid],matches,lookup,guide) for mid in v5.MODELS}
    refs=tuple(v5.MODELS)
    left,right=refs
    pair=matches[left]['all_measured_pairs'][right]
    pair_text=(f'On the same {v5.N:,} inputs, {models[left]["label"]} had {pair["new_only_correct"]} unique correct '
               f'and {models[right]["label"]} had {pair["reference_only_correct"]}. '
               f'Both got {pair["both_correct"]} correct and {pair["commonly_usable"]:,} responses were usable from both.')
    intro=('Two ordinary chat LLM references tested with reasoning disabled. Each received the same fixed '
           '1,456 prompts as the earlier Terra test with the 16-token cap, a pinned OpenRouter provider, and no fallback. '
           'Catalogue entries declare the dated endpoints.')
    if all(audits[mid]['returned_model_counts']=={v5.MODELS[mid].alias:v5.N} for mid in refs):
        intro+=' Every response returned its undated model alias.'
    intro+=' The records verify routing and reported behavior. The served weights lack independent verification.'
    intro+=' The Qwen 4 Max result covers OpenRouter chat. QwenCloud’s native decision-model is a separate service outside this evaluation.'
    links=[
        (v5.AUDITS,'Run audit and configuration'),
        (v5.SOURCES,'Source and catalogue hashes'),
        (v5.USAGE,'Item-level usage and reported charges'),
        (v5.MATCHED,'Matched comparisons across models and categories'),
        ('display_names.json','Display names keyed by configuration'),
        ('parent_local_labels_manifest.json','Frozen previous presentation manifest'),
    ]
    navlink='https://etsabary.github.io/system-1-decision-benchmark/v5/report.html#openrouter-references'
    html_links=' · '.join(f'<a href="{name}">{esc(label)}</a>' for name,label in links)
    md_links=' · '.join(f'[{label}]({name})' for name,label in links)
    additions=''.join(
        f'<h3>{style.model_name(mid,models)}</h3>'+''.join(f'<p>{esc(line)}</p>' for line in facts[mid])
        for mid in refs
    )
    html_section=(f'<section id="openrouter-references"><h2>{esc(v5.LABEL_TITLE)}</h2>'
                  f'<p>{esc(intro)}</p>{additions}<p>{esc(pair_text)}</p><p>{html_links}</p></section>')
    md_section=(f'## {v5.LABEL_TITLE}\n\n{intro}\n\n'
                +''.join(f'### {models[mid]["label"]}\n\n'+'\n\n'.join(facts[mid])+'\n\n' for mid in refs)
                +f'{pair_text}\n\n{md_links}\n\n')

    report=(args.parent/'report.html').read_text()
    report=replace_once(report,'with new T-Decision-1 results on the frozen bank.',
                        'with two new reasoning-disabled LLM references from OpenRouter.')
    report=replace_once(report,'<nav><a href="#t-decision-update">',
                        '<nav><a href="#openrouter-references">HY4 Flash and Qwen 4 Max</a><a href="#t-decision-update">')
    marker='<section id="t-decision-update">'
    report=replace_once(report,marker,html_section+marker)
    overview=section(report,'overview')
    active_tables=(
        '<div class="comparison-table">'+table(
            ['Configuration','Correct / tested · possible range','Median','p95',
             'Selected-record known USD','USD / 1,000','Usable'],overall
        )+'</div><div class="mobile-cards">'+''.join(mobile_cards)+'</div>'
        '<details><summary>Additional accuracy and coverage measures</summary>'+table(
            ['Configuration','Equal-category accuracy','Accuracy among usable','Usable'],more_rows
        )+'</details>'
    )
    report=replace_once(report,overview,replace_inner(overview,'<div class="comparison-table">',
                                                     '<h3>Response time</h3>',active_tables))
    categories=section(report,'categories')
    report=replace_once(report,categories,replace_inner(categories,'<h3 id="group-rules">','</section>',group_html))
    ranks=section(report,'rankings')
    report=replace_once(report,ranks,replace_inner(ranks,'<details class="category"','</section>',rank_html))
    costs=section(report,'cost')
    costs_new=replace_inner(costs,'<div class="scroll"><table>','</section>',
                            table(['Configuration','USD / 1,000','Selected-record known USD','Evidence'],costrows))
    costs_new=replace_once(costs_new,'The prior 53 configurations preserve their historical cost records.',
                           'The prior 54 configurations preserve their historical cost records. '
                           'The two new references use OpenRouter usage charges in USD.')
    report=replace_once(report,costs,costs_new)

    method=section(report,'method')
    method_rows=[]
    for mid in sorted(models,key=lambda mid:(-models[mid]['correct'],mid)):
        m=models[mid]
        dates=', '.join(f'{day}: {count}' for day,count in sorted(m['collection_dates_toronto'].items()))
        method_rows.append('<tr><td>'+style.model_name(mid,models)+'</td><td>'+esc(m['configuration'])+'</td><td>'
                           +esc(dates)+'</td><td>'+esc(m['identity_limit'])+' '+esc(m['new_collection_limit'])+'</td></tr>')
    updated=replace_inner(method,'<tbody>','</tbody>','<tbody>'+''.join(method_rows))
    updated=replace_once(updated,'All 53 preceding complete configurations retain their recorded answers. The T-Decision-1 measurements use the frozen v5 bank.',
                          'All 54 preceding configurations retain their recorded answers. Both OpenRouter references use the frozen v5 bank.')
    updated=replace_once(updated,'All 54 complete configurations are retained in the downloads; the active graph has 37 configurations',
                          f'All {len(models)} complete configurations are retained in the downloads; the active graph has {len(mids)} configurations')
    report=replace_once(report,method,updated)
    rank_text=v5.hosted_refresh_rank_text(s)
    refresh=section(report,'hosted-refresh')
    old_rank,=re.findall(r'<p>Current active ranks: [^<]+</p>',refresh)
    report=replace_once(report,refresh,replace_once(refresh,old_rank,f'<p>{esc(rank_text)}</p>'))

    readme=(args.parent/'README_V5.md').read_text()
    readme=replace_once(readme,'All 53 preceding complete configurations retain their recorded answers. The T-Decision-1 measurements use the frozen v5 bank.',
                          'All 54 preceding configurations retain their recorded answers. Both OpenRouter references use the frozen v5 bank.')
    readme=replace_once(readme,'All 53 preceding complete configurations are preserved alongside T-Decision-1 9B; 37 configurations appear in the active graph',
                          f'All {len(models)} complete configurations are retained and {len(mids)} configurations appear in the active graph')
    readme=replace_once(readme,'[T-Decision-1 results]',f'[HY4 Flash and Qwen 4 Max]({navlink}) · [T-Decision-1 results]')
    readme=replace_once(readme,'All 53 preceding configurations retain the same selected records.',
                          'All 54 preceding configurations retain the same selected records.')
    old_rank,=re.findall(r'^Current active ranks: [^\n]+$',readme,re.M)
    readme=replace_once(readme,old_rank,rank_text)
    marker='## T-Decision-1 on ASUS Ethernet'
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
    readme=replace_once(readme,marker,md_section+marker)

    # Historical descriptions of these four local/native results carry their original ranks.
    historical=(
        ('t-decision-update','## T-Decision-1 on ASUS Ethernet'),
        ('gemini-update','## Gemini Decision 1: native hosted decisions'),
        ('d3-flash-update','## D3 Flash 9B: a local comparison'),
        ('singvl-update','## SingVL: two-computer local inference'),
    )
    for key,heading in historical:
        old=section(report,key)
        close_h2='</h2>'
        note=f'Ranks in this section refer to the preceding {len(old_active)}-model comparison.'
        report=replace_once(report,old,old.replace(close_h2,close_h2+f'<p>{note}</p>',1))
        readme=replace_once(readme,heading+'\n\n',heading+'\n\n'+note+'\n\n')

    pending=[mid for mid in s['below_cutoff'] if mid in v5.MODELS]
    if pending:
        old=section(report,'below-cutoff')
        prior_items=old_stats['below_cutoff']
        prior_html=dict(zip(prior_items,re.findall(r'<li>.*?</li>',old),strict=True))
        below=excerpt(readme,'## Below the 45% cutoff','## Superseded versions')
        prior_md=dict(zip(prior_items,re.findall(r'^- \*\*.*$',below,re.M),strict=True))
        for mid in pending:
            m=models[mid]
            prior_html[mid]=(f'<li>{esc(m["label"])}: <strong>v5 {m["correct"]}/1,456 '
                             f'({m["accuracy"]:.2%})</strong>; coverage {m["coverage"]:.2%}.</li>')
            prior_md[mid]=(f'- **{m["label"]}: v5 {m["correct"]}/1,456 ({m["accuracy"]:.2%})**. '
                           f'Coverage {m["coverage"]:.2%}.')
        new_html='<ul>'+''.join(prior_html[mid] for mid in s['below_cutoff'])
        revised=replace_inner(old,'<ul>','</ul>',new_html)
        revised=replace_once(revised,'were rescored on','were evaluated on')
        report=replace_once(report,old,revised)
        new_md=below.split(prior_md[prior_items[0]])[0]
        new_md+='\n'.join(prior_md[mid] for mid in s['below_cutoff'])+'\n\n'
        readme=replace_once(readme,below,new_md)

    selection=(args.parent/'V5_SELECTION_NOTES.md').read_text()
    selection=replace_once(selection,
        'has 54 complete configurations and 37 active graph models.',
        f'has {len(models)} complete configurations and {len(mids)} active graph models.')
    selection=replace_once(selection,'adds audited T-Decision-1 text results.',
                          'adds the two audited OpenRouter reasoning-disabled LLM references.')
    validation='python3 scripts/validate_system1_v5_t_decision_2026_12_11.py'
    original=f'{validation} results/releases/system1_v5_t_decision_2026-12-11 results/releases/system1_v5_snap13_drex12_2026-12-11'
    new=f'python3 scripts/{v5.CODE[2]} results/releases/{v5.RELEASE} results/releases/{v5.PARENT}'
    readme=replace_once(readme,original+' --mirror docs/v5',new)
    assert ' · 2×RTX 2060' not in report and ' · 2×RTX 2060' not in readme
    (OUT/'V5_SELECTION_NOTES.md').write_text(selection)
    (OUT/'report.html').write_text(report)
    (OUT/'README_V5.md').write_text(readme)


def cli():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('parent','output','evidence','approval','review','repo'):
        parser.add_argument(f'--{name}',type=Path,required=True)
    args=parser.parse_args()
    for name,value in vars(args).items():
        setattr(args,name,value.resolve())
    stats,costs,guide,audits,matches,receipt=assemble(args)
    present(args,stats,costs,guide,audits,matches)
    seal(args,stats,receipt)
    print(f'Frozen {len(stats["models"])} complete configurations and {len(stats["ranked_model_ids"])} qualifying configurations.')


if __name__=='__main__':
    cli()
