"""Orchestration tests for sync_github_issues against an in-memory GitHub; no network."""

import json
import runpy
import subprocess
import sys

import pytest
import sync_github_issues as sync
import yaml

OWNER = 'cnanaj-wq'
REPO = 'cnanaj-wq/bi-migration-framework'
TITLE = 'BI Migration & Data Governance Framework'


def task(key, *, status='Backlog', evidence=(), priority='P1', dependencies=()):
    return {
        'id': key,
        'title': f'Ticket {key}',
        'phase': f'LAB {key[3:5]}',
        'priority': priority,
        'initial_status': status,
        'requirement_ids': ['FR-001-01'],
        'description': f'Description {key}',
        'acceptance_criteria': ['Critère vérifiable'],
        'validation_evidence': list(evidence),
        'business_value': 'Valeur',
        'tags': ['foundation'],
        'dependencies': list(dependencies),
    }


def backlog(*tasks, name=TITLE):
    project = {
        'name': name,
        'owner': OWNER,
        'repository': 'bi-migration-framework',
        'version': '0.1.0',
        'description': 'Description',
        'business_value': 'Valeur',
        'schema_version': '1.0',
    }
    return {'project': project, 'issues': list(tasks)}


def select(name, *options):
    return {
        'id': f'F-{name}',
        'name': name,
        'options': [{'id': f'O-{name}-{o}', 'name': o} for o in options],
    }


DEFAULT_FIELDS = (
    select('Priority', 'P0', 'P1', 'P2'),
    select('Phase', 'LAB 00', 'LAB 01'),
    select('Status', 'Todo', 'In Progress', 'Done'),
    {'id': 'F-Requirement ID', 'name': 'Requirement ID'},
    {'id': 'F-Validation Evidence', 'name': 'Validation Evidence'},
)


class FakeGitHub:
    """Stateful stand-in for the gh CLI: answers reads and records every write."""

    def __init__(self, *, title=TITLE, fields=DEFAULT_FIELDS, default_status='Todo'):
        self.title = title
        self.fields = [dict(f) for f in fields]
        self.default_status = default_status
        self.issues = []
        self.items = []
        self.writes = []

    def add_issue(self, key, *, state='open', marker=True, title=None, body=None):
        number = len(self.issues) + 1
        if body is None:
            body = f'<!-- backlog-id:{key} -->' if marker else 'Sans marqueur'
        issue = {
            'number': number,
            'node_id': f'I{number}',
            'state': state,
            'title': title or f'[{key}] Ticket {key}',
            'body': body,
            'html_url': f'https://github.com/{REPO}/issues/{number}',
        }
        self.issues.append(issue)
        return issue

    def link(self, issue, **values):
        item = {'id': f'PVTI{len(self.items) + 1}', 'issue': issue['node_id'], 'values': values}
        self.items.append(item)
        return item

    def page(self):
        nodes = []
        for item in self.items:
            values = [{'name': v, 'field': {'name': k}} for k, v in item['values'].items()]
            nodes.append(
                {
                    'id': item['id'],
                    'content': {'id': item['issue']},
                    'fieldValues': {'pageInfo': {'hasNextPage': False}, 'nodes': values},
                }
            )
        info = {'hasNextPage': False, 'endCursor': None}
        return {'data': {'node': {'items': {'pageInfo': info, 'nodes': nodes}}}}

    def __call__(self, *args):
        head = args[:2]
        if head == ('api', 'user'):
            return json.dumps({'login': OWNER})
        if head == ('project', 'field-list'):
            return json.dumps({'fields': self.fields})
        if head == ('project', 'view'):
            return json.dumps({'title': self.title, 'id': 'PID'})
        if head == ('api', '--paginate'):
            return json.dumps([self.issues, [{'number': 99, 'pull_request': {}, 'body': ''}]])
        if head == ('api', 'graphql'):
            return json.dumps(self.page())
        self.writes.append(args)
        if head == ('issue', 'create'):
            options = dict(zip(args[2::2], args[3::2], strict=True))
            issue = self.add_issue('NEW', title=options['--title'], body=options['--body'])
            return issue['html_url']
        if head == ('project', 'item-add'):
            url = args[args.index('--url') + 1]
            issue = next(i for i in self.issues if i['html_url'] == url)
            return json.dumps({'id': self.link(issue, Status=self.default_status)['id']})
        if head == ('project', 'item-edit'):
            options = dict(zip(args[2::2], args[3::2], strict=True))
            item = next(i for i in self.items if i['id'] == options['--id'])
            field = next(f for f in self.fields if f['id'] == options['--field-id'])
            if '--text' in options:
                item['values'][field['name']] = options['--text']
            else:
                chosen = options['--single-select-option-id']
                item['values'][field['name']] = next(
                    o['name'] for o in field['options'] if o['id'] == chosen
                )
            return ''
        if head == ('issue', 'close'):
            next(i for i in self.issues if i['html_url'] == args[2])['state'] = 'closed'
            return ''
        raise AssertionError(f'Unexpected gh call: {args}')

    def written(self, *head):
        return [w for w in self.writes if w[: len(head)] == head]


