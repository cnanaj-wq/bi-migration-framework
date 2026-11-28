import json
import runpy
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
import run_acceptance as ra
import yaml
from run_acceptance import AcceptanceError

NOW = datetime(2026, 11, 28, 1, 30, tzinfo=UTC)
SHA = 'a' * 40


def automated(key, checks, **extra):
    return dict(id=key, title=f'Title {key}', mode='automated', checks=checks, **extra)


def manual(key, result='NOT_RUN', evidence=()):
    return dict(id=key, title=f'Title {key}', result=result, evidence=list(evidence))


@pytest.fixture
def cases():
    return [
        automated('REC-001', ['lock', 'preflight_local']),
        manual('REC-002'),
        automated('REC-003', ['pytest']),
        manual('REC-004', 'PASS', ['PV signé', 'revue du 28/11']),
    ]


class FakeRun:
    """Stands in for subprocess.run: exit codes per check, optional launch failures."""

    def __init__(self, codes=None, errors=None, dirty='', git=0):
        self.codes, self.errors, self.dirty, self.git = codes or {}, errors or {}, dirty, git
        self.calls = []

    def __call__(self, argv, **options):
        self.calls.append(argv)
        assert options['cwd'] == ra.ROOT and options['timeout'] == ra.TIMEOUT
        if argv[0] == 'git':
            out = f'{SHA}\n' if argv[1] == 'rev-parse' else self.dirty
            return SimpleNamespace(returncode=self.git, stdout=out, stderr='')
        name = next(key for key, command in ra.CHECKS.items() if command == argv)
        if name in self.errors:
            raise self.errors[name]
        return SimpleNamespace(
            returncode=self.codes.get(name, 0), stdout=f'{name} out\n', stderr=None
        )


@pytest.fixture
def pack(tmp_path, monkeypatch, cases):
    """A temporary acceptance pack wired into the module."""
    folder = tmp_path / 'pack'
    folder.mkdir()
    paths = SimpleNamespace(
        cases=folder / 'cases.yaml',
        results=folder / 'results.md',
        anomalies=folder / 'anomalies.md',
        report=folder / 'report.md',
        record=folder / 'run.json',
        journal=folder / 'journal.json',
        image=folder / ra.IMAGE,
        logs=tmp_path / 'logs',
    )
    paths.cases.write_text(yaml.safe_dump(dict(cases=cases), allow_unicode=True), encoding='utf-8')
    paths.results.write_bytes(f'# Head\n\n{ra.BEGIN}\n{ra.END}\n\ntail\n'.encode())
    paths.anomalies.write_bytes(f'# A\n{ra.ANOMALIES_BEGIN}\n{ra.ANOMALIES_END}\nend\n'.encode())
    paths.report.write_bytes(f'# R\n{ra.REPORT_BEGIN}\n{ra.REPORT_END}\nend\n'.encode())
    for name in ('cases', 'results', 'anomalies', 'report', 'record', 'journal', 'logs'):
        monkeypatch.setattr(ra, name.upper(), getattr(paths, name))
    return paths


def texts(svg):
    return [node.text for node in ET.fromstring(svg).iter('{http://www.w3.org/2000/svg}text')]


# --- cases file --------------------------------------------------------------------------


def write_cases(pack, content):
    pack.cases.write_text(yaml.safe_dump(content, allow_unicode=True), encoding='utf-8')
    return pack.cases


def test_valid_cases_are_returned_in_order(pack):
    assert [case['id'] for case in ra.load_cases(pack.cases)] == [
        'REC-001',
        'REC-002',
        'REC-003',
        'REC-004',
    ]


@pytest.mark.parametrize(
    ('content', 'message'),
    [
        ([], 'at least one case'),
        (dict(cases=[]), 'at least one case'),
        (dict(cases=['text']), 'needs an id'),
        (dict(cases=[dict(title='x')]), 'needs an id'),
        (dict(cases=[manual('A'), manual('A')]), 'A: duplicate case'),
        (dict(cases=[dict(id='A', title=' ')]), 'A: missing title'),
        (dict(cases=[dict(manual('A'), mode='magic')]), 'A: unknown mode'),
        (dict(cases=[automated('A', [])]), 'A: checks must name'),
        (dict(cases=[automated('A', ['rm -rf'])]), 'A: checks must name'),
        (dict(cases=[automated('A', 'pytest')]), 'A: checks must name'),
        (dict(cases=[manual('A', 'DONE')]), 'A: unknown result'),
        (dict(cases=[dict(id='A', title='t', result='PASS', evidence='x')]), 'evidence must be'),
        (dict(cases=[manual('A', 'PASS')]), 'A: PASS requires evidence'),
        (dict(cases=[manual('A', 'FAIL')]), 'A: FAIL requires evidence'),
    ],
)
def test_invalid_cases_are_rejected(pack, content, message):
    with pytest.raises(AcceptanceError, match=message):
        ra.load_cases(write_cases(pack, content))


