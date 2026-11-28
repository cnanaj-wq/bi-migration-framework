"""Render the published DP-001 snapshot into the README without querying GitHub.

The README section shows a dashboard image (one SVG per GitHub theme) that carries every
figure, then the same figures as tables inside a collapsed drop-down. Only the text between
the two markers is replaced; everything else is preserved byte for byte. The snapshot is
validated before anything is written, and every file is replaced atomically.
"""

import argparse
import json
import math
import os
import shutil
import sys
import tempfile
from html import escape as xml
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / 'reports/project_progress.json'
README = ROOT / 'README.md'
# Relative to the folder of the generated README, so the image links stay valid.
ASSET_DIR = 'docs/assets'
ASSET_NAME = 'dp001_dashboard_{theme}.svg'

BEGIN = '<!-- BEGIN: GENERATED_PROJECT_PROGRESS -->'
END = '<!-- END: GENERATED_PROJECT_PROGRESS -->'
PRODUCT_ID = 'DP-001'
SCHEMA_VERSIONS = ('1', '1.0', '1.0.0')
IDENTITY_KEYS = ('snapshot_at', 'run_id', 'source_revision', 'repository', 'project_number')
COUNT_KEYS = ('expected_count', 'matched_count', 'done_count', 'evidence_done_count')
# (metrics key, record key, table title)
BREAKDOWNS = (
    ('by_status', 'status', 'Status'),
    ('by_phase', 'phase', 'Phase'),
    ('by_priority', 'priority', 'Priority'),
)
STATUS_ORDER = ('Backlog', 'Todo', 'Ready', 'In Progress', 'Review', 'Blocked', 'Done')
DONE = 'Done'
# The line that changes at every collection even when the figures do not.
SOURCE_PREFIX = 'Source: '
RATIO_TOLERANCE = 1e-9
NOT_AVAILABLE = '—'
ESCAPES = (
    ('&', '&amp;'),
    ('<', '&lt;'),
    ('>', '&gt;'),
    ('|', '&#124;'),
    ('`', '&#96;'),
    ('\r', ' '),
    ('\n', ' '),
)

# One hue for every measure; text always wears ink colours, never the series colour.
THEMES = {
    'light': dict(
        surface='#fcfcfb',
        tile='#f4f4f1',
        border='#e1e0d9',
        ink='#0b0b0b',
        secondary='#52514e',
        muted='#6f6e69',
        track='#e1e0d9',
        series='#2a78d6',
        good='#0ca30c',
    ),
    'dark': dict(
        surface='#1a1a19',
        tile='#232322',
        border='#383835',
        ink='#f0efec',
        secondary='#c3c2b7',
        muted='#9a988f',
        track='#383835',
        series='#3987e5',
        good='#0ca30c',
    ),
}
FONT = "system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
WIDTH = 920
PAD = 28
TILE_GAP = 16
TILE_TOP = 88
TILE_HEIGHT = 104
CHART_TOP = 232
ROW = 24
SECTION_GAP = 20
COLUMN = 416
STATUS_LABEL = 104
STATUS_VALUE = 40
PHASE_LABEL = 72
PHASE_VALUE = 52
STATUS_CHARS = 14
PHASE_CHARS = 9


class ProgressError(ValueError):
    """The snapshot or the README cannot be used; nothing is written."""


# --- snapshot validation -----------------------------------------------------------------


def is_count(value):
    """A non-negative integer; booleans are rejected."""
    return type(value) is int and value >= 0


def need(mapping, key, where):
    if key not in mapping:
        raise ProgressError(f'Missing {where}{key}')
    return mapping[key]


def tally(records, key):
    """Number of records per value of a field; every record must carry that field."""
    counts = {}
    for index, record in enumerate(records):
        if not isinstance(record, dict) or not isinstance(record.get(key), str):
            raise ProgressError(f'Invalid records[{index}].{key}')
        counts[record[key]] = counts.get(record[key], 0) + 1
    return counts


