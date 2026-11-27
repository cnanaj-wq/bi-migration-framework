import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from dp001_engine import (  # noqa: E402
    QualityError,
    atomic_json,
    build_snapshot,
    collect_project,
    validate_snapshot,
)


@pytest.fixture
def dataset():
    root = Path(__file__).resolve().parents[2]
    schema = yaml.safe_load(
        (root / 'data_products/dp_001_project_delivery/data_contract.yaml').read_text(
            encoding='utf-8'
        )
    )
    task = dict(
        id='LAB00-001',
        title='Test',
        description='Description',
        phase='LAB 00',
        priority='P0',
        requirement_ids=['FR-001-01'],
    )
    backlog = dict(
        project=dict(owner='cnanaj-wq', repository='bi-migration-framework'), issues=[task]
    )
    issue = dict(
        number=1,
        node_id='I1',
        state='closed',
        title='[LAB00-001] Test',
        body='<!-- backlog-id:LAB00-001 -->\n\n## Description\nDescription',
    )
    item = dict(
        content=dict(
            id='I1',
            __typename='Issue',
            repository=dict(nameWithOwner='cnanaj-wq/bi-migration-framework'),
        ),
        values={
            'Status': 'Done',
            'Phase': 'LAB 00',
            'Priority': 'P0',
            'Requirement ID': 'FR-001-01',
            'Validation Evidence': 'test',
        },
    )
    return backlog, [issue], [item], schema, 'a' * 40


def test_valid(dataset):
    snapshot, warnings = build_snapshot(*dataset)
    assert snapshot['metrics']['progress_ratio'] == 1
    assert snapshot['metrics']['evidence_ratio'] == 1
    assert not warnings


def test_missing_membership(dataset):
    dataset[2].clear()
    with pytest.raises(QualityError, match='DQ-03'):
        build_snapshot(*dataset)


def test_duplicate(dataset):
    dataset[1].append(dict(dataset[1][0], number=2))
    with pytest.raises(QualityError, match='DQ-02'):
        build_snapshot(*dataset)


def test_missing_field(dataset):
    del dataset[2][0]['values']['Priority']
    with pytest.raises(QualityError, match='DQ-05'):
        build_snapshot(*dataset)


def test_drift_preserved(dataset):
    dataset[2][0]['values']['Priority'] = 'P2'
    snapshot, warnings = build_snapshot(*dataset)
    assert snapshot['records'][0]['priority'] == 'P2'
    assert any('DQ-06' in w for w in warnings)


def test_status_mismatch(dataset):
    dataset[1][0]['state'] = 'open'
    _, warnings = build_snapshot(*dataset)
    assert any('DQ-07' in w for w in warnings)


def test_aggregate(dataset):
    snapshot, _ = build_snapshot(*dataset)
    snapshot['metrics']['done_count'] = 0
    with pytest.raises(QualityError, match='DQ-08'):
        validate_snapshot(snapshot, dataset[3])


def test_no_raw_evidence(dataset):
    dataset[2][0]['values']['Validation Evidence'] = 'secret example'
    snapshot, _ = build_snapshot(*dataset)
    assert 'secret example' not in str(snapshot)


def test_pagination():
    def page(count, nodes, more, cursor):
        return {
            'data': {
                'node': {
                    'items': {
                        'totalCount': count,
                        'nodes': nodes,
                        'pageInfo': {'hasNextPage': more, 'endCursor': cursor},
                    }
                }
            }
        }

    def item(key):
        return {'id': key, 'fieldValues': {'pageInfo': {'hasNextPage': False}, 'nodes': []}}

    pages = iter([page(2, [item('a')], True, 'cursor'), page(2, [item('b')], False, None)])
    assert len(collect_project('p', lambda *args: next(pages))) == 2
    with pytest.raises(QualityError, match='DQ-04'):
        collect_project('p', lambda *args: page(2, [item('a')], False, None))


def test_atomic_write(tmp_path):
    path = tmp_path / 'snapshot.json'
    atomic_json(path, {'value': 1})
    assert '1' in path.read_text()
    with pytest.raises(TypeError):
        atomic_json(path, {'value': object()})
    assert '1' in path.read_text()
