"""Render the REAX 1.5 successor using the System 1 v5 display conventions."""
import json
import re
import textwrap
from decimal import Decimal
from html import escape

import publish_system1_v2_presentation as style
from publish_system1_v5_hy4_qwen4_2026_12_11 import named_roles, section
from publish_system1_v5_llm_priced_2026_12_19 import KEY_WORDS, OLD_KEY_WORDS

MID = "reax_1_5"
OLD_GRAPH_NOTE = "Its accuracy qualifies it for the graph; the ensemble’s resource trade-off remains visible."
ARCHIVE_NOTE = "Its accuracy qualified it for the December 19 graph. REAX 1.5 supersedes it in the active comparison."
COLORS = {**style.ROLE_COLORS, "Local distributed": "#b2364b"}
GROUPS = [*style.GROUPS, ("numerical", "IQ sequences and admissions-style mathematics", ["F32", "F33"])]
NOTE = (
    "REAX 1.5 led the specialized decision models with 1,111/1,456 correct (76.30%). "
    "GPT-6.1 Terra remains first overall. REAX 1.5 answered 34 more questions correctly than REAX 1.3 "
    "and 41 more than Fastino GLiDE 27B. Its median/p95 response times were 794.78/1,096.72 ms. "
    "The API reported EUR 0.021433644 across all 1,456 primaries, including 198 zero-charge primaries. "
    "REAX 1.3 reported EUR 1.0204992. Its hosted route was retired."
)
TRADEOFF = (
    "The largest gain over Fastino was in quantitative reasoning (147/200 vs. 94/200), "
    "followed by sequential procedures (27/47 vs. 17/47). Fastino led truth-teller consistency "
    "(64/69 vs. 57/69) and had a lower median response time (209.73 ms). "
    "The quantitative sample was selected around errors by earlier models, which limits generalization."
)


def cost_label(cost, total=False):
    if cost["local_unmeasured_count"]:
        return "Unmetered local"
    amount = cost["known_subtotal_usd" if total else "known_usd_per_1000"]
    if amount is None:
        return "Unknown"
    suffix = " + ?" if cost["unknown_count"] else ""
    if Decimal(amount) == 0 and cost["free_access_tariff_count"]:
        return "Free access" + suffix
    return "$" + f"{Decimal(amount):.5f}" + (" FX est." if cost.get("fx_estimate_count") else "") + suffix


