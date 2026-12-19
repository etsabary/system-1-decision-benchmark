"""Show hosted decision models that cost like LLMs in orange. Presentation only; no inference.

Rule (recomputed from the sealed cost statistics, never typed in): a decision model is LLM-priced when its known
cost per 1,000 questions is at or above that of the cheapest active reasoning-off LLM reference. Measurements,
scores, timings, costs and rankings are byte-identical to the parent release.
"""
import argparse
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from shutil import copytree
import subprocess

from publish_system1_v5_local_labels_2026_12_11 import png_size

PARENT = 'system1_v5_raven_partial_2026-12-17'
PARENT_MANIFEST = 'ab2a1862172d7a35d0dc6bd91bd6800a872578706db0c0e7f8f03f406e324d74'
PARENT_COMMIT = '8b30f32bd3398dd608c4f7259243139b647f646c'
RELEASE = 'system1_v5_llm_priced_2026-12-19'
VERSION = 'v5-provisional-llm-priced-decision-colors'
TEAL, ORANGE = '#16728c', '#d9480f'
ORANGE_LABEL = 'Orange · LLM-priced decision'
KEY_EXTRA = 17          # points added above each figure for a second legend row
FIRST_ROW = (('#16728c', 'Teal · hosted decision'), ('#7c3aed', 'Purple · single-computer local'),
             ('#b2364b', 'Rose · two-computer Ethernet local'))
SECOND_ROW = (('#806100', 'Gold · reasoning-off LLM'), (ORANGE, ORANGE_LABEL))
KEY_WORDS = ('Teal for hosted decisions, purple for single-computer local, rose for two-computer Ethernet local, '
             'gold for reasoning-off LLM references, and orange for hosted decision models priced like LLMs.')
OLD_KEY_WORDS = ('Teal for hosted decisions, purple for single-computer local, rose for two-computer Ethernet local, '
                 'and gold for reasoning-off LLM references.')
DOCS = ('report.html', 'README_V5.md')
SECTION_ANCHOR = 'Its accuracy qualifies it for the graph; the ensemble’s resource trade-off remains visible.'
EXTRA_FILE = 'llm_priced_decision_models.json'
SCRIPTS = ('scripts/publish_system1_v5_llm_priced_2026_12_19.py',
           'scripts/validate_system1_v5_llm_priced_2026_12_19.py')
VIEWPORT = re.compile(r'width="([0-9.]+)pt" height="([0-9.]+)pt" viewBox="0 0 \1 \2"')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def inventory(directory):
    return {p.relative_to(directory).as_posix(): digest(p)
            for p in sorted(directory.rglob('*')) if p.is_file()}


def json_write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n')


def floor_short(label):
    return label.split(' · ')[0]


def evaluate_rule(statistics, cost):
    """Return the cost floor, its reference model and every active decision model's cost, from sealed data."""
    models = statistics['models']
    active = statistics['ranked_model_ids']
    known = lambda mid: (None if cost[mid]['local_unmeasured_count'] or cost[mid]['known_usd_per_1000'] is None
                         else Decimal(cost[mid]['known_usd_per_1000']))
    references = {mid: known(mid) for mid in active if models[mid]['role'] == 'LLM reference' and known(mid) is not None}
    floor_id = min(references, key=references.get)
    floor = references[floor_id]
    decisions = [{'model_id': mid, 'label': models[mid]['label'], 'known_usd_per_1000': str(known(mid)),
                  'llm_priced': known(mid) >= floor}
                 for mid in active if models[mid]['role'] != 'LLM reference' and known(mid) is not None]
    decisions.sort(key=lambda r: -Decimal(r['known_usd_per_1000']))
    priced = [r['model_id'] for r in decisions if r['llm_priced']]
    return floor_id, floor, decisions, priced, {m: str(v) for m, v in sorted(references.items(), key=lambda kv: kv[1])}


def balanced_group(text, start):
    """Return the end index of the <g ...> element that begins at ``start``."""
    depth, pos = 0, start
    for tag in re.finditer(r'<(/?)g\b[^>]*?(/?)>', text[start:]):
        if tag[2]:
            continue
        depth += -1 if tag[1] else 1
        pos = start + tag.end()
        if depth == 0:
            return pos
    raise ValueError('unbalanced group')


def glyph_path(text, x, baseline, size=10):
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    outline = TextPath((0, 0), text, size=size, prop=FontProperties(family='DejaVu Sans'))
    points, codes, steps, i = outline.vertices, outline.codes, [], 0
    point = lambda k: f'{x + points[k][0]:.3f} {baseline - points[k][1]:.3f}'
    while i < len(codes):
        code = codes[i]
        if code == 1:
            steps.append('M ' + point(i)); i += 1
        elif code == 2:
            steps.append('L ' + point(i)); i += 1
        elif code == 3:
            steps.append('Q ' + point(i) + ' ' + point(i + 1)); i += 2
        elif code == 4:
            steps.append('C ' + point(i) + ' ' + point(i + 1) + ' ' + point(i + 2)); i += 3
        elif code == 79:
            steps.append('Z'); i += 1
        else:
            raise ValueError(f'unexpected path code {code}')
    return ' '.join(steps), float(outline.get_extents().x1)