@pytest.fixture
def run(monkeypatch, tmp_path, capsys):
    """Run main() against a temporary backlog and a fake GitHub; return captured stdout."""

    def _run(data, github, *argv):
        path = tmp_path / 'backlog.yaml'
        path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding='utf-8')
        monkeypatch.setattr(sync, 'BACKLOG', path)
        monkeypatch.setattr(sync, 'gh', github)
        monkeypatch.setattr(sync.time, 'sleep', lambda _delay: None)
        sync.main(['--project', '2', *argv])
        return capsys.readouterr().out

    return _run


# --- gh wrapper -----------------------------------------------------------------------


def test_gh_strips_output_and_sets_timeout(monkeypatch):
    seen = {}

    def fake(cmd, **kwargs):
        seen.update(cmd=cmd, **kwargs)
        return ' value \n'

    monkeypatch.setattr(sync.subprocess, 'check_output', fake)
    assert sync.gh('api', 'user') == 'value'
    assert seen['cmd'] == ['gh', 'api', 'user']
    assert seen['timeout'] == sync.GH_TIMEOUT and seen['encoding'] == 'utf-8'


# --- project_items --------------------------------------------------------------------


def graphql_page(nodes, *, more=False, cursor=None, errors=None):
    info = {'hasNextPage': more, 'endCursor': cursor}
    payload = {'data': {'node': {'items': {'pageInfo': info, 'nodes': nodes}}}}
    if errors:
        payload['errors'] = errors
    return json.dumps(payload)


def node(item_id, issue_id, *values, more_values=False):
    return {
        'id': item_id,
        'content': {'id': issue_id} if issue_id else None,
        'fieldValues': {'pageInfo': {'hasNextPage': more_values}, 'nodes': list(values)},
    }


def serve(monkeypatch, *pages):
    calls = []
    queue = iter(pages)

    def fake(*args):
        calls.append(args)
        return next(queue)

    monkeypatch.setattr(sync, 'gh', fake)
    return calls


def test_project_items_reads_values_and_paginates(monkeypatch):
    text = {'text': 'FR-001-01', 'field': {'name': 'Requirement ID'}}
    choice = {'name': 'P0', 'field': {'name': 'Priority'}}
    unnamed = {'text': 'ignored', 'field': {}}
    first = graphql_page([node('A', 'I1', text, choice, unnamed, None)], more=True, cursor='c1')
    second = graphql_page([node('DRAFT', None), node('B', 'I2')])
    calls = serve(monkeypatch, first, second)
    items = sync.project_items('PID')
    assert items['I1']['values'] == {'Requirement ID': 'FR-001-01', 'Priority': 'P0'}
    assert list(items) == ['I1', 'I2']
    assert 'cursor=c1' not in calls[0] and 'cursor=c1' in calls[1]


def test_project_items_rejects_graphql_errors(monkeypatch):
    serve(monkeypatch, graphql_page([], errors=[{'message': 'boom'}]))
    with pytest.raises(ValueError, match='GraphQL errors'):
        sync.project_items('PID')


