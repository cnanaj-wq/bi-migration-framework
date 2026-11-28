"""DP-001 contract attestation: one conforming snapshot, then one defect at a time.

Every test works on a temporary copy of the product files; nothing reaches git or GitHub.
"""

import json
import shutil
from datetime import UTC, datetime, timedelta

import dp001_contract_check as cc
import dp001_engine as dp
import pytest
import yaml

NOW = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)
REVISION = 'a' * 40


def record(number, **changes):
    base = dict(
        backlog_id=f'LAB00-{number:03d}',
        issue_number=number,
        issue_state='CLOSED',
        status='Done',
        phase='LAB 00',
        priority='P0',
        requirement_ids=['FR-001-01'],
        evidence_present=True,
    )
    return {**base, **changes}


def snapshot(records, schema):
    return dict(
        product_id='DP-001',
        schema_version='1.0.0',
        snapshot_at='2026-11-28T11:00:00Z',
        run_id='run-1',
        source_revision=REVISION,
        repository=dp.REPO,
        project_number=dp.PROJECT,
        records=records,
        metrics=dp.metrics_for(records, len(records), schema),
    )


def write(root, relative, content):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    text = content if isinstance(content, str) else json.dumps(content)
    path.write_text(text, encoding='utf-8')


@pytest.fixture
def schema():
    return yaml.safe_load(dp.CONTRACT.read_text(encoding='utf-8'))