def build_key(left, width, first_baseline, defs):
    rows = ((FIRST_ROW, first_baseline - KEY_EXTRA), (SECOND_ROW, first_baseline))
    parts = [f'<g id="model-deployment-key" aria-label="{KEY_WORDS}">', defs,
             f'<rect x="0" y="-{KEY_EXTRA}" width="{width}" height="{KEY_EXTRA}" fill="#ffffff"/>']
    for entries, baseline in rows:
        x = left
        for color, label in entries:
            path, extent = glyph_path(label, x + 18, baseline)
            parts.append(f'<rect x="{x:.3f}" y="{baseline - 7:.3f}" width="10" height="7" fill="{color}" stroke="{color}"/>')
            parts.append(f'<path d="{path}" fill="{color}"/>')
            x += 18 + extent + 20
        assert x - 20 <= float(width), 'legend row is wider than the figure'
    parts.append('</g>')
    return '\n'.join(parts)


def recolor_label(text, label):
    pattern = re.compile(r'(<!-- ' + re.escape(label) + r' -->\n\s+<g style="fill: )' + TEAL + r'(" transform="translate\(([0-9.]+) ([0-9.]+)\))')
    found = list(pattern.finditer(text))
    assert len(found) == 1, label
    y = float(found[0][4])
    return pattern.sub(lambda m: m[1] + ORANGE + m[2], text), y


def recolor_bar(text, y):
    bar = re.compile(r'(<path d="M ([0-9.]+) ([0-9.]+)\nL ([0-9.]+) ([0-9.]+)\nL ([0-9.]+) ([0-9.]+)\nL ([0-9.]+) ([0-9.]+)\nz\n" '
                     r'clip-path="url\(#[^)]+\)" style="fill: )' + TEAL + r'("/>)')
    hits = [m for m in bar.finditer(text)
            if min(float(m[i]) for i in (3, 5, 7, 9)) - 1 <= y - 3 <= max(float(m[i]) for i in (3, 5, 7, 9)) + 1]
    assert len(hits) == 1
    m = hits[0]
    return text[:m.start()] + m[1] + ORANGE + m[10] + text[m.end():]


def revise_figure(text, labels):
    has_bars = False
    for label in labels:
        text, y = recolor_label(text, label)
        if len(re.findall(r'clip-path="url\(#[^)]+\)" style="fill: ' + TEAL + '"/>', text)) > 20:
            has_bars = True
            text = recolor_bar(text, y)
    start = text.index('<g id="model-deployment-key">')
    end = balanced_group(text, start)
    old = text[start:end]
    defs = ''.join(re.findall(r'<defs>.*?</defs>', old, re.S))
    left = float(re.search(r'<path d="M ([0-9.]+) [0-9.]+\nL', old)[1])
    baseline = float(re.search(r'translate\(([0-9.]+) ([0-9.]+)\) scale', old)[2])
    width, height = VIEWPORT.search(text).groups()
    new_height = Decimal(height) + KEY_EXTRA
    text = VIEWPORT.sub(f'width="{width}pt" height="{new_height}pt" viewBox="0 -{KEY_EXTRA} {width} {new_height}"', text, count=1)
    start = text.index('<g id="model-deployment-key">')
    end = balanced_group(text, start)
    return text[:start] + build_key(left, width, baseline, defs) + text[end:], has_bars


def render_png(svg, prior, output):
    from PIL import Image, PngImagePlugin
    width, height = png_size(prior)
    old_height = Decimal(VIEWPORT.search(prior.with_suffix('.svg').read_text()).group(2))
    new_height = round(height * (old_height + KEY_EXTRA) / old_height)
    rendered = subprocess.check_output(['rsvg-convert', '--width', str(width), '--height', str(new_height), str(svg)])
    info = PngImagePlugin.PngInfo()
    with Image.open(prior) as original:
        for key, value in original.text.items():
            info.add_text(key, value)
    with Image.open(BytesIO(rendered)) as image:
        assert image.size == (width, new_height)
        image.save(output, pnginfo=info)


def present_html(text, labels, floor_note, section_note):
    for label in labels:
        marker = f'<span class="model-name" style="color:{TEAL}">{label}</span>'
        assert text.count(marker) >= 3, label
        text = text.replace(marker, f'<span class="model-name" style="color:{ORANGE}">{label}</span>')
    gold = '<span style="color:#806100">Gold · reasoning-off LLM</span></p>'
    assert text.count(gold) == 1
    text = text.replace(gold, f'<span style="color:#806100">Gold · reasoning-off LLM</span> / '
                              f'<span style="color:{ORANGE}">{ORANGE_LABEL}</span></p>'
                              f'<p id="llm-priced-note">{floor_note}</p>')
    assert text.count(SECTION_ANCHOR + '</p>') == 1
    return text.replace(SECTION_ANCHOR + '</p>', SECTION_ANCHOR + ' ' + section_note + '</p>')


