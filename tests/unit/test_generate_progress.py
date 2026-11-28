import json
import os
import runpy
import sys
import xml.etree.ElementTree as ET

import generate_progress as gp
import pytest
from generate_progress import (
    BEGIN,
    END,
    ProgressError,
    dashboard,
    generate,
    render,
    replace_section,
)

ASSETS = ('dp001_dashboard_dark.svg', 'dp001_dashboard_light.svg')


def record(status, phase, priority='P0'):
    return dict(status=status, phase=phase, priority=priority)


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
        records=[
            record('Done', 'LAB 00'),
            record('Done', 'LAB 00'),
            record('Todo', 'LAB 00'),
            record('Todo', 'LAB 01'),
        ],
        metrics=dict(
            expected_count=4,
            matched_count=4,
            done_count=2,
            evidence_done_count=1,
            progress_ratio=0.5,
            evidence_ratio=0.5,
            by_status={'Done': 2, 'Todo': 2, 'Blocked': 0},
            by_phase={'LAB 00': 3, 'LAB 01': 1},
            by_priority={'P0': 4, 'P1': 0},
        ),
    )


@pytest.fixture
def empty(dp):
    dp['records'] = []
    dp['metrics'] = dict(
        expected_count=0,
        matched_count=0,
        done_count=0,
        evidence_done_count=0,
        progress_ratio=None,
        evidence_ratio=None,
        by_status={},
        by_phase={},
        by_priority={},
    )
    return dp


@pytest.fixture
def files(tmp_path, dp):
    snapshot, readme = tmp_path / 'dp.json', tmp_path / 'README.md'
    snapshot.write_text(json.dumps(dp), encoding='utf-8')
    readme.write_bytes(f'head\n{BEGIN}\n{END}\ntail\n'.encode())
    return snapshot, readme


def relabel(dp, key, old, new):
    """Rename a value consistently in the records and in its breakdown."""
    for item in dp['records']:
        if item[key] == old:
            item[key] = new
    breakdown = dp['metrics'][f'by_{key}']
    breakdown[new] = breakdown.pop(old)


def texts(svg):
    return [node.text for node in ET.fromstring(svg).iter('{http://www.w3.org/2000/svg}text')]


# --- README section ----------------------------------------------------------------------


def test_section_shows_the_dashboard_for_both_github_themes(dp):
    text = render(dp)
    assert f'media="(prefers-color-scheme: dark)" srcset="docs/assets/{ASSETS[0]}">' in text
    assert f'<img src="docs/assets/{ASSETS[1]}" alt="Tableau de bord DP-001 : ' in text
    assert 'avancement 50 %, 2/4 tickets terminés, Quality Gate PASS' in text


def test_section_keeps_the_tables_in_a_collapsed_drop_down(dp):
    text = render(dp)
    lines = text.split('\n')
    assert lines[0] == '<picture>' and lines[3] == '</picture>'
    assert lines[5:7] == ['<details>', '<summary>Voir les données en tableau</summary>']
    assert '<details open' not in text
    inside = text[text.index('<details>') : text.index('</details>')]
    for row in (
        '| Avancement global | 50 % |',
        '| Tickets rapprochés / attendus | 4 / 4 |',
        '| Tickets terminés | 2 |',
        '| Evidence coverage | 50 % (1/2) |',
        '| Blocked | 0 |',
        '| LAB 00 | 2 | 3 |',
        '| LAB 01 | 0 | 1 |',
        '| P1 | 0 |',
    ):
        assert row in inside
    assert lines[-3:] == ['', 'Source: DP-001 · Snapshot: 2026-11-28T00:00:00Z · Schema: 1.0.0', '']


def test_table_labels_are_neutralised(dp):
    relabel(dp, 'phase', 'LAB 01', 'A|B <x>')
    assert '| A&#124;B &lt;x&gt; | 0 | 1 |' in render(dp)


def test_dashboard_carries_every_figure_of_the_snapshot(dp):
    found = texts(dashboard(dp, 'light'))
    for title in ('Tickets par statut', 'Tickets par priorité', 'Avancement par phase'):
        assert title in found
    for name in ('Done', 'Todo', 'Blocked', 'P0', 'P1', 'LAB 00', 'LAB 01'):
        assert name in found
    for value in ('50 %', '4/4 tickets rapprochés', '1/2 terminés avec preuve', '2/3', '0/1'):
        assert value in found
    # Status in workflow order (Todo=2, Blocked=0, Done=2), then priority (P0=4, P1=0).
    assert [text for text in found if text.isdigit()] == ['2', '0', '2', '4', '0']


def test_statuses_follow_the_workflow_then_the_alphabet(dp):
    relabel(dp, 'status', 'Todo', 'Zebra')
    dp['records'][2]['status'] = 'Alpha'
    dp['metrics']['by_status'].update(Zebra=1, Alpha=1)
    found = texts(dashboard(dp, 'light'))
    order = [found.index(name) for name in ('Blocked', 'Done', 'Alpha', 'Zebra')]
    assert order == sorted(order)


