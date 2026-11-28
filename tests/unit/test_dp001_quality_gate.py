"""DP-001 quality gate, collection and command-line tests; no network, no repository writes."""

import copy
import json
import runpy
import subprocess
import sys

import dp001_engine as dp
import pytest
import yaml
from dp001_engine import QualityError

REPO = 'cnanaj-wq/bi-migration-framework'
REVISION = 'a' * 40


@pytest.fixture(scope='module')
def schema():
    return yaml.safe_load(dp.CONTRACT.read_text(encoding='utf-8'))


def task(key='LAB00-001'):
    return dict(
        id=key,
        title='Test',
        description='Description',
        phase='LAB 00',
        priority='P0',
        requirement_ids=['FR-001-01'],
    )


def issue(number=1, key='LAB00-001', **changes):
    base = dict(
        number=number,
        node_id=f'I{number}',
        state='closed',
        title=f'[{key}] Test',
        body=f'<!-- backlog-id:{key} -->\n\n## Description\nDescription',
    )
    return {**base, **changes}


def item(node_id='I1', **changes):
    values = {
        'Status': 'Done',
        'Phase': 'LAB 00',
        'Priority': 'P0',
        'Requirement ID': 'FR-001-01',
        'Validation Evidence': 'test',
    }
    content = dict(id=node_id, __typename='Issue', repository=dict(nameWithOwner=REPO))
    return {**dict(content=content, values=values), **changes}


def backlog(*tasks):
    project = dict(owner='cnanaj-wq', repository='bi-migration-framework')
    return dict(project=project, issues=list(tasks) or [task()])


def build(schema, *, data=None, issues=None, items=None):
    return dp.build_snapshot(
        data or backlog(), issues or [issue()], items or [item()], schema, REVISION
    )


# --- subprocess wrappers --------------------------------------------------------------


def test_command_runs_in_repository_with_timeout(monkeypatch):
    seen = {}

    def fake(args, **kwargs):
        seen.update(args=args, **kwargs)
        return 'out'

    monkeypatch.setattr(dp.subprocess, 'check_output', fake)
    assert dp.command('git', 'status') == 'out'
    assert seen['args'] == ('git', 'status')
    assert seen['cwd'] == dp.ROOT and seen['timeout'] == 120


def test_gh_parses_json(monkeypatch):
    monkeypatch.setattr(dp, 'command', lambda *args: json.dumps({'args': list(args)}))
    assert dp.gh('api', 'user') == {'args': ['gh', 'api', 'user']}


# --- backlog loading (DQ-01) ----------------------------------------------------------


def valid_backlog():
    return yaml.safe_load(dp.BACKLOG.read_text(encoding='utf-8-sig'))


def git(committed):
    def fake(*args):
        return REVISION + '\n' if args[1] == 'rev-parse' else yaml.safe_dump(committed)

    return fake


def test_load_backlog_returns_validated_committed_version(monkeypatch):
    monkeypatch.setattr(dp, 'command', git(valid_backlog()))
    data, revision = dp.load_backlog()
    assert revision == REVISION and len(data['issues']) == len(valid_backlog()['issues'])


def test_load_backlog_rejects_uncommitted_changes(monkeypatch):
    committed = valid_backlog()
    committed['project']['version'] = 'other'
    monkeypatch.setattr(dp, 'command', git(committed))
    with pytest.raises(QualityError, match='DQ-01'):
        dp.load_backlog()


# --- project collection (DQ-04) -------------------------------------------------------


def page(nodes, *, count=None, more=False, cursor=None, errors=None):
    info = {'hasNextPage': more, 'endCursor': cursor}
    total = len(nodes) if count is None else count
    payload = {'data': {'node': {'items': {'totalCount': total, 'nodes': nodes, 'pageInfo': info}}}}
    if errors:
        payload['errors'] = errors
    return payload


def node(key, *values, more_values=False):
    return {
        'id': key,
        'fieldValues': {'pageInfo': {'hasNextPage': more_values}, 'nodes': list(values)},
    }


def fetcher(*pages):
    calls = []
    queue = iter(pages)

    def fetch(*args):
        calls.append(args)
        return next(queue)

    fetch.calls = calls
    return fetch