def test_unreadable_yaml_is_rejected(pack):
    pack.cases.write_text('cases: [unclosed', encoding='utf-8')
    with pytest.raises(AcceptanceError, match='not valid YAML'):
        ra.load_cases(pack.cases)


def test_a_yaml_file_cannot_inject_a_command(pack):
    with pytest.raises(AcceptanceError):
        ra.load_cases(write_cases(pack, dict(cases=[automated('A', ['pytest', 'curl evil'])])))
    assert all(isinstance(command, list) for command in ra.CHECKS.values())


# --- run record --------------------------------------------------------------------------


def test_missing_record_is_an_empty_run(pack):
    assert ra.load_record(pack.record) == dict(
        lab='LAB 00', started_at=None, sha=None, dirty=None, cases={}
    )


@pytest.mark.parametrize('content', ['not json', '[]', '{"cases": []}'])
def test_unusable_record_is_rejected(pack, content):
    pack.record.write_text(content, encoding='utf-8')
    with pytest.raises(AcceptanceError, match='Run record'):
        ra.load_record(pack.record)


def test_partial_record_is_completed(pack):
    pack.record.write_text('{"cases": {}, "sha": "abc"}', encoding='utf-8')
    record = ra.load_record(pack.record)
    assert record['sha'] == 'abc' and record['started_at'] is None


# --- execution ---------------------------------------------------------------------------


def execute(cases, run, pack):
    lines = []
    return ra.execute(cases, run, pack.logs, NOW, lines.append), lines


def test_all_checks_pass(cases, pack):
    record, lines = execute(cases, FakeRun(), pack)
    assert record['started_at'] == '2026-11-28T01:30:00Z'
    assert record['sha'] == SHA and record['dirty'] is False
    assert set(record['cases']) == {'REC-001', 'REC-003'}
    assert record['cases']['REC-001'] == dict(
        verdict='PASS',
        checks=[
            dict(name='lock', outcome='PASS', exit_code=0),
            dict(name='preflight_local', outcome='PASS', exit_code=0),
        ],
    )
    assert lines == [
        'REC-001  lock: PASS',
        'REC-001  preflight_local: PASS',
        'REC-003  pytest: PASS',
    ]
    assert (pack.logs / 'pytest.log').read_text(encoding='utf-8') == 'pytest out\n'


def test_a_failing_check_fails_the_case_and_skips_the_rest(cases, pack):
    run = FakeRun(codes={'lock': 3})
    record, _ = execute(cases, run, pack)
    assert record['cases']['REC-001'] == dict(
        verdict='FAIL',
        checks=[
            dict(name='lock', outcome='FAIL', exit_code=3),
            dict(name='preflight_local', outcome='SKIPPED', exit_code=None),
        ],
    )
    assert ra.CHECKS['preflight_local'] not in run.calls
    assert record['cases']['REC-003']['verdict'] == 'PASS'


@pytest.mark.parametrize(
    'error',
    [FileNotFoundError('uv'), subprocess.TimeoutExpired('uv', 1), PermissionError('uv')],
)
def test_a_command_that_cannot_run_blocks_the_case(cases, pack, error):
    record, _ = execute(cases, FakeRun(errors={'lock': error}), pack)
    assert record['cases']['REC-001']['verdict'] == 'BLOCKED'
    assert record['cases']['REC-001']['checks'][0] == dict(
        name='lock', outcome='BLOCKED', exit_code=None
    )
    assert not (pack.logs / 'lock.log').exists()


def test_dirty_working_tree_is_recorded(cases, pack):
    record, _ = execute(cases, FakeRun(dirty=' M README.md\n'), pack)
    assert record['dirty'] is True


def test_unknown_git_state_is_recorded_as_unknown(cases, pack):
    record, _ = execute(cases, FakeRun(git=128), pack)
    assert record['sha'] is None and record['dirty'] is None


