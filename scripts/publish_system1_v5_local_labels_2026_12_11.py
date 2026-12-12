"""Refresh displayed local model names using the sealed T-Decision figures."""
import argparse
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from shutil import copytree
from struct import unpack
import subprocess

PARENT = 'system1_v5_t_decision_2026-12-11'
RELEASE = 'system1_v5_local_labels_2026-12-11'
VERSION = 'v5-provisional-local-display-labels'
SUFFIX = ' · 2×RTX 2060'
DISPLAY_NAMES = {
    'd3_flash_9b_q4km_llamacpp_ctx4096_lan': 'D3 Flash 9B Q4',
    'singvl_s1_4b_q4km_llamacpp_ctx4096_lan': 'SingVL S1 4B Q4',
}
DOCS = {'report.html', 'README_V5.md'}
SCRIPTS = (
    'scripts/publish_system1_v5_local_labels_2026_12_11.py',
    'scripts/validate_system1_v5_local_labels_2026_12_11.py',
)
GLYPH = re.compile(r'^ +<use xlink:href="#DejaVuSans-Bold-([a-f0-9]+)"(?: transform="translate\(([^ ]+) 0\)")?/>\n', re.M)
TRANSFORM = re.compile(r'translate\(([-.0-9]+) ([-.0-9]+)\) scale\(([-.0-9]+) ([-.0-9]+)\)')
VIEWPORT = re.compile(r'width="([0-9.]+)pt" height="([0-9.]+)pt" viewBox="0 0 \1 \2"')
KEY_HEIGHT = 28
MODEL_KEY = (
    (18, '#16728c', 'Teal · hosted decision'),
    (165, '#7c3aed', 'Purple · single-computer local'),
    (351, '#b2364b', 'Rose · two-computer Ethernet local'),
    (569, '#806100', 'Gold · reasoning-off LLM'),
)
KEY_WORDS = 'Teal for hosted decisions, purple for single-computer local, rose for two-computer Ethernet local, and gold for reasoning-off LLM references.'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def inventory(directory):
    return {p.relative_to(directory).as_posix(): digest(p)
            for p in sorted(directory.rglob('*')) if p.is_file()}


def json_write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n')


def present_text(text):
    for label in DISPLAY_NAMES.values():
        text = text.replace(label + SUFFIX, label)
    return text


def present_document(name, text):
    text = present_text(text)
    if name.endswith('.md'):
        marker = '## Main comparison\n\n'
        prior = ('Teal model names indicate hosted decisions, purple local baselines, rose the two-computer '
                 'local T-Decision, D3 and SingVL deployments, and gold reasoning-disabled LLM references. ')
        assert text.count(marker) == text.count(prior) == 1
        text = text.replace(prior, '')
        return text.replace(marker, marker + '**Model-name colors.** ' + KEY_WORDS + '\n\n')
    marker = '<div class="chart-scroll"><a href="comparison_accuracy.svg">'
    prior = ('<li>Teal model names indicate hosted native decisions; purple indicates local baselines; '
             'rose (#b2364b) identifies the two-computer local T-Decision, D3 and SingVL deployments; '
             'gold indicates reasoning-disabled LLM references.</li>')
    assert text.count(marker) == text.count(prior) == 1
    names = ' / '.join(f'<span style="color:{color}">{item}</span>' for _, color, item in MODEL_KEY)
    text = text.replace(prior, '')
    return text.replace(marker, f'<p id="model-deployment-key"><strong>Model-name colors</strong> · {names}</p>' + marker)


def viewport(text):
    return VIEWPORT.search(text).groups()


def png_dimensions(svg_text, png):
    width, height = png_size(png)
    height_points = Decimal(viewport(svg_text)[1])
    return width, round(height * (height_points + KEY_HEIGHT) / height_points)


def move_model_key(text):
    width, height = viewport(text)
    legend = re.compile(r'^(  <g id="text_\d+">\n)   <!-- Names: teal hosted[^\n]+\n(.*?)^  </g>\n', re.M | re.S)
    prior, = legend.finditer(text)
    # Some glyph definitions are shared by later labels in the frozen chart.
    definitions = ''.join(re.findall(r'<defs>.*?</defs>', prior[2], re.S))
    tail = ''
    if 'Speed/cost colours retain fixed bands.' in prior[0]:
        x, y, _, _ = TRANSFORM.search(prior[2]).groups()
        tail = f'<text x="{x}" y="{y}" font-family="DejaVu Sans, sans-serif" font-size="10">Speed/cost colours retain fixed bands.</text>'
    text = text[:prior.start()] + prior[1] + definitions + tail + '\n  </g>\n' + text[prior.end():]
    new_height = Decimal(height) + KEY_HEIGHT
    text = VIEWPORT.sub(f'width="{width}pt" height="{new_height}pt" viewBox="0 -{KEY_HEIGHT} {width} {new_height}"', text, count=1)
    key = [f'<g id="model-deployment-key" aria-label="{KEY_WORDS}">',
           f' <rect x="0" y="-{KEY_HEIGHT}" width="{width}" height="{KEY_HEIGHT}" fill="white"/>']
    for x, color, label in MODEL_KEY:
        key.append(f' <rect x="{x}" y="-18" width="8" height="8" rx="1" fill="{color}"/>')
        key.append(f' <text x="{x + 13}" y="-11" font-family="DejaVu Sans, sans-serif" font-size="11" font-weight="bold" fill="{color}">{label}</text>')
    key.append('</g>')
    marker = ' <g id="figure_1">'
    assert text.count(marker) == 1
    return text.replace(marker, '\n'.join(key) + '\n' + marker)


