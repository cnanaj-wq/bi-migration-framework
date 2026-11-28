import json
import os
import runpy
import sys

import generate_progress as gp
import pytest
from generate_progress import BEGIN, END, ProgressError, generate, render, replace_section


@pytest.fixture
def dp():
    return dict(
        product_id='DP-001',
        schema_version='1.0.0',
        snapshot_at='2026-11-28T00:00:00Z',
        run_id='test',
        source_revision='abc',
        repository='test/repo',
        project_number=1,
        records=[{}, {}, {}, {}],
        metrics=dict(
            expected_count=4,
            matched_count=4,
            done_count=2,
            evidence_done_count=1,
            progress_ratio=0.5,
            evidence_ratio=0.5,
            by_status={'Done': 2, 'Todo': 2},
            by_phase={'LAB 00': 3, 'LAB 01': 1},
            by_priority={'P0': 4},
        ),
    )


@pytest.fixture
def files(tmp_path, dp):
    snapshot, readme = tmp_path / 'dp.json', tmp_path / 'README.md'
    snapshot.write_text(json.dumps(dp), encoding='utf-8')
    readme.write_bytes(f'head\n{BEGIN}\n{END}\ntail\n'.encode())
    return snapshot, readme


# --- rendering ---------------------------------------------------------------------------


def test_render_reports_the_figures(dp):
    text = render(dp)
    assert '**Progress: 50.00%**' in text
    assert '| Matched / expected | 4 / 4 |' in text
    assert '| Done | 2 |' in text
    assert '| Evidence coverage | 50.00% (1/2) |' in text
    assert '| LAB 00 | 3 |' in text
    assert 'Source: DP-001 · Snapshot: 2026-11-28T00:00:00Z · Schema: 1.0.0' in text


def test_render_is_deterministic_whatever_the_key_order(dp):
    first = render(dp)
    dp['metrics']['by_status'] = {'Todo': 2, 'Done': 2}
    assert render(dp) == first


def test_render_neutralises_markup_in_labels(dp):
    dp['metrics']['by_phase'] = {'A|B <!-- x --> `c`\n& d': 4}
    text = render(dp)
    assert '| A&#124;B &lt;!-- x --&gt; &#96;c&#96; &amp; d | 4 |' in text


def test_render_cannot_inject_a_marker(dp):
    dp['metrics']['by_phase'] = {END: 4}
    assert END not in render(dp)


def test_render_accepts_an_empty_project(dp):
    dp['records'] = []
    dp['metrics'] = dict(
        expected_count=0,
        matched_count=0,
        done_count=0,
        evidence_done_count=0,
        progress_ratio=0,
        evidence_ratio=1.0,
        by_status={},
        by_phase={},
        by_priority={},
    )
    assert '**Progress: 0.00%**' in render(dp)


# --- snapshot validation -----------------------------------------------------------------


@pytest.mark.parametrize(
    ('key', 'value', 'message'),
    [
        ('product_id', 'DP-002', 'Unexpected product_id'),
        ('schema_version', '999', 'Unsupported schema_version'),
        ('records', {}, 'Invalid records'),
        ('records', [], 'Record count mismatch'),
        ('snapshot_at', '', 'Missing snapshot_at'),
        ('run_id', None, 'Missing run_id'),
        ('metrics', [], 'Invalid metrics'),
    ],
)
def test_invalid_snapshot(dp, key, value, message):
    dp[key] = value
    with pytest.raises(ProgressError, match=message):
        render(dp)