def present_markdown(text, floor_note, section_note):
    assert text.count(OLD_KEY_WORDS) == 1 and text.count(SECTION_ANCHOR) == 1
    text = text.replace(OLD_KEY_WORDS, KEY_WORDS + ' ' + floor_note)
    return text.replace(SECTION_ANCHOR, SECTION_ANCHOR + ' ' + section_note)


def publish(parent, output, repo):
    if parent == output or parent in output.parents or output.exists():
        raise ValueError('Output must be a new directory outside the frozen release')
    previous = json.loads((parent / 'manifest.json').read_bytes())
    assert digest(parent / 'manifest.json') == PARENT_MANIFEST
    baseline = inventory(parent)
    assert baseline == {**previous['files_sha256'], 'manifest.json': PARENT_MANIFEST}
    statistics = json.loads((parent / 'statistics.json').read_bytes())
    cost = json.loads((parent / 'cost_statistics.json').read_bytes())['models']
    floor_id, floor, decisions, priced, references = evaluate_rule(statistics, cost)
    assert priced == ['reax_1_3'], priced
    labels = [statistics['models'][mid]['label'] for mid in priced]
    floor_label = statistics['models'][floor_id]['label'].split(' · ')[0]
    runner_up = next(r for r in decisions if not r['llm_priced'])
    floor_note = (f'Orange marks a hosted decision model whose known cost per 1,000 questions is at or above the cheapest '
                  f'active reasoning-off LLM reference ({floor_label}, ${floor:.5f}). Only REAX 1.3 qualifies, at '
                  f'${Decimal(decisions[0]["known_usd_per_1000"]):.5f} FX estimated per 1,000 questions, so it gives up the '
                  f'low cost that is the point of a decision model. The next most expensive, {runner_up["label"]}, costs '
                  f'${Decimal(runner_up["known_usd_per_1000"]):.5f}.')
    reax = cost[priced[0]]
    fx = ', FX estimated' if reax.get('fx_estimate_count', 0) else ''
    section_note = (f'Orange names and bars mark {floor_short(labels[0])} as a decision model priced like an LLM: its known cost per 1,000 '
                    f'questions (${Decimal(decisions[0]["known_usd_per_1000"]):.5f}{fx}) is above the cheapest reasoning-off LLM reference, '
                    f'{floor_label} (${floor:.5f}).')
    copytree(parent, output)
    changed = set(DOCS)
    for name in DOCS:
        text = (parent / name).read_text()
        (output / name).write_text(present_html(text, labels, floor_note, section_note) if name.endswith('.html')
                                   else present_markdown(text, floor_note, section_note))
    for svg_path in sorted(parent.glob('*.svg')):
        text = svg_path.read_text()
        if '<g id="model-deployment-key">' not in text:
            continue
        revised, _ = revise_figure(text, labels)
        target = output / svg_path.name
        target.write_text(revised)
        render_png(target, parent / (svg_path.stem + '.png'), output / (svg_path.stem + '.png'))
        changed |= {svg_path.name, svg_path.stem + '.png'}
    json_write(output / EXTRA_FILE, {
        'rule': 'known cost per 1,000 questions at or above the cheapest active reasoning-off LLM reference',
        'cost_floor_model_id': floor_id, 'cost_floor_usd_per_1000': str(floor),
        'active_llm_reference_costs_usd_per_1000': references,
        'priced_like_llms': priced, 'active_decision_models_by_cost': decisions,
        'display': {'color': ORANGE, 'label': ORANGE_LABEL}, 'note': floor_note, 'section_note': section_note,
    })
    baseline.pop('manifest.json')
    presentation = sorted(changed)
    manifest = {**previous, 'version': VERSION, 'frozen_parent_release': PARENT,
                'frozen_parent_manifest_sha256': PARENT_MANIFEST, 'frozen_parent_commit': PARENT_COMMIT,
                'presentation_files': presentation, 'new_files': [EXTRA_FILE], 'priced_like_llms': priced,
                'publication_status': 'presentation successor; offline validator passes; independent review not yet run',
                'source_files_sha256': {name: digest(repo / name) for name in SCRIPTS if (repo / name).exists()},
                'unchanged_files_sha256': {name: value for name, value in baseline.items() if name not in changed}}
    manifest.pop('approval_sha256', None)
    files = inventory(output)
    files.pop('manifest.json')
    manifest['files_sha256'] = files
    json_write(output / 'manifest.json', manifest)
    print(json.dumps({'priced_like_llms': priced, 'floor': str(floor), 'floor_model': floor_id,
                      'changed_files': len(presentation)}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parent', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    publish(args.parent.resolve(), args.output.resolve(), args.repo.resolve())