def revise_figure(text):
    for short_name in DISPLAY_NAMES.values():
        name = short_name + SUFFIX
        pattern = re.compile(
            r'(?P<indent> +)<!-- ' + re.escape(name) +
            r' -->\n(?P=indent)<g (?P<attrs>[^\n]+)>\n(?P<body>.*?)\n(?P=indent)</g>', re.S
        )
        match, = pattern.finditer(text)
        glyphs = list(GLYPH.finditer(match['body'] + '\n'))
        assert ''.join(chr(int(g[1], 16)) for g in glyphs) == name
        offsets = [Decimal(g[2] or '0') for g in glyphs]
        # All numerals use the same width in this frozen DejaVu Sans figure.
        # Measure it from the first 0 in 2060 and keep the label right-aligned.
        digit_width = offsets[-2] - offsets[-3]
        assert offsets[-1] - offsets[-2] == digit_width
        strip_width = offsets[-1] + digit_width - offsets[len(short_name)]

        def translate(transform):
            x, y, sx, sy = transform.groups()
            return f'translate({Decimal(x) + strip_width * Decimal(sx):.6f} {y}) scale({sx} {sy})'

        attrs, n = TRANSFORM.subn(translate, match['attrs'])
        assert n == 1
        body = match['body'][:glyphs[len(short_name)].start()].rstrip('\n')
        indent = match['indent']
        replacement = f'{indent}<!-- {short_name} -->\n{indent}<g {attrs}>\n{body}\n{indent}</g>'
        text = text[:match.start()] + replacement + text[match.end():]
    return move_model_key(text)


def figure_names(parent):
    names = {p.stem for p in parent.glob('*.svg') if SUFFIX in p.read_text()}
    assert len(names) == 12
    return names


def png_size(path):
    with path.open('rb') as stream:
        header = stream.read(24)
    assert header[:8] == b'\x89PNG\r\n\x1a\n' and header[12:16] == b'IHDR'
    return unpack('>II', header[16:])


def render_png(svg, original_svg, prior, output):
    from PIL import Image, PngImagePlugin
    width, height = png_dimensions(original_svg, prior)
    rendered = subprocess.check_output([
        'rsvg-convert', '--width', str(width), '--height', str(height), str(svg),
    ])
    info = PngImagePlugin.PngInfo()
    with Image.open(prior) as original:
        for key, value in original.text.items():
            info.add_text(key, value)
    with Image.open(BytesIO(rendered)) as image:
        assert image.size == (width, height)
        image.save(output, pnginfo=info)


def publish(parent, output, repo):
    if parent == output or parent in output.parents or output.exists():
        raise ValueError('Output must be a new directory outside the frozen release')
    previous = json.loads((parent / 'manifest.json').read_bytes())
    baseline = inventory(parent)
    assert baseline == {**previous['files_sha256'], 'manifest.json': digest(parent / 'manifest.json')}
    measurements = json.loads((parent / 'statistics.json').read_bytes())
    for mid, label in DISPLAY_NAMES.items():
        assert measurements['models'][mid]['label'] == label + SUFFIX
    copytree(parent, output)
    for name in DOCS:
        (output / name).write_text(present_document(name, (parent / name).read_text()))
    for stem in sorted(figure_names(parent)):
        svg = output / (stem + '.svg')
        original_svg = (parent / svg.name).read_text()
        svg.write_text(revise_figure(original_svg))
        render_png(svg, original_svg, parent / (stem + '.png'), output / (stem + '.png'))
    json_write(output / 'display_names.json', DISPLAY_NAMES)
    changed = sorted(DOCS | {f'{stem}.{extension}'
                             for stem in figure_names(parent) for extension in ('svg', 'png')})
    baseline.pop('manifest.json')
    manifest = {**previous, 'version': VERSION, 'frozen_parent_release': PARENT,
                'frozen_parent_manifest_sha256': digest(parent / 'manifest.json'),
                'presentation_files': changed,
                'source_files_sha256': {name: digest(repo / name) for name in SCRIPTS},
                'unchanged_files_sha256': {name: value for name, value in baseline.items()
                                           if name not in changed}}
    files = inventory(output)
    files.pop('manifest.json')
    manifest['files_sha256'] = files
    json_write(output / 'manifest.json', manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parent', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    publish(args.parent.resolve(), args.output.resolve(), args.repo.resolve())