def test_every_registered_check_runs_from_the_repository_root():
    assert (ra.ROOT / 'pyproject.toml').is_file()
    for command in ra.CHECKS.values():
        scripts = [part for part in command if part.startswith('scripts/') and part.endswith('.py')]
        assert all((ra.ROOT / script).is_file() for script in scripts)
    assert '--apply' not in sum(ra.CHECKS.values(), [])


# --- verdict resolution ------------------------------------------------------------------


def test_rows_merge_the_run_and_the_manual_verdicts(cases, pack):
    record, _ = execute(cases, FakeRun(codes={'pytest': 1}), pack)
    rows = ra.resolve(cases, record)
    assert [(row['id'], row['mode'], row['verdict']) for row in rows] == [
        ('REC-001', 'automated', 'PASS'),
        ('REC-002', 'manual', 'NOT_RUN'),
        ('REC-003', 'automated', 'FAIL'),
        ('REC-004', 'manual', 'PASS'),
    ]
    assert rows[0]['evidence'] == 'lock: PASS, preflight_local: PASS'
    assert rows[1]['evidence'] == ''
    assert rows[3]['evidence'] == 'PV signé ; revue du 28/11'
    assert ra.counts(rows) == dict(PASS=2, FAIL=1, BLOCKED=0, NOT_RUN=1)
    assert ra.summary(rows) == 'Recette LAB 00 : 2 PASS, 1 FAIL, 0 BLOCKED, 1 NOT RUN.'


def test_automated_cases_are_not_run_until_a_run_is_recorded(cases):
    rows = ra.resolve(cases, ra.empty_record())
    assert [row['verdict'] for row in rows] == ['NOT_RUN', 'NOT_RUN', 'NOT_RUN', 'PASS']


@pytest.mark.parametrize('entry', ['text', dict(verdict='MAYBE')])
def test_a_tampered_record_never_yields_a_verdict(cases, entry):
    record = dict(ra.empty_record(), cases={'REC-001': entry})
    if isinstance(entry, dict):
        with pytest.raises(AcceptanceError, match='REC-001: unknown verdict'):
            ra.resolve(cases, record)
    else:
        assert ra.resolve(cases, record)[0]['verdict'] == 'NOT_RUN'


def test_manual_yaml_verdict_of_an_automated_case_is_ignored(cases):
    cases[0].update(result='PASS', evidence=['déclaré à la main'])
    assert ra.resolve(cases, ra.empty_record())[0]['verdict'] == 'NOT_RUN'


# --- rendering ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ('record', 'expected'),
    [
        (dict(started_at=None, sha=None, dirty=None), 'Aucune exécution automatisée enregistrée.'),
        (
            dict(started_at='2026-11-28T01:30:00Z', sha=SHA, dirty=False),
            'SHA `aaaaaaaaaaaa` · 2026-11-28T01:30:00Z · répertoire de travail propre',
        ),
        (
            dict(started_at='2026-11-28T01:30:00Z', sha=None, dirty=True),
            'SHA inconnu · 2026-11-28T01:30:00Z · répertoire de travail modifié',
        ),
        (
            dict(started_at='2026-11-28T01:30:00Z', sha='abc', dirty=None),
            'SHA `abc` · 2026-11-28T01:30:00Z · état du répertoire inconnu',
        ),
    ],
)
def test_baseline(record, expected):
    assert ra.baseline(record) == expected


def test_dashboard_shows_counters_and_every_case(cases, pack):
    record, _ = execute(cases, FakeRun(errors={'pytest': FileNotFoundError()}), pack)
    rows = ra.resolve(cases, record)
    svg = ra.dashboard(rows, record)
    root = ET.fromstring(svg)
    assert root.get('role') == 'img'
    found = texts(svg)
    assert found[0] == 'LAB 00 — Acceptance Dashboard'
    assert '4 cas de recette · dernière exécution automatisée : 2026-11-28T01:30:00Z' in found
    # Counter tiles: label then value, in the fixed verdict order.
    assert found[2:10] == ['PASS', '2', 'FAIL', '0', 'BLOCKED', '1', 'NOT RUN', '1']
    for expected in ('REC-001', 'Title REC-004', 'Automatisée', 'Humaine'):
        assert expected in found
    assert found.count('BLOCKED') == 2 and found.count('NOT RUN') == 2
    assert ra.STATUS_COLOURS['BLOCKED'] in svg and ra.STATUS_COLOURS['PASS'] in svg


