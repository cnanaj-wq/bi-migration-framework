"""Preflight validation tests: local prerequisites, read-only remote checks and command line."""

import copy
import json
import runpy
import subprocess
import sys

import preflight as pf
import pytest
import yaml

TITLE = 'BI Migration & Data Governance Framework'


def codes(findings):
    return [f.code for f in findings]


def messages(findings):
    return [f.message for f in findings]


@pytest.fixture
def backlog():
    return yaml.safe_load(pf.BACKLOG.read_text(encoding='utf-8-sig'))


@pytest.fixture
def schema():
    return yaml.safe_load(pf.CONTRACT.read_text(encoding='utf-8'))


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = data if isinstance(data, str) else yaml.safe_dump(data, allow_unicode=True)
    path.write_text(text, encoding='utf-8')
    return path


@pytest.fixture
def product(tmp_path, schema):
    """A complete, valid data product folder in a temporary directory."""
    folder = tmp_path / 'product'
    write(folder / 'data_contract.yaml', schema)
    for name in pf.COMPANIONS:
        write(folder / name, {'product_id': 'DP-001'})
    return folder


# --- the real repository must always pass --------------------------------------------


def test_repository_passes_local_preflight():
    assert pf.local_findings('all') == []


@pytest.mark.parametrize('profile', sorted(pf.PROFILES))
def test_every_profile_passes_on_valid_inputs(profile, product):
    assert pf.local_findings(profile, contract=product / 'data_contract.yaml') == []


# --- findings and error ---------------------------------------------------------------


def test_error_lists_every_finding():
    findings = [
        pf.Finding('PF-01', 'a.yaml', 'file not found'),
        pf.Finding('PF-06', 'gh', 'command not found on PATH'),
    ]
    with pytest.raises(pf.PreflightError) as exc:
        pf.ensure(findings)
    assert exc.value.findings == findings
    assert str(exc.value) == (
        'Preflight failed (2 finding(s)):\n'
        '  - [PF-01] a.yaml: file not found\n'
        '  - [PF-06] gh: command not found on PATH'
    )
    assert isinstance(exc.value, ValueError)


def test_ensure_accepts_no_finding():
    assert pf.ensure([]) is None


def test_display_never_exposes_paths_outside_the_repository(tmp_path):
    assert pf.display(pf.BACKLOG) == 'config/project_backlog.yaml'
    assert pf.display(tmp_path / 'private' / 'file.yaml') == 'file.yaml'


# --- PF-01 files ----------------------------------------------------------------------


def test_missing_file(tmp_path):
    assert messages(pf.check_file(tmp_path / 'absent.yaml')) == ['file not found']


def test_directory_instead_of_file(tmp_path):
    assert messages(pf.check_file(tmp_path)) == ['not a regular file']


def test_empty_file(tmp_path):
    assert messages(pf.check_file(write(tmp_path / 'empty.yaml', ''))) == ['file is empty']


def test_inaccessible_file(tmp_path, monkeypatch):
    def deny(self):
        raise PermissionError('denied')

    monkeypatch.setattr(pf.Path, 'exists', deny)
    findings = pf.check_file(tmp_path / 'locked.yaml')
    assert codes(findings) == ['PF-01'] and 'PermissionError' in findings[0].message


# --- PF-02 YAML -----------------------------------------------------------------------


def test_invalid_yaml_reports_position_without_content(tmp_path):
    data, findings = pf.read_yaml(write(tmp_path / 'bad.yaml', 'key: [secret\nother: 1'))
    assert data is None and codes(findings) == ['PF-02']
    assert 'invalid YAML at line' in findings[0].message and 'secret' not in findings[0].message


def test_invalid_yaml_without_position(tmp_path, monkeypatch):
    def broken(text):
        raise yaml.YAMLError('no mark')

    monkeypatch.setattr(pf.yaml, 'safe_load', broken)
    _, findings = pf.read_yaml(write(tmp_path / 'bad.yaml', 'a: 1'))
    assert messages(findings) == ['invalid YAML']


def test_unreadable_encoding(tmp_path):
    path = tmp_path / 'binary.yaml'
    path.write_bytes(b'\xff\xfe\x00bad')
    _, findings = pf.read_yaml(path)
    assert codes(findings) == ['PF-02'] and 'UnicodeDecodeError' in findings[0].message


@pytest.mark.parametrize('text', ['- a\n- b\n', 'just text\n'])
def test_yaml_must_be_a_mapping(tmp_path, text):
    _, findings = pf.read_yaml(write(tmp_path / 'list.yaml', text))
    assert messages(findings) == ['expected a YAML mapping at top level']


# --- PF-03 backlog contract -----------------------------------------------------------