def test_collect_project_reads_field_values_and_follows_cursor():
    text = {'text': 'FR-001-01', 'field': {'name': 'Requirement ID'}}
    choice = {'name': 'Done', 'field': {'name': 'Status'}}
    fetch = fetcher(
        page(
            [node('a', text, choice, {'text': 'x', 'field': {}}, None)],
            count=2,
            more=True,
            cursor='c1',
        ),
        page([node('b')], count=2),
    )
    nodes = dp.collect_project('PID', fetch)
    assert nodes[0]['values'] == {'Requirement ID': 'FR-001-01', 'Status': 'Done'}
    assert 'cursor=c1' not in fetch.calls[0] and 'cursor=c1' in fetch.calls[1]


@pytest.mark.parametrize(
    ('pages', 'message'),
    [
        ([page([], errors=[{'message': 'boom'}])], 'GraphQL errors'),
        (
            [page([node('a')], count=3, more=True, cursor='c1'), page([node('b')], count=2)],
            'count changed',
        ),
        (
            [page([node('a')], count=2, more=True, cursor='c1'), page([node('a')], count=2)],
            'duplicate item',
        ),
        ([page([node('a', more_values=True)])], 'incomplete field values'),
        ([page([node('a')], count=2)], 'incomplete project pagination'),
        ([page([node('a')], count=2, more=True, cursor=None)], 'invalid cursor'),
        (
            [
                page([node('a')], count=3, more=True, cursor='c1'),
                page([node('b')], count=3, more=True, cursor='c1'),
            ],
            'invalid cursor',
        ),
    ],
)
def test_collect_project_blocks_unreliable_pagination(pages, message):
    with pytest.raises(QualityError, match=f'DQ-04: .*{message}'):
        dp.collect_project('PID', fetcher(*pages))


def remote(title='Project', issues=None):
    def fake(*args):
        if args[:2] == ('project', 'view'):
            return {'title': title, 'id': 'PID'}
        if args[:2] == ('api', '--paginate'):
            return [[issue(), {'number': 9, 'pull_request': {}}]] if issues is None else issues
        return page([node('a')])

    return fake


def test_collect_remote_filters_pull_requests(monkeypatch):
    monkeypatch.setattr(dp, 'gh', remote())
    issues, items = dp.collect_remote({'project': {'name': 'Project'}})
    assert [i['number'] for i in issues] == [1] and len(items) == 1


def test_collect_remote_rejects_unexpected_project(monkeypatch):
    monkeypatch.setattr(dp, 'gh', remote(title='Another'))
    with pytest.raises(QualityError, match='DQ-03: unexpected project title'):
        dp.collect_remote({'project': {'name': 'Project'}})


@pytest.mark.parametrize('payload', [{'message': 'Not Found'}, [{'number': 1}]])
def test_collect_remote_rejects_malformed_issue_pages(monkeypatch, payload):
    monkeypatch.setattr(dp, 'gh', remote(issues=payload))
    with pytest.raises(QualityError, match='DQ-04: invalid issues pagination'):
        dp.collect_remote({'project': {'name': 'Project'}})


# --- snapshot rules (DQ-02, DQ-03, DQ-05, DQ-06) --------------------------------------


def test_duplicate_backlog_identity_is_blocking(schema):
    with pytest.raises(QualityError, match='DQ-02: duplicate backlog identity'):
        build(schema, data=backlog(task(), task()))


def test_unauthorized_repository_is_blocking(schema):
    data = backlog()
    data['project']['repository'] = 'another'
    with pytest.raises(QualityError, match='DQ-03: unauthorized repository'):
        build(schema, data=data)


def test_duplicate_issue_number_is_blocking(schema):
    with pytest.raises(QualityError, match='DQ-02: duplicate issue number'):
        build(schema, issues=[issue(), issue()])


@pytest.mark.parametrize(
    'changes',
    [
        dict(body='<!-- backlog-id:LAB00-001 --><!-- backlog-id:LAB00-001 -->'),
        dict(body='<!-- backlog-id:LAB00-002 -->'),  # title and marker disagree
        dict(body=None),  # known title without any marker
    ],
)
def test_ambiguous_issue_identity_is_blocking(schema, changes):
    with pytest.raises(QualityError, match='DQ-03: ambiguous issue identity'):
        build(schema, issues=[issue(**changes)])