def test_dashboard_before_any_run_and_with_a_failure(cases):
    cases[1] = manual('REC-002', 'FAIL', ['écart constaté'])
    rows = ra.resolve(cases, ra.empty_record())
    svg = ra.dashboard(rows, ra.empty_record())
    assert '4 cas de recette · dernière exécution automatisée : jamais exécutée' in texts(svg)
    assert ra.STATUS_COLOURS['FAIL'] in svg


def test_dashboard_escapes_and_shortens_titles(cases):
    cases[1]['title'] = 'A <b> & title ' + 'x' * 80
    svg = ra.dashboard(ra.resolve(cases, ra.empty_record()), ra.empty_record())
    shortened = next(text for text in texts(svg) if text.startswith('A <b> & title'))
    assert len(shortened) == ra.TITLE_CHARS and shortened.endswith('…')


def test_section_lists_the_cases_with_safe_cells(cases, pack):
    cases[3]['evidence'] = ['a|b', '<script>']
    record, _ = execute(cases, FakeRun(), pack)
    lines = ra.section(ra.resolve(cases, record), record).split('\n')
    assert lines[0] == (
        '![LAB 00 — Acceptance Dashboard](acceptance_dashboard.svg '
        '"Recette LAB 00 : 3 PASS, 0 FAIL, 0 BLOCKED, 1 NOT RUN.")'
    )
    assert lines[2].startswith('**Baseline :** SHA `aaaaaaaaaaaa`')
    assert (
        lines[6] == '| REC-001 | Title REC-001 | — | Automatisée | PASS | '
        'lock: PASS, preflight_local: PASS |'
    )
    assert lines[7] == '| REC-002 | Title REC-002 | — | Humaine | NOT RUN | — |'
    assert (
        lines[9] == '| REC-004 | Title REC-004 | — | Humaine | PASS | a&#124;b ; &lt;script&gt; |'
    )


def test_build_prepares_every_generated_file_and_only_their_blocks(cases, pack):
    rows, outputs = ra.build(cases, ra.empty_record(), [])
    assert len(rows) == 4
    assert set(outputs) == {pack.image, pack.results, pack.anomalies, pack.report}
    results = outputs[pack.results].decode('utf-8')
    assert results.startswith(f'# Head\n\n{ra.BEGIN}\n![LAB 00')
    assert results.endswith(f'|\n{ra.END}\n\ntail\n')
    assert outputs[pack.image].decode('utf-8') == ra.dashboard(rows, ra.empty_record())
    assert outputs[pack.anomalies].decode('utf-8') == (
        f'# A\n{ra.ANOMALIES_BEGIN}\n'
        'Journal : 0 exécution(s) automatisée(s).\n\n'
        'Aucune anomalie détectée par les exécutions automatisées.\n'
        f'{ra.ANOMALIES_END}\nend\n'
    )
    assert outputs[pack.report].decode('utf-8').startswith(f'# R\n{ra.REPORT_BEGIN}\n- Baseline : ')
    # Nothing is written by build itself.
    assert not pack.image.exists()


@pytest.mark.parametrize('name', ['results', 'anomalies', 'report'])
def test_build_rejects_a_file_it_cannot_update(cases, pack, name):
    target = getattr(pack, name)
    target.write_bytes(b'no markers')
    with pytest.raises(ra.gp.ProgressError, match='exactly one marker pair'):
        ra.build(cases, ra.empty_record(), [])
    target.write_bytes(b'\xff\xfe')
    with pytest.raises(AcceptanceError, match=f'{target.name} is not valid UTF-8'):
        ra.build(cases, ra.empty_record(), [])


# --- journal and automatic anomalies -----------------------------------------------------


def journal_of(cases, pack, *runs):
    """Journal entries for successive runs, one minute apart."""
    journal = []
    for minute, run in enumerate(runs):
        record = ra.execute(cases, run, pack.logs, NOW.replace(minute=minute), lambda line: None)
        journal.append(ra.journal_entry(record))
    return journal