def render_figures(out, stats, costs, guide, lookup, version):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch, Rectangle
    import numpy as np

    models, ids = stats["models"], stats["ranked_model_ids"]
    labels = [models[mid]["label"] for mid in ids]
    colors = [COLORS[models[mid]["role"]] for mid in ids]
    y = np.arange(len(ids))
    roles = named_roles()
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "svg.hashsalt": version})
    description = {"model_ids": ids, "minimum_overall_accuracy": .45,
                   "inclusion_threshold": stats["inclusion_threshold"], "version": version}

    def save(fig, name):
        marks = [Patch(facecolor=COLORS[role], edgecolor=COLORS[role]) for role, _ in roles]
        key = fig.legend(marks, [label for _, label in roles], loc="lower left",
                         bbox_to_anchor=(.025, 1.006), ncol=4, fontsize=10,
                         handlelength=1.1, frameon=False, labelcolor=[COLORS[role] for role, _ in roles])
        key.set_gid("model-deployment-key")
        for fmt in ("png", "svg"):
            options = {"Date": None} if fmt == "svg" else {}
            fig.savefig(out / f"{name}.{fmt}", dpi=150, bbox_inches="tight",
                        metadata={**options, "Description": json.dumps(description)})
        plt.close(fig)
        svg = out / f"{name}.svg"
        svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines()) + "\n")

    def labels_for(axis):
        for label, color in zip(axis.get_yticklabels(), colors):
            label.set(color=color, fontweight="bold")

    def chart(ax, kind, labels_visible=True):
        ax.set_yticks(y, labels if labels_visible else [], fontsize=11)
        if labels_visible:
            labels_for(ax)
        ax.set_ylim(len(ids) - .45, -.55)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="x", alpha=.18)
        ax.set_axisbelow(True)
        if kind == "accuracy":
            values = [models[mid]["accuracy"] * 100 for mid in ids]
            ax.barh(y, values, color=colors, height=.62)
            for iy, value in enumerate(values):
                ax.text(value + 1, iy, f"{value:.2f}%", va="center")
            ax.set(xlim=(0, 107), xlabel="Operational accuracy (%)")
        elif kind == "latency":
            ax.set_xscale("log")
            for iy, mid in enumerate(ids):
                median, tail = (models[mid][key] for key in ("median_ms", "p95_ms"))
                ax.plot([median, tail], [iy, iy], color="#7b8e98", lw=1.3)
                for value, marker in ((median, "o"), (tail, "D")):
                    ax.scatter(value, iy, marker=marker, s=54, zorder=3,
                               c=style.BANDS[style.speed_band(value)], edgecolor="#263d48", linewidth=.7)
                ax.annotate(f"{median:,.0f} / {tail:,.0f}", (1.02, iy), xycoords=ax.get_yaxis_transform(),
                            va="center", fontsize=9)
            ax.set_xlabel("Milliseconds · ● median / ◆ p95")
        else:
            ax.set_xscale("log")
            ax.set(xlim=(.001, 40), xlabel="USD per 1,000 · ● reported / ◆ estimated")
            for iy, mid in enumerate(ids):
                cost = costs[mid]
                value = cost["known_usd_per_1000"]
                label = cost_label(cost)
                if value is None or Decimal(value) == 0:
                    ax.text(.02, iy, label, transform=ax.get_yaxis_transform(), va="center", fontsize=9)
                else:
                    amount = float(value)
                    estimate = cost["tariff_estimate_count"] or cost.get("fx_estimate_count")
                    ax.scatter(amount, iy, marker="D" if estimate else "o", s=56,
                               c=style.BANDS[style.cost_band(amount)], edgecolor="#263d48", linewidth=.7)
                    ax.annotate(label, (amount, iy), xytext=(5, 0), textcoords="offset points",
                                va="center", fontsize=9)

    titles = ("Accuracy", "Response time", "Cost per 1,000 questions")
    kinds = ("accuracy", "latency", "cost")
    for kind, title in zip(kinds, titles):
        fig, axis = plt.subplots(figsize=(11.5, 22))
        chart(axis, kind)
        fig.subplots_adjust(left=.39, right=.84 if kind == "latency" else .96, top=.91, bottom=.06)
        fig.suptitle(title, x=.04, y=.97, ha="left", fontsize=22, fontweight="bold")
        fig.text(.04, .943, "System 1 provisional v5 · 1,456 questions · exact 45% cutoff", fontsize=12)
        save(fig, "comparison_" + kind)
    fig, axes = plt.subplots(1, 3, figsize=(20, 20))
    for i, (axis, kind, title) in enumerate(zip(axes, kinds, titles)):
        chart(axis, kind, labels_visible=i == 0)
        axis.set_title(title, fontweight="bold", loc="left")
    fig.subplots_adjust(left=.235, right=.96, top=.91, bottom=.07, wspace=.72)
    fig.suptitle("System 1 Decision Benchmark · provisional v5", x=.04, y=.972,
                 ha="left", fontsize=24, fontweight="bold")
    fig.text(.04, .942, "1,456 questions · 43 categories · exact 45% cutoff", fontsize=12)
    fig.text(.04, .025, "+ ? indicates unknown charges. Unmetered local costs exclude hardware and electricity.", fontsize=10)
    save(fig, "overview")

    for slug, title, fids in GROUPS:
        values = np.array([[float(lookup[mid, fid]["accuracy"]) for fid in fids] for mid in ids])
        best = values.max(axis=0)
        fig, axis = plt.subplots(figsize=(13, 23.5))
        heat = axis.imshow(values, cmap="YlGnBu", vmin=0, vmax=1, aspect="auto")
        axis.set_yticks(y, labels, fontsize=11)
        labels_for(axis)
        names = [fid + "\n" + "\n".join(textwrap.wrap(guide[fid]["display_name"], 16))
                 + f"\nn = {guide[fid]['questions']}" for fid in fids]
        axis.set_xticks(range(len(fids)), names, fontsize=10)
        axis.tick_params(top=True, labeltop=True, bottom=False, labelbottom=False, length=0, pad=8)
        axis.set_xticks(np.arange(-.5, len(fids)), minor=True)
        axis.set_yticks(np.arange(-.5, len(ids)), minor=True)
        axis.grid(which="minor", color="white")
        axis.tick_params(which="minor", bottom=False, left=False)
        for iy, mid in enumerate(ids):
            for ix, fid in enumerate(fids):
                row = lookup[mid, fid]
                _, foreground = style.accuracy_colors(values[iy, ix])
                lead = values[iy, ix] == best[ix]
                caption = f"{row['correct']}/{row['n']}{' ★' if lead else ''}\n{values[iy, ix]:.1%}"
                axis.text(ix, iy, caption, ha="center", va="center", color=foreground, fontsize=11)
                if lead:
                    axis.add_patch(Rectangle((ix - .46, iy - .45), .92, .9, fill=False,
                                             edgecolor=foreground, linewidth=1.1))
        bar = fig.colorbar(heat, ax=axis, orientation="horizontal", fraction=.025, pad=.025)
        bar.set_label("Accuracy on the fixed 0–100% scale · ★ tied leaders")
        fig.suptitle(title, x=.02, y=.993, fontsize=19, fontweight="bold", ha="left")
        fig.subplots_adjust(left=.36, right=.985, top=.875, bottom=.055)
        save(fig, "categories_" + slug)