def validate(dp):
    """Return the metrics of a coherent DP-001 snapshot, or raise ProgressError."""
    if not isinstance(dp, dict):
        raise ProgressError('Snapshot must be a JSON object')
    if need(dp, 'product_id', '') != PRODUCT_ID:
        raise ProgressError('Unexpected product_id')
    if str(need(dp, 'schema_version', '')) not in SCHEMA_VERSIONS:
        raise ProgressError('Unsupported schema_version')
    for key in IDENTITY_KEYS:
        if need(dp, key, '') in (None, ''):
            raise ProgressError(f'Missing {key}')
    records = need(dp, 'records', '')
    if not isinstance(records, list):
        raise ProgressError('Invalid records')
    m = need(dp, 'metrics', '')
    if not isinstance(m, dict):
        raise ProgressError('Invalid metrics')
    for key in COUNT_KEYS:
        if not is_count(need(m, key, 'metrics.')):
            raise ProgressError(f'Invalid {key}')
    if not m['evidence_done_count'] <= m['done_count'] <= m['matched_count'] == m['expected_count']:
        raise ProgressError('Inconsistent counts')
    if len(records) != m['matched_count']:
        raise ProgressError('Record count mismatch')
    ratios = (
        ('progress_ratio', m['done_count'], m['matched_count']),
        ('evidence_ratio', m['evidence_done_count'], m['done_count']),
    )
    for key, part, total in ratios:
        value = need(m, key, 'metrics.')
        if value is None and not total:
            # The engine publishes no ratio when there is nothing to divide by.
            continue
        if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1:
            raise ProgressError(f'Invalid {key}')
        if total and abs(value - part / total) > RATIO_TOLERANCE:
            raise ProgressError(f'{key} does not match its counts')
    for field, record_key, _ in BREAKDOWNS:
        values = need(m, field, 'metrics.')
        if not isinstance(values, dict) or not all(is_count(v) for v in values.values()):
            raise ProgressError(f'Invalid {field}')
        if {k: v for k, v in values.items() if v} != tally(records, record_key):
            raise ProgressError(f'Count mismatch: {field}')
    if m['by_status'].get(DONE, 0) != m['done_count']:
        raise ProgressError('Count mismatch: done_count')
    return m


# --- shared formatting -------------------------------------------------------------------


def safe(value):
    """Neutralise Markdown and HTML so a value can never break the table or the markers."""
    text = str(value)
    for raw, escaped in ESCAPES:
        text = text.replace(raw, escaped)
    return text


def percent(ratio):
    """French percentage, without useless decimals: 0.0161 -> '1,61 %', 1 -> '100 %'."""
    if ratio is None:
        return NOT_AVAILABLE
    text = f'{ratio * 100:.2f}'.rstrip('0').rstrip('.')
    return f'{text.replace(".", ",")} %'


def status_rows(m):
    """Statuses in workflow order; unknown ones follow alphabetically."""

    def rank(item):
        name = item[0]
        position = STATUS_ORDER.index(name) if name in STATUS_ORDER else len(STATUS_ORDER)
        return position, name

    return sorted(m['by_status'].items(), key=rank)


def phase_rows(dp, m):
    """(phase, done, total) per phase, in alphabetical order."""
    done = tally([r for r in dp['records'] if r['status'] == DONE], 'phase')
    return [(phase, done.get(phase, 0), total) for phase, total in sorted(m['by_phase'].items())]


def clip(label, limit):
    return label if len(label) <= limit else f'{label[: limit - 1]}…'


def asset_path(theme):
    return f'{ASSET_DIR}/{ASSET_NAME.format(theme=theme)}'


# --- dashboard image ---------------------------------------------------------------------


def num(value):
    """Compact coordinate: at most one decimal."""
    return f'{value:.1f}'.rstrip('0').rstrip('.')


def label(x, y, content, fill, *, size=12, weight=400, anchor='start'):
    return (
        f'<text x="{num(x)}" y="{num(y)}" font-size="{size}" font-weight="{weight}" '
        f'fill="{fill}" text-anchor="{anchor}">{xml(str(content))}</text>'
    )