def test_journal_entry_records_passed_and_failed_checks(cases, pack):
    (entry,) = journal_of(cases, pack, FakeRun(codes={'lock': 3}))
    assert entry == dict(
        started_at='2026-11-28T01:00:00Z',
        sha=SHA,
        dirty=False,
        passed=[['REC-003', 'pytest']],
        failures=[dict(case='REC-001', name='lock', outcome='FAIL', exit_code=3)],
    )


def test_missing_journal_is_empty(pack):
    assert ra.load_journal(pack.journal) == []


@pytest.mark.parametrize('content', ['not json', '{}'])
def test_unusable_journal_is_rejected(pack, content):
    pack.journal.write_text(content, encoding='utf-8')
    with pytest.raises(AcceptanceError, match='Journal'):
        ra.load_journal(pack.journal)


@pytest.mark.parametrize('journal', [[1], [{}], [dict(started_at='x', failures=[{}], passed=[])]])
def test_tampered_journal_is_rejected(journal):
    with pytest.raises(AcceptanceError, match='Journal has an unexpected structure'):
        ra.anomalies(journal)


def test_no_failure_means_no_anomaly(cases, pack):
    journal = journal_of(cases, pack, FakeRun(), FakeRun())
    assert ra.anomalies(journal) == []
    assert ra.anomaly_section(journal).split('\n')[0] == (
        'Journal : 2 exécution(s) automatisée(s), la dernière le 2026-11-28T01:01:00Z.'
    )


def test_a_failure_is_journalised_with_its_dates(cases, pack):
    failing = FakeRun(codes={'pytest': 1})
    blocked = FakeRun(errors={'lock': FileNotFoundError()})
    journal = journal_of(cases, pack, failing, failing, blocked)
    assert ra.anomalies(journal) == [
        dict(
            id='AUTO-001',
            case='REC-003',
            check='pytest',
            first_seen='2026-11-28T01:00:00Z',
            last_seen='2026-11-28T01:01:00Z',
            occurrences=2,
            outcome='FAIL',
            exit_code=1,
            resolved_at='2026-11-28T01:02:00Z',
        ),
        dict(
            id='AUTO-002',
            case='REC-001',
            check='lock',
            first_seen='2026-11-28T01:02:00Z',
            last_seen='2026-11-28T01:02:00Z',
            occurrences=1,
            outcome='BLOCKED',
            exit_code=None,
            resolved_at=None,
        ),
    ]
    lines = ra.anomaly_section(journal).split('\n')
    assert lines[4] == (
        '| AUTO-001 | REC-003 | pytest | FAIL (code 1) | 2026-11-28T01:00:00Z | '
        '2026-11-28T01:01:00Z | 2 | Résolue le 2026-11-28T01:02:00Z |'
    )
    assert lines[5] == (
        '| AUTO-002 | REC-001 | lock | BLOCKED | 2026-11-28T01:02:00Z | '
        '2026-11-28T01:02:00Z | 1 | Ouverte |'
    )


def test_a_skipped_check_does_not_resolve_an_anomaly(cases, pack):
    # preflight_local fails, then lock fails so preflight_local is skipped: still open.
    journal = journal_of(
        cases, pack, FakeRun(codes={'preflight_local': 1}), FakeRun(codes={'lock': 1})
    )
    by_check = {item['check']: item for item in ra.anomalies(journal)}
    assert by_check['preflight_local']['resolved_at'] is None
    assert by_check['preflight_local']['occurrences'] == 1


def test_an_anomaly_that_comes_back_is_open_again(cases, pack):
    failing = FakeRun(codes={'pytest': 1})
    (item,) = ra.anomalies(journal_of(cases, pack, failing, FakeRun(), failing))
    assert item['resolved_at'] is None and item['occurrences'] == 2
    assert item['first_seen'] == '2026-11-28T01:00:00Z'


# --- acceptance report -------------------------------------------------------------------


def report(cases, pack, *runs):
    journal = journal_of(cases, pack, *runs)
    record = ra.execute(cases, runs[-1], pack.logs, NOW, lambda line: None) if runs else None
    record = record or ra.empty_record()
    rows = ra.resolve(cases, record)
    return ra.report_section(cases, rows, record, journal).split('\n')


def test_report_before_any_run(cases, pack):
    cases[0]['ticket_ids'] = ['LAB00-001']
    assert report(cases, pack) == [
        '- Baseline : Aucune exécution automatisée enregistrée.',
        '- Cas exécutés : 1 / 4',
        '- PASS / FAIL / BLOCKED / NOT RUN : 1 / 0 / 0 / 3',
        '- Tickets dont tous les cas sont PASS : 0 / 1',
        '- Anomalies automatiques ouvertes : 0',
        '- Condition de clôture sans réserve : non remplie (3 cas non exécuté(s) ; '
        'exécution automatisée absente ou hors d’un répertoire de travail propre)',
        '',
    ]