def test_valid_backlog_is_returned(backlog):
    data, findings = pf.check_backlog(pf.BACKLOG)
    assert findings == [] and len(data['issues']) == len(backlog['issues'])


def test_missing_backlog_stops_at_the_file(tmp_path):
    data, findings = pf.check_backlog(tmp_path / 'absent.yaml')
    assert data is None and codes(findings) == ['PF-01']


def test_backlog_violations_are_located_without_values(tmp_path, backlog):
    del backlog['issues'][0]['description']
    backlog['issues'][1]['priority'] = 'URGENT-SECRET'
    data, findings = pf.check_backlog(write(tmp_path / 'backlog.yaml', backlog))
    assert data is None and codes(findings) == ['PF-03', 'PF-03']
    assert findings[0].message.startswith('issues.0.description:')
    assert all('URGENT-SECRET' not in m for m in messages(findings))


def test_graph_violation_has_a_readable_location(tmp_path, backlog):
    backlog['issues'][0]['dependencies'] = ['LAB00-002']
    _, findings = pf.check_backlog(write(tmp_path / 'backlog.yaml', backlog))
    assert codes(findings) == ['PF-03'] and 'Dependency cycle' in findings[0].message
    assert findings[0].message.startswith('backlog:')


def test_many_backlog_violations_are_capped(tmp_path, backlog):
    for issue in backlog['issues'][:15]:
        del issue['description']
    _, findings = pf.check_backlog(write(tmp_path / 'backlog.yaml', backlog))
    assert len(findings) == pf.MAX_CONTRACT_ERRORS + 1
    assert findings[-1].message == '5 more contract violation(s)'


# --- PF-04 data contract --------------------------------------------------------------


def test_missing_contract_stops_at_the_file(tmp_path):
    assert codes(pf.check_contract(tmp_path / 'absent.yaml')) == ['PF-01']


def test_contract_must_be_a_valid_json_schema(tmp_path):
    findings = pf.check_contract(write(tmp_path / 'c.yaml', {'type': 'not-a-type'}))
    assert codes(findings) == ['PF-04'] and 'not a valid JSON Schema' in findings[0].message


@pytest.mark.parametrize(
    'contract',
    [
        {'type': 'object'},
        {'type': 'object', 'properties': {'records': {'type': 'array'}, 'metrics': {}}},
        {'type': 'object', 'properties': {'metrics': {'properties': {'by_status': {}}}}},
    ],
)
def test_contract_must_expose_the_structure_the_engine_reads(tmp_path, contract):
    findings = pf.check_contract(write(tmp_path / 'c.yaml', contract))
    assert codes(findings) == ['PF-04'] * 4
    assert 'properties.records.items is missing' in messages(findings)
    assert 'properties.metrics.properties.by_phase.required is missing' in messages(findings)


def test_contract_reports_only_the_missing_section(tmp_path, schema):
    del schema['properties']['metrics']['properties']['by_priority']['required']
    findings = pf.check_contract(write(tmp_path / 'c.yaml', schema))
    assert messages(findings) == ['properties.metrics.properties.by_priority.required is missing']


# --- PF-05 product descriptors --------------------------------------------------------


def test_missing_descriptors_are_all_reported(tmp_path):
    findings = pf.check_companions(tmp_path)
    assert codes(findings) == ['PF-01'] * len(pf.COMPANIONS)


def test_descriptor_of_another_product_is_rejected(product):
    write(product / 'product.yaml', {'product_id': 'DP-002'})
    findings = pf.check_companions(product)
    assert codes(findings) == ['PF-05'] and findings[0].message == 'product_id must be DP-001'


# --- PF-06 tools ----------------------------------------------------------------------


def test_missing_tools_are_reported():
    findings = pf.check_tools(('git', 'gh'), which=lambda name: None if name == 'gh' else name)
    assert [(f.code, f.target) for f in findings] == [('PF-06', 'gh')]


def test_tools_default_to_the_host_path(monkeypatch):
    monkeypatch.setattr(pf.shutil, 'which', lambda name: None)
    assert codes(pf.check_tools(('git',))) == ['PF-06']


def test_local_findings_accumulate_across_checks(tmp_path, monkeypatch):
    monkeypatch.setattr(pf.shutil, 'which', lambda name: None)
    findings = pf.local_findings('dp001', backlog=tmp_path / 'b.yaml', contract=tmp_path / 'c.yaml')
    assert codes(findings) == ['PF-01'] * 5 + ['PF-06'] * 2


def test_sync_profile_ignores_the_data_product(tmp_path):
    assert pf.local_findings('sync', contract=tmp_path / 'absent.yaml') == []


# --- remote: project checks -----------------------------------------------------------


