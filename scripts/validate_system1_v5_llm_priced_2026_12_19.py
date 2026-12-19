"""Validate the LLM-priced decision-model presentation successor against its frozen parent.

Usage: validate_system1_v5_llm_priced_2026_12_19.py RELEASE PARENT [--mirror DIR] [--repo DIR]
"""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import re
import sys

import publish_system1_v5_llm_priced_2026_12_19 as build
from publish_system1_v5_local_labels_2026_12_11 import png_size

LABEL = re.compile(r'<!-- ([^>]+?) -->\n\s+<g style="fill: (#[0-9a-fA-F]{6})" transform="translate')


def fail(message):
    print('FAIL:', message)
    sys.exit(1)


def check(condition, message):
    if not condition:
        fail(message)


def load(path):
    return json.loads(path.read_bytes())


def strip_key(text):
    start = text.index('<g id="model-deployment-key"')
    return text[:start] + text[build.balanced_group(text, start):]


def validate(release, parent, mirror, repo):
    check(release.name == build.RELEASE and parent.name == build.PARENT, 'unexpected release or parent name')
    check(build.digest(parent / 'manifest.json') == build.PARENT_MANIFEST, 'parent manifest changed')
    parent_manifest = load(parent / 'manifest.json')
    parent_files = build.inventory(parent)
    check(parent_files == {**parent_manifest['files_sha256'], 'manifest.json': build.PARENT_MANIFEST},
          'parent inventory does not match its manifest')
    manifest = load(release / 'manifest.json')
    files = build.inventory(release)
    own_manifest = files.pop('manifest.json')
    check(manifest['files_sha256'] == files, 'release inventory does not match manifest')
    check(manifest['version'] == build.VERSION and manifest['frozen_parent_release'] == build.PARENT
          and manifest['frozen_parent_manifest_sha256'] == build.PARENT_MANIFEST
          and manifest['frozen_parent_commit'] == build.PARENT_COMMIT, 'manifest identity fields are wrong')
    presentation = manifest['presentation_files']
    parent_names = set(parent_files) - {'manifest.json'}
    check(set(files) == parent_names | {build.EXTRA_FILE}, 'release file set differs from parent plus one new file')
    check(manifest['new_files'] == [build.EXTRA_FILE], 'new file list is wrong')
    changed = {name for name in parent_names if files[name] != parent_files[name]}
    check(changed == set(presentation), f'changed files {sorted(changed ^ set(presentation))} are not exactly the declared presentation files')
    check(manifest['unchanged_files_sha256'] == {n: parent_files[n] for n in parent_names if n not in changed},
          'unchanged-file hashes are wrong')
    expected = set(build.DOCS)
    for path in parent.glob('*.svg'):
        if '<g id="model-deployment-key"' in path.read_text():
            expected |= {path.name, path.stem + '.png'}
    check(changed == expected, 'unexpected set of changed files')
    for name in ('statistics.json', 'cost_statistics.json', 'all_category_scores.csv', 'display_names.json'):
        check(files[name] == parent_files[name], f'{name} must be byte-identical to the parent')

    statistics = load(parent / 'statistics.json')
    cost = load(parent / 'cost_statistics.json')['models']
    floor_id, floor, decisions, priced, references = build.evaluate_rule(statistics, cost)
    check(priced == ['reax_1_3'], f'rule now selects {priced}')
    extra = load(release / build.EXTRA_FILE)
    check(extra['priced_like_llms'] == priced and extra['cost_floor_model_id'] == floor_id
          and Decimal(extra['cost_floor_usd_per_1000']) == floor and extra['active_decision_models_by_cost'] == decisions
          and extra['active_llm_reference_costs_usd_per_1000'] == references, 'rule evidence does not match the sealed costs')
    check(all(not r['llm_priced'] for r in decisions[1:]), 'a cheaper decision model is marked LLM-priced')
    labels = {mid: statistics['models'][mid]['label'] for mid in priced}
    check(build.ORANGE not in (parent / 'report.html').read_text() and not any(
        build.ORANGE in p.read_text() for p in parent.glob('*.svg')), 'parent already contains the orange colour')

    for svg in sorted(parent.glob('*.svg')):
        old = svg.read_text()
        if '<g id="model-deployment-key"' not in old:
            continue
        new = (release / svg.name).read_text()
        before, after = dict(LABEL.findall(strip_key(old))), dict(LABEL.findall(strip_key(new)))
        check(before.keys() == after.keys(), f'{svg.name}: model label set changed')
        for label in before:
            want = build.ORANGE if label in labels.values() else before[label]
            check(after[label] == want, f'{svg.name}: wrong colour for {label}')
        for label in labels.values():
            check(before[label] == build.TEAL, f'{svg.name}: {label} was not teal in the parent')
        bars_old = len(re.findall(r'clip-path="url\(#[^)]+\)" style="fill: ' + build.TEAL + '"/>', old))
        bars_new = len(re.findall(r'clip-path="url\(#[^)]+\)" style="fill: ' + build.TEAL + '"/>', new))
        orange_bars = len(re.findall(r'clip-path="url\(#[^)]+\)" style="fill: ' + build.ORANGE + '"/>', new))
        check(orange_bars == (len(priced) if bars_old > 20 else 0) and bars_old - bars_new == orange_bars,
              f'{svg.name}: bar recolouring is wrong')
        key = new[new.index('<g id="model-deployment-key"'):]
        key = key[:build.balanced_group(key, 0)]
        check(f'aria-label="{build.KEY_WORDS}"' in key, f'{svg.name}: key description missing')
        colours = re.findall(r'<rect x="[0-9.]+" y="-?[0-9.]+" width="10" height="7" fill="(#[0-9a-f]{6})"', key)
        check(colours == [c for c, _ in build.FIRST_ROW + build.SECOND_ROW], f'{svg.name}: legend swatches are wrong')
        # Everything outside the key and the recoloured elements is the parent, byte for byte.
        restored = strip_key(new).replace(f'fill: {build.ORANGE}', f'fill: {build.TEAL}')
        restored = re.sub(r'viewBox="0 -' + str(build.KEY_EXTRA) + r' ([0-9.]+) ([0-9.]+)"',
                          lambda m: f'viewBox="0 0 {m[1]} {Decimal(m[2]) - build.KEY_EXTRA}"', restored, count=1)
        restored = re.sub(r'height="([0-9.]+)pt" viewBox', lambda m: f'height="{Decimal(m[1]) - build.KEY_EXTRA}pt" viewBox', restored, count=1)
        check(restored == strip_key(old), f'{svg.name}: content outside the key changed')
        prior_png = parent / (svg.stem + '.png')
        new_png = release / (svg.stem + '.png')
        width, height = png_size(prior_png)
        view_h = Decimal(build.VIEWPORT.search(old).group(2))
        check(png_size(new_png) == (width, round(height * (view_h + build.KEY_EXTRA) / view_h)), f'{svg.stem}.png: wrong dimensions')

    old_html, new_html = (parent / 'report.html').read_text(), (release / 'report.html').read_text()
    for label in labels.values():
        teal = f'<span class="model-name" style="color:{build.TEAL}">{label}</span>'
        orange = f'<span class="model-name" style="color:{build.ORANGE}">{label}</span>'
        check(new_html.count(teal) == 0 and new_html.count(orange) == old_html.count(teal) >= 3, f'report.html: {label} colour is wrong')
    note = f'<p id="llm-priced-note">{extra["note"]}</p>'
    check(new_html.count(note) == 1, 'report.html: note paragraph missing')
    section = ' ' + extra['section_note']
    check(new_html.count(section + '</p>') == 1, 'report.html: REAX section note missing')
    rebuilt = new_html.replace(section + '</p>', '</p>').replace(note, '').replace(f' / <span style="color:{build.ORANGE}">{build.ORANGE_LABEL}</span>', '')
    rebuilt = rebuilt.replace(f'style="color:{build.ORANGE}">', f'style="color:{build.TEAL}">')
    check(rebuilt == old_html, 'report.html changed outside the intended edits')
    check((release / 'README_V5.md').read_text().replace(section, '').replace(build.KEY_WORDS + ' ' + extra['note'], build.OLD_KEY_WORDS)
          == (parent / 'README_V5.md').read_text(), 'README_V5.md changed outside the intended edits')

    if mirror is not None:
        check(build.inventory(mirror) == {**files, 'manifest.json': own_manifest}, 'mirror differs from the release')
    if repo is not None and (repo / 'README.md').exists():
        readme = (repo / 'README.md').read_text()
        check(build.KEY_WORDS in readme and extra['section_note'] in readme and f'results/releases/{build.RELEASE}/comparison_accuracy.png' in readme,
              'root README.md does not show the orange key or the new chart')
    print(f'OK: {build.RELEASE} is a presentation-only successor of {build.PARENT}; '
          f'{len(presentation)} files changed; priced like LLMs: {", ".join(labels.values())}.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release', type=Path)
    parser.add_argument('parent', type=Path)
    parser.add_argument('--mirror', type=Path)
    parser.add_argument('--repo', type=Path)
    args = parser.parse_args()
    validate(args.release.resolve(), args.parent.resolve(), args.mirror and args.mirror.resolve(),
             (args.repo or None) and args.repo.resolve())