def test_report_counts_tickets_whose_cases_all_pass(cases, pack):
    cases[0]['ticket_ids'] = ['LAB00-001']
    cases[1]['ticket_ids'] = ['LAB00-002']
    cases[2]['ticket_ids'] = ['LAB00-001', 'LAB00-005']
    lines = report(cases, pack, FakeRun(codes={'pytest': 1}))
    assert lines[1] == '- Cas exécutés : 3 / 4'
    assert lines[2] == '- PASS / FAIL / BLOCKED / NOT RUN : 2 / 1 / 0 / 1'
    # LAB00-001 is covered by REC-001 (PASS) and REC-003 (FAIL): not validated.
    assert lines[3] == '- Tickets dont tous les cas sont PASS : 0 / 3'
    assert lines[4] == '- Anomalies automatiques ouvertes : 1'
    assert lines[5].endswith('(1 cas non exécuté(s) ; 1 FAIL, 0 BLOCKED)')


def test_report_allows_closing_only_when_everything_passed_on_a_clean_tree(cases, pack):
    cases[0]['ticket_ids'] = ['LAB00-001']
    cases[1] = dict(manual('REC-002', 'PASS', ['revue']), ticket_ids=['LAB00-002'])
    lines = report(cases, pack, FakeRun())
    assert lines[3] == '- Tickets dont tous les cas sont PASS : 2 / 2 (LAB00-001, LAB00-002)'
    assert lines[5] == '- Condition de clôture sans réserve : remplie'
    dirty = report(cases, pack, FakeRun(dirty=' M x\n'))
    assert dirty[5].startswith('- Condition de clôture sans réserve : non remplie (exécution')


# --- command line ------------------------------------------------------------------------


def test_main_runs_records_and_renders(pack, capsys):
    assert ra.main([], run=FakeRun()) == 0
    out = capsys.readouterr().out
    assert 'REC-001  lock: PASS' in out
    assert out.strip().endswith('Recette LAB 00 : 3 PASS, 0 FAIL, 0 BLOCKED, 1 NOT RUN.')
    record = json.loads(pack.record.read_text(encoding='utf-8'))
    assert record['sha'] == SHA and record['cases']['REC-003']['verdict'] == 'PASS'
    assert (
        '| REC-003 | Title REC-003 | — | Automatisée | PASS | pytest: PASS |'
        in pack.results.read_text(encoding='utf-8')
    )
    assert pack.image.is_file()


@pytest.mark.parametrize(
    'run',
    [FakeRun(codes={'pytest': 1}), FakeRun(errors={'lock': FileNotFoundError()})],
)
def test_main_signals_a_failed_or_blocked_acceptance(pack, run):
    assert ra.main([], run=run) == 1
    assert pack.image.is_file()


def test_render_only_runs_nothing_and_reuses_the_last_run(pack, capsys):
    ra.main([], run=FakeRun())
    recorded = pack.record.read_bytes()
    capsys.readouterr()

    def forbidden(*args, **options):
        raise AssertionError('render-only must not run any command')

    write_cases(
        pack,
        dict(
            cases=[
                automated('REC-001', ['lock', 'preflight_local']),
                manual('REC-002', 'BLOCKED'),
                automated('REC-003', ['pytest']),
                manual('REC-004', 'PASS', ['PV signé']),
            ]
        ),
    )
    assert ra.main(['--render-only'], run=forbidden) == 1
    assert (
        capsys.readouterr().out.strip() == 'Recette LAB 00 : 3 PASS, 0 FAIL, 1 BLOCKED, 0 NOT RUN.'
    )
    assert pack.record.read_bytes() == recorded
    assert '| REC-002 | Title REC-002 | — | Humaine | BLOCKED | — |' in pack.results.read_text(
        encoding='utf-8'
    )