def select(name, *options):
    return {'id': f'F-{name}', 'name': name, 'options': [{'id': o, 'name': o} for o in options]}


def small_backlog(*statuses):
    issues = [dict(priority='P0', phase='LAB 00', initial_status=s) for s in statuses or ['Todo']]
    return {'project': {'name': TITLE, 'owner': 'cnanaj-wq'}, 'issues': issues}


def board(**overrides):
    fields = {
        'Priority': select('Priority', 'P0', 'P1'),
        'Phase': select('Phase', 'LAB 00'),
        'Status': select('Status', 'Todo', 'In Progress', 'Done'),
        'Requirement ID': {'id': 'F-R', 'name': 'Requirement ID'},
        'Validation Evidence': {'id': 'F-V', 'name': 'Validation Evidence'},
    }
    fields.update(overrides)
    return {k: v for k, v in fields.items() if v is not None}


PROJECT = {'id': 'PID', 'title': TITLE}


def test_matching_project_has_no_finding():
    assert pf.check_project(PROJECT, board(), small_backlog('Todo', 'Backlog', 'Done')) == []


def test_backlog_status_is_used_when_the_board_offers_it():
    fields = board(Status=select('Status', 'Backlog', 'Todo', 'Done'))
    assert pf.check_project(PROJECT, fields, small_backlog('Backlog')) == []
    assert pf.needed_options(small_backlog('Backlog'), {'Backlog'})['Status'] == [
        'Backlog',
        'Done',
        'Todo',
    ]


def test_project_identity_is_checked():
    findings = pf.check_project({'title': 'Another'}, board(), small_backlog())
    assert messages(findings) == ['Project id is missing', 'Project title does not match backlog']


def test_missing_fields_are_all_reported():
    fields = board(Priority=None, **{'Validation Evidence': None})
    findings = pf.check_project(PROJECT, fields, small_backlog())
    assert messages(findings) == ['Missing field: Priority', 'Missing field: Validation Evidence']


def test_select_field_without_options_is_reported():
    fields = board(Phase={'id': 'F-Phase', 'name': 'Phase'})
    findings = pf.check_project(PROJECT, fields, small_backlog())
    assert messages(findings) == ['Field is not a single select: Phase']


def test_missing_options_are_all_reported():
    fields = board(Priority=select('Priority', 'P1'), Status=select('Status', 'Todo'))
    fields['Status']['options'].append('not-a-mapping')
    findings = pf.check_project(PROJECT, fields, small_backlog('In Progress'))
    assert sorted(messages(findings)) == [
        'Unknown option Priority: P0',
        'Unknown option Status: Done',
        'Unknown option Status: In Progress',
    ]


# --- remote: state collection ---------------------------------------------------------


def client(*, user=None, project=None, fields=None, fail=()):
    answers = {
        ('api', 'user'): {'login': 'cnanaj-wq'} if user is None else user,
        ('project', 'view'): PROJECT if project is None else project,
        ('project', 'field-list'): {'fields': list(board().values())} if fields is None else fields,
    }
    calls = []

    def fetch(*args):
        calls.append(args)
        if args[:2] in fail:
            raise fail[args[:2]]
        return answers[args[:2]]

    fetch.calls = calls
    return fetch


def test_remote_state_returns_project_and_fields():
    fetch = client()
    findings, project, fields = pf.remote_state(small_backlog(), 2, fetch)
    assert findings == [] and project == PROJECT and set(fields) == set(board())
    assert [c[:2] for c in fetch.calls] == [
        ('api', 'user'),
        ('project', 'view'),
        ('project', 'field-list'),
    ]
    assert all('cnanaj-wq' in c for c in fetch.calls[1:])


@pytest.mark.parametrize(
    'error',
    [
        subprocess.CalledProcessError(1, ['gh'], output='secret'),
        subprocess.TimeoutExpired(['gh'], 120),
        FileNotFoundError('gh'),
        ValueError('not json'),
    ],
)
def test_authentication_failure_stops_before_reading_the_project(error):
    fetch = client(fail={('api', 'user'): error})
    findings, project, fields = pf.remote_state(small_backlog(), 2, fetch)
    assert codes(findings) == ['PF-10'] and (project, fields) == ({}, {})
    assert type(error).__name__ in findings[0].message and 'secret' not in findings[0].message
    assert len(fetch.calls) == 1


@pytest.mark.parametrize('user', [{}, [], {'login': ''}])
def test_missing_user_is_an_authentication_finding(user):
    findings, _, _ = pf.remote_state(small_backlog(), 2, client(user=user))
    assert messages(findings) == ['no authenticated GitHub user']