def test_render_is_deterministic_whatever_the_key_order(dp):
    first = render(dp), dashboard(dp, 'dark')
    dp['metrics']['by_status'] = {'Todo': 2, 'Blocked': 0, 'Done': 2}
    dp['records'].reverse()
    assert (render(dp), dashboard(dp, 'dark')) == first


def test_render_neutralises_markup_in_labels(dp):
    dp['snapshot_at'] = 'A|B <!-- x --> `c`\n& d'
    assert 'Snapshot: A&#124;B &lt;!-- x --&gt; &#96;c&#96; &amp; d · Schema' in render(dp)


def test_render_cannot_inject_a_marker(dp):
    relabel(dp, 'phase', 'LAB 01', END)
    dp['snapshot_at'] = END
    assert END not in render(dp)
    assert END not in dashboard(dp, 'light')


def test_empty_project_shows_no_ratio(empty):
    assert 'avancement —, 0/0 tickets terminés' in render(empty)
    assert texts(dashboard(empty, 'light')).count('—') == 2


@pytest.mark.parametrize(
    ('ratio', 'expected'),
    [(None, '—'), (0, '0 %'), (1, '100 %'), (0.5, '50 %'), (1 / 62, '1,61 %'), (0.105, '10,5 %')],
)
def test_percent(ratio, expected):
    assert gp.percent(ratio) == expected


# --- dashboard image ---------------------------------------------------------------------


@pytest.mark.parametrize('theme', ['light', 'dark'])
def test_dashboard_is_well_formed_and_carries_the_figures(dp, theme):
    svg = dashboard(dp, theme)
    root = ET.fromstring(svg)
    assert root.get('role') == 'img'
    found = texts(svg)
    for expected in ('50 %', 'PASS', '100 %', '2/4 tickets terminés', '2/3', '0/1', 'Blocked'):
        assert expected in found
    assert gp.THEMES[theme]['surface'] in svg
    assert 'Quality Gate PASS' in root.find('{http://www.w3.org/2000/svg}desc').text


def test_dashboard_themes_differ_only_by_colour(dp):
    light, dark = dashboard(dp, 'light'), dashboard(dp, 'dark')
    assert light != dark
    assert texts(light) == texts(dark)


def test_dashboard_carries_no_timestamp(dp):
    assert dp['snapshot_at'] not in dashboard(dp, 'light')
    assert dp['run_id'] not in dashboard(dp, 'light')


def test_dashboard_grows_with_the_number_of_rows(dp):
    short = ET.fromstring(dashboard(dp, 'light')).get('height')
    for index in range(10):
        dp['records'].append(record('Todo', f'LAB {index + 10}'))
        dp['metrics']['by_phase'][f'LAB {index + 10}'] = 1
    dp['metrics'].update(expected_count=14, matched_count=14, progress_ratio=2 / 14)
    dp['metrics']['by_status']['Todo'] = 12
    dp['metrics']['by_priority']['P0'] = 14
    assert int(ET.fromstring(dashboard(dp, 'light')).get('height')) > int(short)


def test_long_labels_are_shortened_and_escaped(dp):
    relabel(dp, 'status', 'Todo', 'A <very> & long status name')
    relabel(dp, 'phase', 'LAB 01', 'Phase with a long name')
    found = texts(dashboard(dp, 'light'))
    assert 'A <very> & lo…' in found
    assert 'Phase wi…' in found


def test_small_values_stay_visible():
    assert gp.scaled(0, 100, 300) == 0
    assert gp.scaled(1, 1000, 300) == 2
    assert gp.scaled(50, 100, 300) == 150


# --- snapshot validation -----------------------------------------------------------------


@pytest.mark.parametrize(
    ('key', 'value', 'message'),
    [
        ('product_id', 'DP-002', 'Unexpected product_id'),
        ('schema_version', '999', 'Unsupported schema_version'),
        ('records', {}, 'Invalid records'),
        ('records', [], 'Record count mismatch'),
        ('records', [1, 2, 3, 4], r'Invalid records\[0\]\.status'),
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
        ('progress_ratio', None, 'Invalid progress_ratio'),
        ('progress_ratio', True, 'Invalid progress_ratio'),
        ('progress_ratio', float('nan'), 'Invalid progress_ratio'),
        ('progress_ratio', 1.5, 'Invalid progress_ratio'),
        ('progress_ratio', 0.9, 'progress_ratio does not match its counts'),
        ('evidence_ratio', 1.0, 'evidence_ratio does not match its counts'),
        ('by_status', [], 'Invalid by_status'),
        ('by_phase', {'LAB 00': -4}, 'Invalid by_phase'),
        ('by_priority', {'P0': True}, 'Invalid by_priority'),
        ('by_priority', {'P0': 3}, 'Count mismatch: by_priority'),
        ('by_phase', {'LAB 00': 2, 'LAB 01': 2}, 'Count mismatch: by_phase'),
        ('done_count', 1, 'Count mismatch: done_count'),
    ],
)
def test_invalid_metrics(dp, key, value, message):
    if (key, value) == ('done_count', 1):
        dp['metrics'].update(progress_ratio=0.25, evidence_ratio=1.0)
    dp['metrics'][key] = value
    with pytest.raises(ProgressError, match=message):
        render(dp)