@pytest.mark.parametrize(
    ('key', 'value', 'message'),
    [
        ('done_count', -1, 'Invalid done_count'),
        ('done_count', True, 'Invalid done_count'),
        ('matched_count', 4.0, 'Invalid matched_count'),
        ('done_count', 5, 'Inconsistent counts'),
        ('evidence_done_count', 3, 'Inconsistent counts'),
        ('expected_count', 5, 'Inconsistent counts'),
        ('progress_ratio', 'x', 'Invalid progress_ratio'),
        ('progress_ratio', True, 'Invalid progress_ratio'),
        ('progress_ratio', float('nan'), 'Invalid progress_ratio'),
        ('progress_ratio', 1.5, 'Invalid progress_ratio'),
        ('progress_ratio', 0.9, 'progress_ratio does not match its counts'),
        ('evidence_ratio', 1.0, 'evidence_ratio does not match its counts'),
        ('by_status', [], 'Invalid by_status'),
        ('by_phase', {'LAB 00': -4}, 'Invalid by_phase'),
        ('by_priority', {'P0': True}, 'Invalid by_priority'),
        ('by_priority', {'P0': 3}, 'Count mismatch: by_priority'),
        ('by_status', {'Done': 1, 'Todo': 3}, 'Count mismatch: done_count'),
    ],
)
def test_invalid_metrics(dp, key, value, message):
    dp['metrics'][key] = value
    with pytest.raises(ProgressError, match=message):
        render(dp)


def test_missing_keys_are_named(dp):
    del dp['metrics']['by_phase']
    with pytest.raises(ProgressError, match=r'Missing metrics\.by_phase'):
        render(dp)
    del dp['repository']
    with pytest.raises(ProgressError, match='Missing repository'):
        render(dp)


def test_snapshot_must_be_an_object():
    with pytest.raises(ProgressError, match='JSON object'):
        render([])


# --- marker handling ---------------------------------------------------------------------


@pytest.mark.parametrize(
    'original',
    [
        '',
        f'{BEGIN}\n',
        f'{END}\n{BEGIN}\n',
        f'{BEGIN}\n{BEGIN}\n{END}\n',
        f'{BEGIN}\n{END}\n{END}\n',
        f'{BEGIN}{END}\n',
        f'text {BEGIN}\n{END}\n',
        f'{BEGIN}\n{END}\nmention of `{END}` in prose\n',
    ],
)
def test_bad_markers(original):
    with pytest.raises(ProgressError):
        replace_section(original, 'new')


def test_only_the_section_is_replaced():
    original = f'head\n{BEGIN}\nold\n{END}\ntail'
    assert replace_section(original, 'new\n') == f'head\n{BEGIN}\nnew\n{END}\ntail'


def test_line_endings_and_indentation_are_preserved():
    original = f'head\r\n  {BEGIN}\r\nold\r\n{END}\r\ntail\r\n'
    expected = f'head\r\n  {BEGIN}\r\na\r\nb\r\n{END}\r\ntail\r\n'
    assert replace_section(original, 'a\nb') == expected


def test_begin_marker_on_the_last_line_gets_a_line_break(monkeypatch):
    # Cannot happen with a well-formed pair; the guard keeps the output valid anyway.
    monkeypatch.setattr(gp, 'marker_span', lambda original: (len(original), len(original)))
    assert replace_section(BEGIN, 'new') == f'{BEGIN}\nnew\n'


# --- generation --------------------------------------------------------------------------


def test_generation_is_idempotent(files):
    snapshot, readme = files
    assert generate(snapshot, readme)
    written = readme.read_bytes()
    assert written.startswith(f'head\n{BEGIN}\n### Project Delivery'.encode())
    assert written.endswith(f'\n{END}\ntail\n'.encode())
    assert not generate(snapshot, readme)
    assert readme.read_bytes() == written


def test_preview_leaves_the_readme_intact(files, tmp_path):
    snapshot, readme = files
    before = readme.read_bytes()
    preview = tmp_path / 'preview.md'
    assert generate(snapshot, readme, preview)
    assert readme.read_bytes() == before
    assert b'**Progress: 50.00%**' in preview.read_bytes()
    assert not generate(snapshot, readme, preview)


def test_a_new_timestamp_alone_does_not_rewrite_the_readme(files, dp):
    snapshot, readme = files
    generate(snapshot, readme)
    written = readme.read_bytes()
    dp['snapshot_at'] = '2026-11-29T00:00:00Z'
    snapshot.write_text(json.dumps(dp), encoding='utf-8')
    assert not generate(snapshot, readme)
    assert readme.read_bytes() == written