def replace_once(text, old, new):
    assert text.count(old) == 1, (old[:90], text.count(old))
    return text.replace(old, new, 1)


def render_documents(parent, out, stats, costs, guide, lookup):
    m, cost = stats["models"][MID], costs[MID]
    label = style.model_name(MID, stats["models"])
    style.GROUPS, style.ROLE_COLORS = GROUPS, COLORS
    groups, rankings = style.category_html(stats, guide, lookup, "")
    total, per_thousand = cost_label(cost, True), cost_label(cost)
    coverage = "1456/1456 (100.00%)"
    cost_band = style.cost_band(cost["known_usd_per_1000"])
    basis = "EUR 0.021433644 API-reported across 1,456 records. USD values are ECB FX estimates."
    cost_links = '<p><a href="reax15_usage_evidence.csv.gz">REAX usage and charges</a> · <a href="reax15_audit.json">Run audit</a> · <a href="native_currency_cost_evidence.csv.gz">Native EUR and USD conversion ledger</a></p>'

    def cost_cell(value):
        return f'<td style="background:{style.BANDS[cost_band]}" class="cost" data-cost-band="{cost_band}">{value}<small>{style.BAND_NAMES[cost_band]}</small></td>'

    html = (parent / "report.html").read_text()
    html = re.sub(r' / <span style="color:#d9480f">Orange · LLM-priced decision</span>', "", html)
    html = re.sub(r'<p id="llm-priced-note">.*?</p>', "", html)
    html = re.sub(r' Orange names and bars mark REAX 1\.3 .*?</p>', "</p>", html)
    html = replace_once(html, OLD_GRAPH_NOTE, ARCHIVE_NOTE)
    html = html.replace('class="model-name" style="color:#d9480f"', 'class="model-name" style="color:#16728c"')
    old_overall, old_extra = re.findall(r'<tr data-overall-model="reax_1_3">.*?</tr>', html, re.S)
    overall = (f'<tr data-overall-model="{MID}"><td>{label}</td><td>1,111/1,456<small>76.30%</small></td>'
               + style.speed_cell(m["median_ms"]) + style.speed_cell(m["p95_ms"])
               + cost_cell(total) + cost_cell(per_thousand) + f"<td>{coverage}</td></tr>")
    more = (f'<tr data-overall-model="{MID}"><td>{label}</td><td>{m["macro_category_accuracy"]:.2%}</td>'
            f'<td>{m["accuracy"]:.2%}</td><td>{coverage}</td></tr>')
    html = replace_once(replace_once(html, old_overall, overall), old_extra, more)

    card, = re.findall(r'<article class="mobile-card" data-overall-model="reax_1_3">.*?</article>', html, re.S)
    med_band, tail_band = style.speed_band(m["median_ms"]), style.speed_band(m["p95_ms"])
    mobile = (f'<article class="mobile-card" data-overall-model="{MID}"><h3>{label}</h3><div class="mobile-grid">'
              '<div><strong>76.30%</strong><span>Accuracy · 1,111/1,456</span></div>'
              '<div><strong>1,456/1,456</strong><span>Usable responses</span></div>'
              f'<div style="background:{style.BANDS[med_band]}" data-mobile-speed-band="{med_band}"><strong>795 ms</strong><span>Median · {style.BAND_NAMES[med_band]}</span></div>'
              f'<div style="background:{style.BANDS[tail_band]}" data-mobile-speed-band="{tail_band}"><strong>1,097 ms</strong><span>p95 · {style.BAND_NAMES[tail_band]}</span></div>'
              f'<div style="background:{style.BANDS[cost_band]}" data-mobile-cost-band="{cost_band}"><strong>{total}</strong><span>Selected-record cost</span></div>'
              f'<div style="background:{style.BANDS[cost_band]}" data-mobile-cost-band="{cost_band}"><strong>{per_thousand}</strong><span>Cost per 1,000</span></div>'
              f'</div><p>{basis}</p></article>')
    html = replace_once(html, card, mobile)
    for sid, marker, body in [("categories", '<h3 id="group-rules">', groups), ("rankings", '<details class="category"', rankings)]:
        old = section(html, sid)
        html = replace_once(html, old, old.split(marker)[0] + body + "</section>")
    old_cost = section(html, "cost")
    old_reax, = re.findall(r'<tr><td><span class="model-name" style="color:#16728c">REAX 1\.3 · ensemble</span></td>.*?</tr>', old_cost, re.S)
    new_cost_row = f"<tr><td>{label}</td>{cost_cell(per_thousand)}{cost_cell(total)}<td>{basis}</td></tr>"
    html = replace_once(html, old_cost, replace_once(old_cost, old_reax, new_cost_row + old_reax))
    old_versions = section(html, "superseded")
    html = replace_once(html, old_versions, old_versions.replace("</ul>", "<li>REAX 1.3 · ensemble: 1,077/1,456 (73.97%). The provider retired the hosted route and REAX 1.5 is the active version.</li></ul>"))
    marker = '<section id="dec17-native">'
    reax_section = f'<section id="reax15"><h2>REAX 1.5 · December 23 hosted text benchmark</h2><p>{escape(NOTE)}</p><p>{escape(TRADEOFF)}</p>{cost_links}</section>'
    html = replace_once(html, marker, reax_section + marker)
    html = html.replace('<a href="#dec17-native">', '<a href="#reax15">REAX 1.5</a> · <a href="#dec17-native">', 1)
    html = html.replace("64 complete configurations", "65 complete configurations").replace("17 superseded configurations", "18 superseded configurations")
    html = html.replace("64 cost summaries", "65 cost summaries").replace("93,184", "94,640")
    (out / "report.html").write_text(html)

    md = (parent / "README_V5.md").read_text().replace(KEY_WORDS, OLD_KEY_WORDS)
    md = re.sub(r" Orange marks a hosted decision model[^\n]+", "", md)
    md = re.sub(r" Orange names and bars mark REAX 1\.3[^\n]+", "", md)
    md = replace_once(md, OLD_GRAPH_NOTE, ARCHIVE_NOTE)
    md = md.replace("64 complete configurations", "65 complete configurations").replace("17 superseded configurations", "18 superseded configurations")
    md = md.replace("93,184", "94,640")
    md = md.replace("[Raven-1 partial benchmark]", "[REAX 1.5 results](https://etsabary.github.io/system-1-decision-benchmark/v5/report.html#reax15) · [Raven-1 partial benchmark]", 1)
    table_row = f"| REAX 1.5 · EU text | 1111/1,456 | 76.30% | 🟧 795 ms | 🟥 1,097 ms | 🟨 {total} | 🟨 {per_thousand} | 1456/1,456 | {basis} |"
    old_md_row, = re.findall(r"^\| REAX 1\.3 · ensemble \|.*$", md, re.M)
    md = replace_once(md, old_md_row, table_row)
    md = md.replace("## December 17 hosted decision models", f"## REAX 1.5\n\n{NOTE}\n\n{TRADEOFF}\n\n[Audit](reax15_audit.json) · [Native EUR charges](native_currency_cost_evidence.csv.gz)\n\n## December 17 hosted decision models", 1)
    md = md.replace("## Historical v4 exploratory screens", "- **REAX 1.3 · ensemble** scored **1,077/1,456 (73.97%)**. REAX 1.5 is the active successor.\n\n## Historical v4 exploratory screens", 1)
    (out / "README_V5.md").write_text(md)