def test_records_must_carry_every_field(dp):
    del dp['records'][3]['phase']
    with pytest.raises(ProgressError, match=r'Invalid records\[3\]\.phase'):
        render(dp)


def test_empty_project_still_rejects_a_wrong_ratio(empty):
    empty['metrics']['progress_ratio'] = 2
    with pytest.raises(ProgressError, match='Invalid progress_ratio'):
        render(empty)
    empty['metrics']['progress_ratio'] = 0
    assert 'avancement 0 %' in render(empty)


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


def assets(folder):
    return {name: (folder / 'docs/assets' / name) for name in ASSETS}


def test_generation_writes_the_images_and_the_section(files, dp):
    snapshot, readme = files
    assert generate(snapshot, readme)
    written = readme.read_bytes()
    assert written.startswith(f'head\n{BEGIN}\n<picture>'.encode())
    assert written.endswith(f'\n{END}\ntail\n'.encode())
    for name, path in assets(readme.parent).items():
        theme = name.rsplit('_', 1)[1].removesuffix('.svg')
        assert path.read_bytes() == dashboard(dp, theme).encode('utf-8')
        assert b'\r' not in path.read_bytes()


def test_generation_is_idempotent(files):
    snapshot, readme = files
    generate(snapshot, readme)
    before = readme.read_bytes()
    assert not generate(snapshot, readme)
    assert readme.read_bytes() == before


def test_preview_leaves_the_readme_and_its_images_intact(files, tmp_path):
    snapshot, readme = files
    before = readme.read_bytes()
    preview = tmp_path / 'preview' / 'README.md'
    assert generate(snapshot, readme, preview)
    assert readme.read_bytes() == before
    assert not (tmp_path / 'docs').exists()
    assert b'<picture>' in preview.read_bytes()
    assert all(path.is_file() for path in assets(preview.parent).values())
    assert not generate(snapshot, readme, preview)


def test_a_new_timestamp_alone_rewrites_nothing(files, dp):
    snapshot, readme = files
    generate(snapshot, readme)
    written = readme.read_bytes()
    dp['snapshot_at'] = '2026-11-29T00:00:00Z'
    snapshot.write_text(json.dumps(dp), encoding='utf-8')
    assert not generate(snapshot, readme)
    assert readme.read_bytes() == written


def test_changed_figures_rewrite_the_readme_and_the_images(files, dp):
    snapshot, readme = files
    generate(snapshot, readme)
    images = {name: path.read_bytes() for name, path in assets(readme.parent).items()}
    dp['snapshot_at'] = '2026-11-29T00:00:00Z'
    dp['metrics'].update(evidence_done_count=2, evidence_ratio=1.0)
    snapshot.write_text(json.dumps(dp), encoding='utf-8')
    assert generate(snapshot, readme)
    text = readme.read_text(encoding='utf-8')
    assert 'evidence coverage 100 %' in text
    assert '2026-11-29T00:00:00Z' in text
    for name, path in assets(readme.parent).items():
        assert path.read_bytes() != images[name]


def test_a_missing_image_is_restored_without_touching_the_readme(files):
    snapshot, readme = files
    generate(snapshot, readme)
    written = readme.read_bytes()
    lost = assets(readme.parent)[ASSETS[0]]
    lost.unlink()
    assert generate(snapshot, readme)
    assert lost.is_file()
    assert readme.read_bytes() == written


def test_snapshot_with_bom_and_crlf_readme(files, dp):
    snapshot, readme = files
    snapshot.write_bytes(b'\xef\xbb\xbf' + json.dumps(dp).encode())
    readme.write_bytes(f'head\r\n{BEGIN}\r\n{END}\r\ntail\r\n'.encode())
    assert generate(snapshot, readme)
    assert b'\n' not in readme.read_bytes().replace(b'\r\n', b'')


@pytest.mark.parametrize('content', [b'{}', b'not json', b'\xff\xfe', b'[]'])
def test_unusable_snapshot_writes_nothing(files, content):
    snapshot, readme = files
    before = readme.read_bytes()
    snapshot.write_bytes(content)
    with pytest.raises(ProgressError):
        generate(snapshot, readme)
    assert readme.read_bytes() == before
    assert not (readme.parent / 'docs').exists()


def test_bad_readme_writes_nothing(files):
    snapshot, readme = files
    readme.write_bytes(b'no markers')
    with pytest.raises(ProgressError, match='exactly one marker pair'):
        generate(snapshot, readme)
    assert not (readme.parent / 'docs').exists()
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
    assert list((readme.parent / 'docs/assets').iterdir()) == []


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