def test_project_items_rejects_truncated_field_values(monkeypatch):
    serve(monkeypatch, graphql_page([node('A', 'I1', more_values=True)]))
    with pytest.raises(ValueError, match='Too many field values'):
        sync.project_items('PID')


def test_project_items_rejects_duplicate_membership(monkeypatch):
    serve(monkeypatch, graphql_page([node('A', 'I1'), node('B', 'I1')]))
    with pytest.raises(ValueError, match='Duplicate project membership'):
        sync.project_items('PID')


@pytest.mark.parametrize('cursors', [(None,), ('c1', 'c1')])
def test_project_items_rejects_missing_or_repeated_cursor(monkeypatch, cursors):
    pages = [
        graphql_page([node(f'A{n}', f'I{n}')], more=True, cursor=c) for n, c in enumerate(cursors)
    ]
    serve(monkeypatch, *pages)
    with pytest.raises(ValueError, match='pagination cursor'):
        sync.project_items('PID')


def test_wait_rejects_invalid_retry_configuration():
    with pytest.raises(ValueError, match='Invalid read retry'):
        sync.wait_for_project_item('PID', 'item', attempts=0)
    with pytest.raises(ValueError, match='Invalid read retry'):
        sync.wait_for_project_item('PID', 'item', base_delay=-1)


# --- argument validation --------------------------------------------------------------


@pytest.mark.parametrize(
    'argv',
    [
        ['--project', '2', '--read-attempts', '0'],
        ['--project', '2', '--read-backoff', '31'],
        ['--project', '2', '--read-backoff', '-1'],
        ['--project', '2', '--limit', '0'],
        [],
    ],
)
def test_invalid_arguments_exit_before_any_call(monkeypatch, argv):
    monkeypatch.setattr(sync, 'gh', lambda *a: pytest.fail('gh must not be called'))
    with pytest.raises(SystemExit) as exc:
        sync.main(argv)
    assert exc.value.code == 2


# --- dry run --------------------------------------------------------------------------


def test_dry_run_plans_without_writing(run):
    github = FakeGitHub()
    out = run(backlog(task('LAB00-001'), task('LAB00-002')), github)
    assert 'Contract valid: 2 tickets' in out
    assert out.count('CREATE LAB00-00') == 2 and out.count('LINK project') == 2
    assert 'FILL Status: Todo' in out  # Backlog is not an option: falls back to Todo
    assert 'Dry run: no remote changes' in out
    assert github.writes == []


def test_dry_run_keeps_backlog_status_when_option_exists(run):
    fields = (*DEFAULT_FIELDS[:2], select('Status', 'Backlog', 'Todo', 'Done'), *DEFAULT_FIELDS[3:])
    out = run(backlog(task('LAB00-001')), FakeGitHub(fields=fields))
    assert 'FILL Status: Backlog' in out


def test_limit_restricts_processed_tickets(run):
    out = run(backlog(task('LAB00-001'), task('LAB00-002')), FakeGitHub(), '--limit', '1')
    assert 'LAB00-001' in out and 'CREATE LAB00-002' not in out


def test_dry_run_reports_preserved_differences(run):
    github = FakeGitHub()
    issue = github.add_issue('LAB00-001')
    github.link(issue, Priority='P2', Phase='LAB 00', Status='In Progress')
    out = run(backlog(task('LAB00-001')), github)
    assert 'EXISTS LAB00-001' in out and 'LINK project' not in out
    assert "PRESERVE Priority: 'P2' (seed/state: 'P1')" in out
    assert 'FILL Requirement ID: FR-001-01' in out
    assert '"preserved": 2' in out and github.writes == []