def box(x, y, width, height, fill, *, radius=4, stroke=None):
    outline = f' stroke="{stroke}"' if stroke else ''
    return (
        f'<rect x="{num(x)}" y="{num(y)}" width="{num(width)}" height="{num(height)}" '
        f'rx="{radius}" fill="{fill}"{outline}/>'
    )


def scaled(value, maximum, length):
    """Length of a mark; a non-zero value always stays visible."""
    if not value:
        return 0
    return max(2, value / maximum * length)


def tiles(m, c):
    """Four headline figures. The Quality Gate is PASS because only approved runs publish."""
    done, matched = m['done_count'], m['matched_count']
    content = (
        ('Avancement global', percent(m['progress_ratio']), f'{done}/{matched} tickets terminés'),
        ('Complétude', percent(1), f'{matched}/{m["expected_count"]} tickets rapprochés'),
        ('Quality Gate', 'PASS', 'snapshot publié après contrôle'),
        (
            'Evidence coverage',
            percent(m['evidence_ratio']),
            f'{m["evidence_done_count"]}/{done} terminés avec preuve',
        ),
    )
    width = (WIDTH - 2 * PAD - 3 * TILE_GAP) / 4
    parts = []
    for index, (title, value, detail) in enumerate(content):
        x = PAD + index * (width + TILE_GAP)
        inner = x + 16
        parts.append(box(x, TILE_TOP, width, TILE_HEIGHT, c['tile'], radius=8))
        parts.append(label(inner, TILE_TOP + 26, title, c['secondary']))
        value_x = inner
        if title == 'Quality Gate':
            # Status never relies on colour alone: icon plus word.
            cx, cy = inner + 10, TILE_TOP + 50
            parts.append(f'<circle cx="{num(cx)}" cy="{cy}" r="10" fill="{c["good"]}"/>')
            parts.append(
                f'<path d="M{num(cx - 4.5)} {cy} l3 3 l6 -6" fill="none" stroke="#ffffff" '
                'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
            )
            value_x = inner + 28
        parts.append(label(value_x, TILE_TOP + 59, value, c['ink'], size=26, weight=600))
        if index == 0:
            track = width - 32
            parts.append(box(inner, TILE_TOP + 70, track, 6, c['track'], radius=3))
            filled = scaled(m['progress_ratio'], 1, track)
            if filled:
                parts.append(box(inner, TILE_TOP + 70, filled, 6, c['series'], radius=3))
        parts.append(label(inner, TILE_TOP + 92, detail, c['secondary']))
    return parts


def count_chart(title, rows, top, c):
    """Horizontal bars for a list of (name, count), starting at the given height."""
    maximum = max((count for _, count in rows), default=0)
    x = PAD + STATUS_LABEL
    length = COLUMN - STATUS_LABEL - STATUS_VALUE
    parts = [label(PAD, top, title, c['ink'], size=13, weight=600)]
    for index, (name, count) in enumerate(rows):
        middle = top + 28 + index * ROW
        width = scaled(count, maximum, length)
        parts.append(label(PAD, middle + 4, clip(name, STATUS_CHARS), c['secondary']))
        if width:
            parts.append(box(x, middle - 6, width, 12, c['series']))
        parts.append(label(x + width + 8, middle + 4, count, c['ink'], weight=600))
    return parts


def phase_chart(rows, c):
    left = WIDTH - PAD - COLUMN
    x = left + PHASE_LABEL
    length = COLUMN - PHASE_LABEL - PHASE_VALUE
    parts = [label(left, CHART_TOP, 'Avancement par phase', c['ink'], size=13, weight=600)]
    for index, (name, done, total) in enumerate(rows):
        middle = CHART_TOP + 28 + index * ROW
        parts.append(label(left, middle + 4, clip(name, PHASE_CHARS), c['secondary']))
        parts.append(box(x, middle - 4, length, 8, c['track']))
        width = scaled(done, total, length)
        if width:
            parts.append(box(x, middle - 4, width, 8, c['series']))
        value = f'{done}/{total}'
        parts.append(label(WIDTH - PAD, middle + 4, value, c['ink'], weight=600, anchor='end'))
    return parts