def test_out_of_scope_issues_and_items_are_excluded_with_warnings(schema):
    stranger = issue(2, title='Autre sujet', body='Sans marqueur')
    unknown = issue(3, key='LAB99-999')
    draft = item(content=None)
    foreign = item('I9')
    foreign['content']['repository'] = dict(nameWithOwner='other/repo')
    snapshot, warnings = build(
        schema, issues=[issue(), stranger, unknown], items=[item(), item('I2'), draft, foreign]
    )
    assert [r['backlog_id'] for r in snapshot['records']] == ['LAB00-001']
    assert warnings.count('DQ-03: out-of-scope issue excluded') == 2
    assert warnings.count('DQ-03: out-of-scope project item excluded') == 2
    assert 'DQ-03: additional project issues excluded' in warnings


def test_duplicate_project_membership_is_blocking(schema):
    with pytest.raises(QualityError, match='DQ-02: duplicate project membership'):
        build(schema, items=[item(), item()])


def test_missing_issue_is_blocking(schema):
    with pytest.raises(QualityError, match='DQ-03: missing issue or membership for LAB00-002'):
        build(schema, data=backlog(task(), task('LAB00-002')))


@pytest.mark.parametrize('value', ['', None, 'not-a-requirement', 'FR-001-01, bad id'])
def test_invalid_requirements_are_blocking(schema, value):
    record = item()
    record['values']['Requirement ID'] = value
    with pytest.raises(QualityError, match='DQ-05: invalid requirements'):
        build(schema, items=[record])


@pytest.mark.parametrize(
    'changes',
    [
        dict(title='[LAB00-001] Renamed'),
        dict(body='<!-- backlog-id:LAB00-001 -->\n\n## Description\nChanged'),
        dict(body='<!-- backlog-id:LAB00-001 -->'),  # description section removed
    ],
)
def test_issue_text_drift_is_reported_not_blocking(schema, changes):
    _, warnings = build(schema, issues=[issue(**changes)])
    assert warnings == ['DQ-06: metadata drift LAB00-001']


def test_progress_ratios_are_null_without_done_work(schema):
    record = item()
    record['values'].update({'Status': 'Todo', 'Validation Evidence': None})
    snapshot, _ = build(schema, issues=[issue(state='open')], items=[record])
    assert snapshot['metrics']['progress_ratio'] == 0
    assert snapshot['metrics']['evidence_ratio'] is None
    assert dp.metrics_for([], 0, schema)['progress_ratio'] is None


# --- snapshot validation (DQ-01, DQ-02, DQ-09) ----------------------------------------


def test_snapshot_outside_contract_is_rejected(schema):
    snapshot, _ = build(schema)
    snapshot['product_id'] = 'DP-999'
    with pytest.raises(QualityError, match='DQ-01/09'):
        dp.validate_snapshot(snapshot, schema)


@pytest.mark.parametrize('key', ['backlog_id', 'issue_number'])
def test_duplicate_snapshot_identity_is_rejected(schema, key):
    snapshot, _ = build(schema)
    twin = copy.deepcopy(snapshot['records'][0])
    other = 'issue_number' if key == 'backlog_id' else 'backlog_id'
    twin[other] = 2 if other == 'issue_number' else 'LAB00-002'
    snapshot['records'].append(twin)
    with pytest.raises(QualityError, match='DQ-02: duplicate snapshot identity'):
        dp.validate_snapshot(snapshot, schema)


# --- atomic publication ---------------------------------------------------------------


def test_atomic_write_leaves_nothing_when_temp_file_cannot_be_created(tmp_path, monkeypatch):
    def refuse(**kwargs):
        raise OSError('disk full')

    monkeypatch.setattr(dp.tempfile, 'NamedTemporaryFile', refuse)
    with pytest.raises(OSError, match='disk full'):
        dp.atomic_json(tmp_path / 'out' / 'snapshot.json', {'value': 1})
    assert list((tmp_path / 'out').iterdir()) == []


# --- command line ---------------------------------------------------------------------


