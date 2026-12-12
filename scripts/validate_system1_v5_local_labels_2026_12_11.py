"""Check that the active display labels are the only change to v5 evidence."""
import argparse
import json
from pathlib import Path

from publish_system1_v5_local_labels_2026_12_11 import (
    DISPLAY_NAMES, DOCS, PARENT, SCRIPTS, SUFFIX, VERSION, digest, figure_names,
    inventory, png_dimensions, png_size, present_document, revise_figure,
)
from validate_system1_v5_provisional_2026_11_09 import check_manifest


def validate(release, parent, mirror, repo):
    previous = check_manifest(parent)
    current = check_manifest(release)
    graphics = figure_names(parent)
    changed = DOCS | {f'{stem}.{ext}' for stem in graphics for ext in ('svg', 'png')}
    assert parent.name == PARENT and current['version'] == VERSION
    assert current['frozen_parent_release'] == PARENT
    assert current['frozen_parent_manifest_sha256'] == digest(parent / 'manifest.json')
    assert current['source_files_sha256'] == {name: digest(repo / name) for name in SCRIPTS}
    assert set(current['presentation_files']) == changed
    assert json.loads((release / 'display_names.json').read_bytes()) == DISPLAY_NAMES

    assert current['files_sha256'].keys() == previous['files_sha256'].keys() | {'display_names.json'}
    actual_changes = {name for name, value in previous['files_sha256'].items()
                      if current['files_sha256'][name] != value}
    assert actual_changes == changed
    assert current['unchanged_files_sha256'] == {name: value for name, value in previous['files_sha256'].items()
                                                if name not in changed}
    for key in previous.keys() - {'version', 'files_sha256', 'unchanged_files_sha256', 'source_files_sha256'}:
        assert current[key] == previous[key], key
    for name in DOCS:
        presentation = (release / name).read_text()
        assert presentation == present_document(name, (parent / name).read_text()), name
        assert SUFFIX not in presentation
    for stem in graphics:
        svg, png = f'{stem}.svg', f'{stem}.png'
        original_svg = (parent / svg).read_text()
        actual_svg = (release / svg).read_text()
        assert actual_svg == revise_figure(original_svg), svg
        assert actual_svg.index('id="model-deployment-key"') < actual_svg.index('id="figure_1"')
        assert png_size(release / png) == png_dimensions(original_svg, parent / png), png
    if mirror:
        assert inventory(mirror) == inventory(release)
    print('PASS: two corrected display names, 12 SVG/PNG pairs, unchanged benchmark evidence.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release', type=Path)
    parser.add_argument('parent', type=Path)
    parser.add_argument('--mirror', type=Path)
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    validate(args.release, args.parent, args.mirror, args.repo)