def test_project_and_field_failures_are_both_reported():
    error = subprocess.CalledProcessError(1, ['gh'])
    fetch = client(fail={('project', 'view'): error, ('project', 'field-list'): error})
    findings, project, fields = pf.remote_state(small_backlog(), 2, fetch)
    assert codes(findings) == ['PF-11', 'PF-12'] and (project, fields) == ({}, {})


@pytest.mark.parametrize(
    'answers',
    [dict(project=['unexpected']), dict(fields=['unexpected']), dict(fields={'fields': 'x'})],
)
def test_unexpected_responses_are_findings(answers):
    findings, _, _ = pf.remote_state(small_backlog(), 2, client(**answers))
    assert messages(findings) == ['unexpected response from gh']


def test_unnamed_fields_are_ignored():
    listing = {'fields': [*board().values(), {'id': 'x'}, 'not-a-mapping']}
    findings, _, fields = pf.remote_state(small_backlog(), 2, client(fields=listing))
    assert findings == [] and set(fields) == set(board())


def test_remote_state_reports_project_mismatch():
    findings, _, _ = pf.remote_state(small_backlog(), 2, client(project={'id': 'P', 'title': 'X'}))
    assert messages(findings) == ['Project title does not match backlog']


def test_gh_json_is_bounded_and_parsed(monkeypatch):
    seen = {}

    def fake(cmd, **kwargs):
        seen.update(cmd=cmd, **kwargs)
        return '{"login": "me"}'

    monkeypatch.setattr(pf.subprocess, 'check_output', fake)
    assert pf.gh_json('api', 'user') == {'login': 'me'}
    assert seen['cmd'] == ['gh', 'api', 'user'] and seen['timeout'] == pf.GH_TIMEOUT


def test_remote_state_defaults_to_the_gh_client(monkeypatch):
    monkeypatch.setattr(pf, 'gh_json', client())
    assert pf.remote_state(small_backlog(), 2)[0] == []


# --- command line ---------------------------------------------------------------------


def test_cli_passes_locally(capsys):
    assert pf.main(['--profile', 'all']) == 0
    assert capsys.readouterr().out.strip() == 'Preflight PASS | profile=all | checks=local'


def test_cli_runs_remote_checks_and_writes_report(monkeypatch, tmp_path, capsys, backlog):
    seen = {}

    def remote(data, number):
        seen.update(issues=len(data['issues']), number=number)
        return [], PROJECT, {}

    monkeypatch.setattr(pf, 'remote_state', remote)
    report = tmp_path / 'reports' / 'preflight.json'
    assert pf.main(['--remote', '--project', '7', '--report', str(report)]) == 0
    assert seen == dict(issues=len(backlog['issues']), number=7)
    assert json.loads(report.read_text(encoding='utf-8')) == dict(
        status='PASS', remote_checked=True, findings=[]
    )
    assert 'checks=local and remote' in capsys.readouterr().out


def test_cli_reports_remote_findings(monkeypatch, tmp_path, capsys):
    finding = pf.Finding('PF-11', 'GitHub Project 2', 'Project title does not match backlog')
    monkeypatch.setattr(pf, 'remote_state', lambda data, number: ([finding], {}, {}))
    report = tmp_path / 'preflight.json'
    assert pf.main(['--remote', '--report', str(report)]) == 1
    saved = json.loads(report.read_text(encoding='utf-8'))
    assert saved['status'] == 'FAIL' and saved['findings'] == [
        dict(
            code='PF-11', target='GitHub Project 2', message='Project title does not match backlog'
        )
    ]
    assert '[PF-11]' in capsys.readouterr().err


def test_cli_skips_remote_checks_when_local_checks_fail(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(pf, 'BACKLOG', tmp_path / 'absent.yaml')
    monkeypatch.setattr(pf, 'remote_state', lambda *a: pytest.fail('remote must not run'))
    assert pf.main(['--profile', 'sync', '--remote']) == 1
    err = capsys.readouterr().err
    assert 'Remote checks skipped' in err and '[PF-01] absent.yaml: file not found' in err


def test_cli_fails_when_report_cannot_be_written(monkeypatch, tmp_path, capsys):
    def refuse(*args, **kwargs):
        raise PermissionError('denied')

    monkeypatch.setattr(pf, 'write_report', refuse)
    assert pf.main(['--report', str(tmp_path / 'r.json')]) == 1
    assert 'Preflight report not written (PermissionError)' in capsys.readouterr().err


def test_module_entry_point(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['preflight.py', '--help'])
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(pf.__file__, run_name='__main__')
    assert exc.value.code == 0


def test_real_backlog_is_not_modified_by_these_tests(backlog):
    assert copy.deepcopy(backlog) == yaml.safe_load(pf.BACKLOG.read_text(encoding='utf-8-sig'))