@pytest.fixture
def engine(monkeypatch, tmp_path, schema):
    """Point every output at a temporary folder and replace the remote collection."""
    monkeypatch.setattr(dp, 'ROOT', tmp_path)
    monkeypatch.setattr(dp, 'load_backlog', lambda: (backlog(), REVISION))
    monkeypatch.setattr(dp, 'collect_remote', lambda data: ([issue()], [item()]))
    monkeypatch.setattr(dp.preflight, 'remote_state', lambda *args: ([], {}, {}))
    return tmp_path / 'reports'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def test_main_passes_without_publishing(engine, capsys):
    assert dp.main([]) == 0
    report = read(engine / 'dp001_quality.json')
    assert report['status'] == 'PASS' and report['published'] is False
    assert not (engine / 'project_progress.json').exists()
    assert 'Quality Gate PASS | warnings=0 | published=False' in capsys.readouterr().out


def test_main_publishes_snapshot_on_request(engine):
    assert dp.main(['--publish']) == 0
    snapshot = read(engine / 'project_progress.json')
    assert snapshot['product_id'] == 'DP-001' and len(snapshot['records']) == 1
    assert read(engine / 'dp001_quality.json')['published'] is True


def test_main_reports_quality_failure_without_publishing(engine, monkeypatch, caplog):
    monkeypatch.setattr(dp, 'collect_remote', lambda data: ([], []))
    assert dp.main(['--publish']) == 1
    report = read(engine / 'dp001_quality.json')
    assert report == dict(
        status='FAIL', published=False, reason='DQ-03: missing issue or membership for LAB00-001'
    )
    assert not (engine / 'project_progress.json').exists()
    assert 'Quality Gate FAIL' in caplog.text


def test_main_hides_details_of_unexpected_errors(engine, monkeypatch, caplog):
    def leak(data):
        raise subprocess.CalledProcessError(1, ['gh', 'api'], output='secret payload')

    monkeypatch.setattr(dp, 'collect_remote', leak)
    assert dp.main([]) == 1
    assert read(engine / 'dp001_quality.json')['reason'] == 'CalledProcessError'
    assert 'secret payload' not in caplog.text


def test_main_fails_cleanly_when_contract_is_missing(engine, monkeypatch, tmp_path):
    monkeypatch.setattr(dp, 'CONTRACT', tmp_path / 'missing.yaml')
    assert dp.main([]) == 1
    report = read(engine / 'dp001_quality.json')
    assert report['status'] == 'FAIL' and report['published'] is False
    # One clear preflight report instead of a bare exception name.
    assert '[PF-01] missing.yaml: file not found' in report['reason']


def test_module_entry_point(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['dp001_engine.py', '--help'])
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(dp.__file__, run_name='__main__')
    assert exc.value.code == 0


def test_main_stops_on_remote_preflight_findings(engine, monkeypatch):
    finding = dp.preflight.Finding('PF-10', 'GitHub authentication', 'gh call failed')
    monkeypatch.setattr(dp.preflight, 'remote_state', lambda *args: ([finding], {}, {}))
    monkeypatch.setattr(dp, 'collect_remote', lambda data: pytest.fail('must not collect'))
    assert dp.main(['--publish']) == 1
    assert '[PF-10] GitHub authentication' in read(engine / 'dp001_quality.json')['reason']
    assert not (engine / 'project_progress.json').exists()


def test_outputs_are_announced_and_recorded(engine, capsys):
    assert dp.main(['--publish']) == 0
    out = capsys.readouterr().out
    assert 'Snapshot: reports/project_progress.json' in out
    assert 'Quality report: reports/dp001_quality.json' in out
    assert read(engine / 'dp001_quality.json')['snapshot_path'] == dp.SNAPSHOT_PATH
    assert dp.main([]) == 0
    assert 'Snapshot: not published' in capsys.readouterr().out
    assert read(engine / 'dp001_quality.json')['snapshot_path'] is None


def test_snapshot_location_matches_product_declaration():
    product = yaml.safe_load((dp.CONTRACT.parent / 'product.yaml').read_text(encoding='utf-8'))
    declared = {i['name']: i.get('path') for i in product['interfaces']}
    assert declared['JSON'] == dp.SNAPSHOT_PATH