@pytest.mark.parametrize(
    ('state', 'seed', 'remote', 'review'),
    [
        ('closed', 'Backlog', 'Todo', True),  # closed issue but board not Done
        ('closed', 'Backlog', 'Done', False),
        ('closed', 'Backlog', None, False),  # closed and not linked yet
        ('open', 'Done', 'Todo', True),  # seed says Done but issue is open
        ('open', 'Backlog', 'Done', True),  # board says Done but issue is open
        ('open', 'Backlog', 'Todo', False),
        ('open', 'Backlog', None, False),
    ],
)
def test_review_flags_state_and_status_mismatch(run, state, seed, remote, review):
    github = FakeGitHub()
    issue = github.add_issue('LAB00-001', state=state)
    if remote:
        github.link(issue, Status=remote)
    evidence = ['preuve'] if seed == 'Done' else []
    out = run(backlog(task('LAB00-001', status=seed, evidence=evidence)), github)
    assert ('REVIEW issue state/status' in out) is review
    assert f'"review": {int(review)}' in out


# --- preconditions --------------------------------------------------------------------


def test_project_title_must_match_backlog(run):
    with pytest.raises(ValueError, match='Project title does not match'):
        run(backlog(task('LAB00-001')), FakeGitHub(title='Another project'))


def test_missing_project_field_is_blocking(run):
    with pytest.raises(ValueError, match='Missing field: Validation Evidence'):
        run(backlog(task('LAB00-001')), FakeGitHub(fields=DEFAULT_FIELDS[:4]))


def test_unknown_option_is_blocking(run):
    with pytest.raises(ValueError, match='Unknown option Priority: P1'):
        fields = (select('Priority', 'P0'), *DEFAULT_FIELDS[1:])
        run(backlog(task('LAB00-001')), FakeGitHub(fields=fields))


def test_duplicate_issues_are_blocking(run):
    github = FakeGitHub()
    github.add_issue('LAB00-001')
    github.add_issue('LAB00-001')
    with pytest.raises(ValueError, match='Duplicate issues for LAB00-001'):
        run(backlog(task('LAB00-001')), github, '--apply')
    assert github.writes == []


def test_title_without_marker_is_blocking(run):
    github = FakeGitHub()
    github.add_issue('LAB00-001', marker=False)
    with pytest.raises(ValueError, match='matching title but missing marker'):
        run(backlog(task('LAB00-001')), github, '--apply')
    assert github.writes == []


def test_invalid_backlog_is_rejected_before_any_call(run, monkeypatch):
    data = backlog(task('LAB00-001'))
    del data['issues'][0]['description']
    with pytest.raises(ValueError):
        run(data, lambda *a: pytest.fail('gh must not be called'))


# --- apply ----------------------------------------------------------------------------


def test_apply_creates_links_fills_and_closes(run):
    github = FakeGitHub()
    data = backlog(task('LAB00-001', status='Done', evidence=['Commit abc'], priority='P0'))
    out = run(data, github, '--apply')
    created = github.written('issue', 'create')
    assert len(created) == 1 and '[LAB00-001] Ticket LAB00-001' in created[0]
    assert '<!-- backlog-id:LAB00-001 -->' in created[0][created[0].index('--body') + 1]
    assert github.items[0]['values'] == {
        'Status': 'Done',
        'Priority': 'P0',
        'Phase': 'LAB 00',
        'Requirement ID': 'FR-001-01',
        'Validation Evidence': 'Commit abc',
    }
    assert github.issues[0]['state'] == 'closed'
    assert '"created": 1, "linked": 1, "repaired": 5' in out and 'Applied' in out


def test_apply_does_not_close_new_backlog_issue(run):
    github = FakeGitHub()
    run(backlog(task('LAB00-001')), github, '--apply')
    assert github.issues[0]['state'] == 'open'
    assert github.written('issue', 'close') == []


def test_apply_links_existing_issue_and_preserves_default_status(run):
    github = FakeGitHub(default_status='In Progress')
    github.add_issue('LAB00-001')
    out = run(backlog(task('LAB00-001')), github, '--apply')
    assert github.written('issue', 'create') == []
    assert len(github.written('project', 'item-add')) == 1
    # An existing issue keeps the status the board gave it; only empty fields are filled.
    assert github.items[0]['values']['Status'] == 'In Progress'
    assert github.items[0]['values']['Priority'] == 'P1'
    assert '"created": 0, "linked": 1' in out