def summary(m):
    """One sentence carrying the headline figures, for screen readers and broken images."""
    return (
        f'Tableau de bord {PRODUCT_ID} : avancement {percent(m["progress_ratio"])}, '
        f'{m["done_count"]}/{m["matched_count"]} tickets terminés, Quality Gate PASS, '
        f'evidence coverage {percent(m["evidence_ratio"])}.'
    )


def dashboard(dp, theme):
    """Standalone SVG dashboard for one theme; deterministic and free of any timestamp."""
    m = validate(dp)
    c = THEMES[theme]
    phases = phase_rows(dp, m)
    statuses = status_rows(m)
    priorities = sorted(m['by_priority'].items())
    # Left column: statuses, then priorities below; right column: phases.
    priority_top = CHART_TOP + 28 + len(statuses) * ROW + SECTION_GAP
    left = priority_top + 28 + len(priorities) * ROW
    right = CHART_TOP + 28 + len(phases) * ROW
    height = max(left, right) + 40
    title = 'Project Delivery & Governance Dashboard'
    subtitle = f'{PRODUCT_ID} · {m["matched_count"]} tickets suivis · mis à jour automatiquement'
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'viewBox="0 0 {WIDTH} {height}" role="img" aria-labelledby="t d" '
        f'font-family="{FONT}">',
        f'<title id="t">{xml(title)}</title>',
        f'<desc id="d">{xml(summary(m))}</desc>',
        box(0.5, 0.5, WIDTH - 1, height - 1, c['surface'], radius=12, stroke=c['border']),
        label(PAD, 46, title, c['ink'], size=18, weight=600),
        label(PAD, 68, subtitle, c['secondary']),
        *tiles(m, c),
        *count_chart('Tickets par statut', statuses, CHART_TOP, c),
        *count_chart('Tickets par priorité', priorities, priority_top, c),
        *phase_chart(phases, c),
        label(PAD, height - 20, f'Source : {PRODUCT_ID} · indicateurs calculés', c['muted']),
        '</svg>',
    ]
    return '\n'.join(parts) + '\n'


# --- README section ----------------------------------------------------------------------


def render(dp):
    """Markdown section: the dashboard image, then the same data in a collapsed drop-down."""
    m = validate(dp)
    done, matched = m['done_count'], m['matched_count']
    evidence = f'{percent(m["evidence_ratio"])} ({m["evidence_done_count"]}/{done})'
    lines = [
        '<picture>',
        f'  <source media="(prefers-color-scheme: dark)" srcset="{asset_path("dark")}">',
        f'  <img src="{asset_path("light")}" alt="{xml(summary(m))}" width="{WIDTH}">',
        '</picture>',
        '',
        '<details>',
        '<summary>Voir les données en tableau</summary>',
        '',
        '| Indicateur | Valeur |',
        '| --- | ---: |',
        f'| Avancement global | {percent(m["progress_ratio"])} |',
        f'| Tickets rapprochés / attendus | {matched} / {m["expected_count"]} |',
        f'| Tickets terminés | {done} |',
        f'| Evidence coverage | {evidence} |',
        '',
        '| Statut | Tickets |',
        '| --- | ---: |',
        *(f'| {safe(name)} | {count} |' for name, count in status_rows(m)),
        '',
        '| Phase | Terminés | Tickets |',
        '| --- | ---: | ---: |',
        *(f'| {safe(name)} | {ok} | {total} |' for name, ok, total in phase_rows(dp, m)),
        '',
        '| Priorité | Tickets |',
        '| --- | ---: |',
        *(f'| {safe(name)} | {count} |' for name, count in sorted(m['by_priority'].items())),
        '',
        '</details>',
        '',
    ]
    source = f'Snapshot: {safe(dp["snapshot_at"])} · Schema: {safe(dp["schema_version"])}'
    lines += [f'{SOURCE_PREFIX}{PRODUCT_ID} · {source}', '']
    return '\n'.join(lines)


