"""Render the published DP-001 snapshot into the README without querying GitHub.

Only the text between the two markers is replaced; everything else is preserved byte for byte.
The snapshot is validated before anything is written, and the README is replaced atomically.
"""

import argparse
import json
import math
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / 'reports/project_progress.json'
README = ROOT / 'README.md'

BEGIN = '<!-- BEGIN: GENERATED_PROJECT_PROGRESS -->'
END = '<!-- END: GENERATED_PROJECT_PROGRESS -->'
PRODUCT_ID = 'DP-001'
SCHEMA_VERSIONS = ('1', '1.0', '1.0.0')
IDENTITY_KEYS = ('snapshot_at', 'run_id', 'source_revision', 'repository', 'project_number')
COUNT_KEYS = ('expected_count', 'matched_count', 'done_count', 'evidence_done_count')
BREAKDOWNS = (('by_status', 'Status'), ('by_phase', 'Phase'), ('by_priority', 'Priority'))
# The line that changes at every collection even when the figures do not.
SOURCE_PREFIX = 'Source: '
RATIO_TOLERANCE = 1e-9
ESCAPES = (
    ('&', '&amp;'),
    ('<', '&lt;'),
    ('>', '&gt;'),
    ('|', '&#124;'),
    ('`', '&#96;'),
    ('\r', ' '),
    ('\n', ' '),
)


class ProgressError(ValueError):
    """The snapshot or the README cannot be used; the README is left untouched."""


def safe(value):
    """Neutralise Markdown and HTML so a value can never break the table or the markers."""
    text = str(value)
    for raw, escaped in ESCAPES:
        text = text.replace(raw, escaped)
    return text


def is_count(value):
    """A non-negative integer; booleans are rejected."""
    return type(value) is int and value >= 0


def need(mapping, key, where):
    if key not in mapping:
        raise ProgressError(f'Missing {where}{key}')
    return mapping[key]


def expected_ratio(part, total):
    return part / total if total else 0.0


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
        ('progress_ratio', expected_ratio(m['done_count'], m['matched_count'])),
        ('evidence_ratio', expected_ratio(m['evidence_done_count'], m['done_count'])),
    )
    for key, expected in ratios:
        value = need(m, key, 'metrics.')
        if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1:
            raise ProgressError(f'Invalid {key}')
        # A zero denominator is the engine's convention to decide; only check real divisions.
        if expected and abs(value - expected) > RATIO_TOLERANCE:
            raise ProgressError(f'{key} does not match its counts')
    for field, _ in BREAKDOWNS:
        values = need(m, field, 'metrics.')
        if not isinstance(values, dict) or not all(is_count(v) for v in values.values()):
            raise ProgressError(f'Invalid {field}')
        if sum(values.values()) != m['matched_count']:
            raise ProgressError(f'Count mismatch: {field}')
    if m['by_status'].get('Done', 0) != m['done_count']:
        raise ProgressError('Count mismatch: done_count')
    return m


def render(dp):
    """Markdown section for a validated snapshot."""
    m = validate(dp)
    done, matched = m['done_count'], m['matched_count']
    evidence = f'{m["evidence_ratio"]:.2%} ({m["evidence_done_count"]}/{done})'
    lines = [
        '### Project Delivery & Governance Metrics',
        '',
        f'**Progress: {m["progress_ratio"]:.2%}**',
        '',
        '| Indicator | Value |',
        '| --- | ---: |',
        f'| Matched / expected | {matched} / {m["expected_count"]} |',
        f'| Done | {done} |',
        f'| Evidence coverage | {evidence} |',
    ]
    for field, title in BREAKDOWNS:
        lines += ['', f'#### {title}', '', f'| {title} | Tickets |', '| --- | ---: |']
        lines += [f'| {safe(k)} | {v} |' for k, v in sorted(m[field].items())]
    source = f'Snapshot: {safe(dp["snapshot_at"])} · Schema: {safe(dp["schema_version"])}'
    lines += ['', f'{SOURCE_PREFIX}{PRODUCT_ID} · {source}', '']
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


def write_atomic(target, payload):
    """Write through a temporary file in the same folder; never leave a partial README."""
    fd, name = tempfile.mkstemp(dir=target.parent, prefix=f'.{target.name}.', suffix='.tmp')
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(payload)
        if target.exists():
            shutil.copymode(target, name)
        os.replace(name, target)
    finally:
        Path(name).unlink(missing_ok=True)


def generate(snapshot, readme, output=None):
    """Regenerate the section. Returns True when a file was written.

    The README is not rewritten when only the snapshot timestamp changed: a scheduled run
    with unchanged figures must not produce a commit.
    """
    try:
        dp = json.loads(snapshot.read_text(encoding='utf-8-sig'))
    except ValueError as exc:
        raise ProgressError(f'Snapshot is not valid JSON ({type(exc).__name__})') from exc
    section = render(dp)
    try:
        original = readme.read_bytes().decode('utf-8')
    except UnicodeDecodeError as exc:
        raise ProgressError('README is not valid UTF-8') from exc
    start, stop = marker_span(original)
    target = output or readme
    if target.resolve() == snapshot.resolve():
        raise ProgressError('Output cannot overwrite snapshot')
    if output is None and stable(original[start:stop]) == stable(section):
        return False
    result = replace_section(original, section).encode('utf-8')
    if target.exists() and target.read_bytes() == result:
        return False
    write_atomic(target, result)
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--snapshot', type=Path, default=SNAPSHOT)
    parser.add_argument('--readme', type=Path, default=README)
    parser.add_argument('--output', type=Path, help='Preview path; leaves README intact')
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