@pytest.fixture
def repo(tmp_path, schema):
    """A conforming product: real contract, dictionary and objectives, two matched tasks."""
    for relative in (cc.CONTRACT, cc.DICTIONARY, cc.OBJECTIVES):
        (tmp_path / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(cc.ROOT / relative, tmp_path / relative)
    write(
        tmp_path, cc.BACKLOG, yaml.safe_dump(dict(issues=[dict(id=f'LAB00-00{n}') for n in (1, 2)]))
    )
    write(tmp_path, dp.SNAPSHOT_PATH, snapshot([record(1), record(2)], schema))
    return tmp_path


def rows(root, now=NOW):
    return {r['id']: r for r in cc.assess(root, now)[0]}


def statuses(root, now=NOW):
    return {rid: r['status'] for rid, r in rows(root, now).items()}


def edit(root, relative, change):
    """Apply a change to a JSON or YAML file of the temporary repository."""
    path = root / relative
    data = yaml.safe_load(path.read_text(encoding='utf-8'))
    change(data)
    write(root, relative, json.dumps(data))


# --- conforming snapshot -----------------------------------------------------------------


def test_conforming_snapshot_is_attested(repo, capsys, monkeypatch):
    monkeypatch.delenv('GITHUB_STEP_SUMMARY', raising=False)
    assert cc.main(repo, NOW) == 0
    report = json.loads((repo / cc.REPORT_PATH).read_text(encoding='utf-8'))
    assert report['verdict'] == cc.CONFORMING
    assert report['checked_at'] == '2026-11-28T12:00:00Z'
    assert report['snapshot'] == dict(
        schema_version='1.0.0',
        run_id='run-1',
        snapshot_at='2026-11-28T11:00:00Z',
        source_revision=REVISION,
    )
    found = {r['id']: r['status'] for r in report['requirements']}
    assert list(found) == list(cc.REQUIREMENTS)
    assert found.pop('SLO-04') == cc.NOT_APPLICABLE
    assert set(found.values()) == {cc.PASS}
    assert 'CONFORME' in capsys.readouterr().out


def test_summary_is_appended_on_github_actions(repo, tmp_path):
    page = tmp_path / 'summary.md'
    page.write_text('avant\n', encoding='utf-8')
    assert cc.main(repo, NOW, dict(GITHUB_STEP_SUMMARY=str(page))) == 0
    text = page.read_text(encoding='utf-8')
    assert text.startswith('avant\n### DP-001')
    assert '| SLO-02 ' in text


def test_objectives_report_the_measure_and_the_target(repo):
    found = rows(repo)
    assert found['SLO-02']['detail'] == 'mesuré 1.00, cible 24'
    assert found['SLO-02']['severity'] == cc.OBJECTIVE


# --- unavailable inputs ------------------------------------------------------------------


@pytest.mark.parametrize('content', [None, '{not json', '[]'])
def test_missing_or_unreadable_snapshot_is_not_conforming(repo, content):
    path = repo / dp.SNAPSHOT_PATH
    path.unlink()
    if content is not None:
        path.write_text(content, encoding='utf-8')
    assert cc.main(repo, NOW, {}) == 1
    report = json.loads((repo / cc.REPORT_PATH).read_text(encoding='utf-8'))
    assert report['verdict'] == cc.NOT_CONFORMING
    assert report['snapshot'] == {}
    found = {r['id']: r['status'] for r in report['requirements']}
    assert found['CT-01'] == cc.PASS
    assert found['CT-02'] == cc.FAIL
    assert {found[rid] for rid in (*cc.CONTENT, *cc.SERVICE)} == {cc.NOT_EVALUATED}


@pytest.mark.parametrize(
    'contract', [None, 'type: 12', 'type: object', 'a: [unclosed', 'properties: {records: {}}']
)
def test_missing_invalid_or_incomplete_contract_is_reported(repo, contract):
    path = repo / cc.CONTRACT
    path.unlink()
    if contract is not None:
        path.write_text(contract, encoding='utf-8')
    found = statuses(repo)
    assert found['CT-01'] == cc.FAIL
    assert found['CT-02'] == cc.PASS
    assert found['DQ-08'] == cc.NOT_EVALUATED


# --- structure, types and domains --------------------------------------------------------


def test_missing_and_unexpected_fields_fail_the_structure(repo):
    def change(data):
        del data['snapshot_at']
        data['records'][0]['secret_note'] = 'valeur-confidentielle'

    edit(repo, dp.SNAPSHOT_PATH, change)
    found = rows(repo)
    assert found['CT-03']['status'] == cc.FAIL
    assert "'snapshot_at' is a required property" in found['CT-03']['detail']
    assert 'secret_note' in found['CT-03']['detail']
    assert 'valeur-confidentielle' not in json.dumps(found)
    # A missing timestamp is also a format defect; later requirements are not evaluated.
    assert found['CT-04']['detail'] == 'snapshot_at : date-time'
    assert found['DOC-01']['status'] == cc.PASS
    assert {found[rid]['status'] for rid in ('DQ-02', 'DQ-03', 'DQ-08', 'SLO-01')} == {
        cc.NOT_EVALUATED
    }
    assert found['DQ-02']['detail'] == cc.INVALID
    assert cc.assess(repo, NOW)[1] == {}


def test_wrong_type_fails_without_quoting_the_value(repo):
    edit(repo, dp.SNAPSHOT_PATH, lambda data: data['records'][1].update(issue_number='douze'))
    found = rows(repo)
    assert found['CT-04']['detail'] == 'records/1/issue_number : type'
    assert found['CT-03']['status'] == found['CT-05']['status'] == cc.PASS


def test_unparsable_timestamp_fails_the_format(repo):
    edit(repo, dp.SNAPSHOT_PATH, lambda data: data.update(snapshot_at='hierZ'))
    assert 'snapshot_at : date-time' in rows(repo)['CT-04']['detail']


def test_fixed_parameters_and_domains_are_enforced(repo):
    def change(data):
        data['project_number'] = 3
        data['records'][0]['status'] = 'Presque fini'

    edit(repo, dp.SNAPSHOT_PATH, change)
    found = rows(repo)
    assert found['CT-05']['detail'] == 'project_number : const; records/0/status : enum'
    assert 'Presque fini' not in json.dumps(found)


def test_long_lists_of_findings_are_shortened(repo, schema):
    records = [record(n, status='Inconnu') for n in range(1, 8)]
    write(repo, dp.SNAPSHOT_PATH, {**snapshot([], schema), 'records': records})
    assert rows(repo)['CT-05']['detail'].endswith('(+2)')


# --- content requirements ----------------------------------------------------------------


def test_duplicate_identities_are_reported(repo, schema):
    write(repo, dp.SNAPSHOT_PATH, snapshot([record(1), record(1)], schema))
    found = rows(repo)
    assert found['DQ-02']['detail'] == (
        'backlog_id : valeurs en double; issue_number : valeurs en double'
    )
    assert found['DQ-03']['detail'] == '1 tâche(s) absent(s) de snapshot (LAB00-002)'


def test_task_outside_the_backlog_is_reported(repo, schema):
    write(repo, dp.SNAPSHOT_PATH, snapshot([record(1), record(2), record(3)], schema))
    assert rows(repo)['DQ-03']['detail'] == '1 tâche(s) absent(s) de backlog (LAB00-003)'


@pytest.mark.parametrize('content', [None, 'issues: 4', 'titre: sans tâches', '- [liste]'])
def test_unreadable_backlog_fails_the_reconciliation(repo, content):
    path = repo / cc.BACKLOG
    path.unlink()
    if content is not None:
        path.write_text(content, encoding='utf-8')
    assert rows(repo)['DQ-03']['detail'] == f'{cc.BACKLOG} : absent ou illisible'


def test_tampered_indicator_fails_the_recalculation(repo):
    edit(repo, dp.SNAPSHOT_PATH, lambda data: data['metrics'].update(done_count=1))
    found = rows(repo)
    assert found['DQ-08']['detail'] == 'metrics.done_count : différent du recalcul'
    assert cc.main(repo, NOW, {}) == 1


def test_dictionary_must_list_exactly_the_contract_fields(repo):
    path = repo / cc.DICTIONARY
    text = path.read_text(encoding='utf-8').replace('| `status` |', '| `etat_local` |')
    path.write_text(text, encoding='utf-8')
    assert rows(repo)['DOC-01']['detail'] == (
        '1 champ(s) absent(s) de dictionnaire (status); '
        '1 champ(s) absent(s) de contrat (etat_local)'
    )
    path.unlink()
    assert rows(repo)['DOC-01']['detail'].startswith('17 champ(s) absent(s) de dictionnaire')


# --- service level objectives ------------------------------------------------------------


def test_proposed_objective_missed_informs_without_blocking(repo):
    late = NOW + timedelta(hours=30)
    found = rows(repo, late)
    assert found['SLO-02']['status'] == cc.FAIL
    assert found['SLO-02']['detail'] == 'mesuré 31.00, cible 24'
    assert cc.main(repo, late, {}) == 0


def test_adopted_objective_missed_blocks(repo):
    edit(repo, cc.OBJECTIVES, lambda data: data.update(status='adopted'))
    late = NOW + timedelta(hours=30)
    assert rows(repo, late)['SLO-02']['severity'] == cc.BLOCKING
    assert cc.main(repo, late, {}) == 1


def test_missing_objectives_are_not_measurable(repo):
    (repo / cc.OBJECTIVES).unlink()
    found = rows(repo)
    assert {found[rid]['status'] for rid in cc.SERVICE} == {cc.NOT_APPLICABLE}
    assert found['SLO-01']['severity'] == cc.BLOCKING


def test_empty_product_has_no_ratio_to_measure(repo, schema):
    write(repo, cc.BACKLOG, 'issues: []')
    write(repo, dp.SNAPSHOT_PATH, snapshot([], schema))
    found = statuses(repo)
    assert found['SLO-01'] == found['SLO-03'] == cc.NOT_APPLICABLE
    assert found['SLO-02'] == found['DQ-03'] == cc.PASS


def test_naive_timestamp_is_not_a_moment():
    assert cc.moment('2026-11-28T11:00:00') is None
    assert cc.moment('2026-11-28T11:00:00Z') == datetime(2026, 11, 28, 11, 0, tzinfo=UTC)