def marker_span(original):
    """(start, stop) of the text between the markers; each marker must be alone on one line."""
    positions = {}
    offset = 0
    for line in original.splitlines(keepends=True):
        text = line.strip()
        for marker in (BEGIN, END):
            if text == marker:
                positions.setdefault(marker, []).append((offset, offset + len(line)))
        offset += len(line)
    for marker in (BEGIN, END):
        if len(positions.get(marker, [])) != 1 or original.count(marker) != 1:
            raise ProgressError('README must contain exactly one marker pair, each on its own line')
    start, stop = positions[BEGIN][0][1], positions[END][0][0]
    if stop < start:
        raise ProgressError('Reversed markers')
    return start, stop


def replace_section(original, section):
    """Replace only the text between the markers, keeping the file's line endings."""
    start, stop = marker_span(original)
    nl = '\r\n' if '\r\n' in original else '\n'
    head = original[:start]
    head = head if head.endswith('\n') else head + nl
    return head + section.rstrip('\n').replace('\n', nl) + nl + original[stop:]


def stable(section):
    """Section content without the line that only records when the snapshot was taken."""
    lines = section.replace('\r\n', '\n').strip('\n').split('\n')
    return [line for line in lines if not line.startswith(SOURCE_PREFIX)]


# --- files -------------------------------------------------------------------------------


def write_atomic(target, payload):
    """Write through a temporary file in the same folder; never leave a partial file."""
    fd, name = tempfile.mkstemp(dir=target.parent, prefix=f'.{target.name}.', suffix='.tmp')
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(payload)
        if target.exists():
            shutil.copymode(target, name)
        os.replace(name, target)
    finally:
        Path(name).unlink(missing_ok=True)


def write_if_changed(target, payload):
    if target.exists() and target.read_bytes() == payload:
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    write_atomic(target, payload)
    return True


def generate(snapshot, readme, output=None):
    """Regenerate the images and the section. Returns True when a file was written.

    Nothing is rewritten when only the snapshot timestamp changed: a scheduled run with
    unchanged figures must not produce a commit. The images are written before the README,
    so the README never points to a missing image.
    """
    try:
        dp = json.loads(snapshot.read_text(encoding='utf-8-sig'))
    except ValueError as exc:
        raise ProgressError(f'Snapshot is not valid JSON ({type(exc).__name__})') from exc
    section = render(dp)
    images = {theme: dashboard(dp, theme).encode('utf-8') for theme in THEMES}
    try:
        original = readme.read_bytes().decode('utf-8')
    except UnicodeDecodeError as exc:
        raise ProgressError('README is not valid UTF-8') from exc
    start, stop = marker_span(original)
    target = output or readme
    if target.resolve() == snapshot.resolve():
        raise ProgressError('Output cannot overwrite snapshot')
    changed = False
    for theme, payload in images.items():
        changed |= write_if_changed(target.parent / asset_path(theme), payload)
    if output is None and not changed and stable(original[start:stop]) == stable(section):
        return False
    result = replace_section(original, section).encode('utf-8')
    return write_if_changed(target, result) or changed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--snapshot', type=Path, default=SNAPSHOT)
    parser.add_argument('--readme', type=Path, default=README)
    parser.add_argument(
        '--output',
        type=Path,
        help=f'Preview path; leaves README intact (images go to {ASSET_DIR}/ next to it)',
    )
    args = parser.parse_args(argv)
    try:
        changed = generate(args.snapshot, args.readme, args.output)
    except ProgressError as exc:
        print(f'README generation failed: {exc}', file=sys.stderr)
        return 1
    except OSError as exc:
        # Never echo an absolute local path.
        print(
            f'README generation failed: file not accessible ({type(exc).__name__})', file=sys.stderr
        )
        return 1
    print('README generated' if changed else 'README unchanged')
    return 0


if __name__ == '__main__':
    sys.exit(main())