def test_changed_figures_rewrite_the_readme(files, dp):
    snapshot, readme = files
    generate(snapshot, readme)
    dp['snapshot_at'] = '2026-11-29T00:00:00Z'
    dp['metrics'].update(evidence_done_count=2, evidence_ratio=1.0)
    snapshot.write_text(json.dumps(dp), encoding='utf-8')
    assert generate(snapshot, readme)
    text = readme.read_text(encoding='utf-8')
    assert '100.00% (2/2)' in text
    assert '2026-11-29T00:00:00Z' in text


def test_snapshot_with_bom_and_crlf_readme(files, dp):
    snapshot, readme = files
    snapshot.write_bytes(b'\xef\xbb\xbf' + json.dumps(dp).encode())
    readme.write_bytes(f'head\r\n{BEGIN}\r\n{END}\r\ntail\r\n'.encode())
    assert generate(snapshot, readme)
    assert b'\n' not in readme.read_bytes().replace(b'\r\n', b'')


@pytest.mark.parametrize('content', [b'{}', b'not json', b'\xff\xfe', b'[]'])
def test_unusable_snapshot_preserves_the_readme(files, content):
    snapshot, readme = files
    before = readme.read_bytes()
    snapshot.write_bytes(content)
    with pytest.raises(ProgressError):
        generate(snapshot, readme)
    assert readme.read_bytes() == before


def test_readme_must_be_utf8(files):
    snapshot, readme = files
    readme.write_bytes(b'\xff\xfe')
    with pytest.raises(ProgressError, match='not valid UTF-8'):
        generate(snapshot, readme)


def test_output_cannot_overwrite_the_snapshot(files):
    snapshot, readme = files
    before = snapshot.read_bytes()
    with pytest.raises(ProgressError, match='cannot overwrite snapshot'):
        generate(snapshot, readme, snapshot)
    assert snapshot.read_bytes() == before


def test_failed_write_leaves_no_partial_file(files, monkeypatch):
    snapshot, readme = files
    before = readme.read_bytes()

    def fail(source, target):
        raise OSError('disk full')

    monkeypatch.setattr(gp.os, 'replace', fail)
    with pytest.raises(OSError, match='disk full'):
        generate(snapshot, readme)
    assert readme.read_bytes() == before
    assert sorted(p.name for p in readme.parent.iterdir()) == ['README.md', 'dp.json']


@pytest.mark.skipif(os.name == 'nt', reason='POSIX permissions')
def test_file_mode_is_preserved(files):  # pragma: no cover - not run on Windows
    snapshot, readme = files
    readme.chmod(0o644)
    generate(snapshot, readme)
    assert readme.stat().st_mode & 0o777 == 0o644


# --- command line ------------------------------------------------------------------------


def arguments(files, *extra):
    snapshot, readme = files
    return ['--snapshot', str(snapshot), '--readme', str(readme), *extra]


def test_main_reports_generated_then_unchanged(files, capsys):
    assert gp.main(arguments(files)) == 0
    assert capsys.readouterr().out.strip() == 'README generated'
    assert gp.main(arguments(files)) == 0
    assert capsys.readouterr().out.strip() == 'README unchanged'


def test_main_fails_cleanly_on_a_bad_snapshot(files, capsys):
    files[0].write_text('{}', encoding='utf-8')
    assert gp.main(arguments(files)) == 1
    assert capsys.readouterr().err.strip() == 'README generation failed: Missing product_id'


def test_main_never_prints_a_local_path(files, tmp_path, capsys):
    files[0].unlink()
    assert gp.main(arguments(files)) == 1
    error = capsys.readouterr().err
    assert error.strip() == 'README generation failed: file not accessible (FileNotFoundError)'
    assert str(tmp_path) not in error


def test_defaults_do_not_depend_on_the_working_directory():
    assert gp.SNAPSHOT == gp.ROOT / 'reports/project_progress.json'
    assert gp.README == gp.ROOT / 'README.md'
    assert (gp.ROOT / 'pyproject.toml').is_file()


def test_script_entry_point(files, monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['generate_progress.py', *arguments(files)])
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_path(gp.__file__, run_name='__main__')
    assert exit_info.value.code == 0