def test_each_run_is_journalised_and_failures_reach_the_register(pack, monkeypatch):
    assert ra.main([], run=FakeRun(codes={'pytest': 1})) == 1
    assert ra.main([], run=FakeRun()) == 0
    journal = json.loads(pack.journal.read_text(encoding='utf-8'))
    assert len(journal) == 2 and journal[0]['failures'][0]['name'] == 'pytest'
    register = pack.anomalies.read_text(encoding='utf-8')
    assert 'Journal : 2 exécution(s) automatisée(s)' in register
    assert '| AUTO-001 | REC-003 | pytest | FAIL (code 1) |' in register
    assert '| Résolue le ' in register
    assert '- Anomalies automatiques ouvertes : 0' in pack.report.read_text(encoding='utf-8')
    monkeypatch.setattr(ra, 'JOURNAL_LIMIT', 2)
    ra.main([], run=FakeRun())
    assert len(json.loads(pack.journal.read_text(encoding='utf-8'))) == 2


def test_a_broken_pack_stops_before_any_check_runs(pack, capsys):
    pack.report.write_bytes(b'no markers')
    run = FakeRun()
    assert ra.main([], run=run) == 2
    assert run.calls == []
    assert not pack.record.exists() and not pack.journal.exists() and not pack.image.exists()
    assert 'exactly one marker pair' in capsys.readouterr().err


def test_render_only_before_any_run(pack):
    assert ra.main(['--render-only']) == 0
    assert not pack.record.exists()
    assert 'Aucune exécution automatisée enregistrée.' in pack.results.read_text(encoding='utf-8')


def test_main_reports_a_bad_pack_without_writing(pack, capsys):
    before = pack.results.read_bytes()
    write_cases(pack, dict(cases=[manual('A', 'PASS')]))
    assert ra.main([], run=FakeRun()) == 2
    assert capsys.readouterr().err.strip() == 'Acceptance failed: A: PASS requires evidence'
    assert pack.results.read_bytes() == before and not pack.record.exists()


def test_main_reports_missing_markers(pack, capsys):
    pack.results.write_bytes(b'no markers')
    assert ra.main(['--render-only']) == 2
    assert 'exactly one marker pair' in capsys.readouterr().err


def test_main_never_prints_a_local_path(pack, tmp_path, capsys):
    pack.cases.unlink()
    assert ra.main(['--render-only']) == 2
    error = capsys.readouterr().err
    assert error.strip() == 'Acceptance failed: file not accessible (FileNotFoundError)'
    assert str(tmp_path) not in error


def test_script_entry_point(pack, monkeypatch):
    # Module constants are rebuilt by run_path, so point the real pack at render-only.
    monkeypatch.setattr(sys, 'argv', ['run_acceptance.py', '--help'])
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_path(ra.__file__, run_name='__main__')
    assert exit_info.value.code == 0


def test_dashboard_separates_automated_and_human_validation(cases, pack):
    cases[1]['acceptance_criteria'] = ['Trois vues intégrées', 'décisions documentées']
    record, _ = execute(cases, FakeRun(), pack)
    rows = ra.resolve(cases, record)
    assert rows[1]['criteria'] == 'Trois vues intégrées ; décisions documentées'
    assert rows[0]['criteria'] == ''
    assert ra.progress(rows, ra.AUTOMATED) == (2, 2)
    assert ra.progress(rows, ra.MANUAL) == (1, 2)
    found = texts(ra.dashboard(rows, record))
    for expected in (
        'Validation automatisée',
        '2 / 2 cas avec verdict',
        'Validation humaine',
        '1 / 2 cas avec verdict',
        'Acceptance criteria',
        'Trois vues intégrées ; décisions documentées',
        ra.NO_CRITERIA,
    ):
        assert expected in found
    assert found.count('Automatisée') == 2 and found.count('Humaine') == 2
    assert '| Trois vues intégrées ; décisions documentées | Humaine |' in ra.section(rows, record)


def test_criteria_that_are_not_a_list_are_ignored(cases):
    cases[1]['acceptance_criteria'] = 'texte libre'
    assert ra.resolve(cases, ra.empty_record())[1]['criteria'] == ''


def test_wrap_keeps_two_lines_and_shortens_the_overflow():
    assert ra.wrap('', 10) == ['']
    assert ra.wrap('un deux', 10) == ['un deux']
    assert ra.wrap('un deux trois', 8) == ['un deux', 'trois']
    assert ra.wrap('aaaa bbbb cccc dddd', 4) == ['aaaa', 'bbb…']
    assert ra.wrap('x' * 12, 10) == ['x' * 9 + '…']