def test_apply_repairs_only_missing_fields(run):
    github = FakeGitHub()
    issue = github.add_issue('LAB00-001')
    github.link(issue, Priority='P2', Status='In Progress')
    run(backlog(task('LAB00-001')), github, '--apply')
    values = github.items[0]['values']
    assert values['Priority'] == 'P2' and values['Status'] == 'In Progress'
    assert values['Phase'] == 'LAB 00' and values['Requirement ID'] == 'FR-001-01'
    assert len(github.written('project', 'item-edit')) == 2


def test_apply_is_idempotent(run):
    github = FakeGitHub()
    data = backlog(
        task('LAB00-001', status='Done', evidence=['Commit abc']),
        task('LAB00-002', dependencies=['LAB00-001']),
    )
    run(data, github, '--apply')
    first = len(github.writes)
    out = run(data, github, '--apply')
    assert len(github.writes) == first
    assert '"created": 0, "linked": 0, "repaired": 0, "preserved": 0, "review": 0' in out


def test_apply_resumes_after_partial_run(run):
    github = FakeGitHub()
    data = backlog(task('LAB00-001'), task('LAB00-002'))
    run(data, github, '--apply', '--limit', '1')
    out = run(data, github, '--apply')
    assert len(github.issues) == 2 and len(github.items) == 2
    assert '"created": 1, "linked": 1' in out


# --- command line ---------------------------------------------------------------------


def test_cli_success_returns_zero(monkeypatch):
    monkeypatch.setattr(sync, 'main', lambda argv: None)
    assert sync.cli([]) == 0


@pytest.mark.parametrize(
    'error',
    [
        ValueError('contract'),
        KeyError('title'),
        OSError('disk'),
        yaml.YAMLError('syntax'),
        subprocess.CalledProcessError(1, ['gh']),
        subprocess.TimeoutExpired(['gh'], 120),
    ],
)
def test_cli_turns_expected_failures_into_exit_code(monkeypatch, capsys, error):
    def fail(argv):
        raise error

    monkeypatch.setattr(sync, 'main', fail)
    assert sync.cli([]) == 1
    assert 'FAILED:' in capsys.readouterr().err


def test_cli_prints_preflight_report_without_retry_advice(monkeypatch, capsys):
    def fail(argv):
        raise sync.preflight.PreflightError(
            [sync.preflight.Finding('PF-01', 'config/project_backlog.yaml', 'file not found')]
        )

    monkeypatch.setattr(sync, 'main', fail)
    assert sync.cli([]) == 1
    err = capsys.readouterr().err
    assert '[PF-01] config/project_backlog.yaml: file not found' in err
    assert 'inspect remote state' not in err


def test_missing_backlog_is_reported_before_any_call(monkeypatch, tmp_path):
    monkeypatch.setattr(sync, 'BACKLOG', tmp_path / 'absent.yaml')
    monkeypatch.setattr(sync, 'gh', lambda *a: pytest.fail('gh must not be called'))
    with pytest.raises(sync.preflight.PreflightError, match='PF-01'):
        sync.main(['--project', '2'])


def test_authentication_failure_stops_before_any_write(run):
    class Unauthenticated(FakeGitHub):
        def __call__(self, *args):
            if args[:2] == ('api', 'user'):
                raise subprocess.CalledProcessError(1, ['gh'])
            return super().__call__(*args)

    github = Unauthenticated()
    with pytest.raises(sync.preflight.PreflightError, match='PF-10'):
        run(backlog(task('LAB00-001')), github, '--apply')
    assert github.writes == []


def test_cli_does_not_hide_unexpected_errors(monkeypatch):
    def fail(argv):
        raise RuntimeError('bug')

    monkeypatch.setattr(sync, 'main', fail)
    with pytest.raises(RuntimeError):
        sync.cli([])


def test_module_entry_point(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['sync_github_issues.py', '--help'])
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(sync.__file__, run_name='__main__')
    assert exc.value.code == 0
