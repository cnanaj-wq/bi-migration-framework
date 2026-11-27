"""Run from repo root: python -m pytest tests/unit/test_backlog_contract.py."""

import copy
import sys
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from backlog_contract import Backlog  # noqa: E402
from sync_github_issues import build_body  # noqa: E402


@pytest.fixture
def data():
    return yaml.safe_load((ROOT / 'config/project_backlog.yaml').read_text(encoding='utf-8-sig'))


def test_valid(data):
    assert len(Backlog.model_validate(data).issues) == 62


@pytest.mark.parametrize('field', ['description', 'business_value', 'tags', 'dependencies'])
def test_missing(data, field):
    del data['issues'][1][field]
    with pytest.raises(ValidationError):
        Backlog.model_validate(data)


def test_duplicate(data):
    data['issues'].append(copy.deepcopy(data['issues'][0]))
    with pytest.raises(ValidationError):
        Backlog.model_validate(data)


def test_unknown_dependency(data):
    data['issues'][1]['dependencies'] = ['LAB99-999']
    with pytest.raises(ValidationError):
        Backlog.model_validate(data)


def test_cycle(data):
    data['issues'][0]['dependencies'] = ['LAB00-002']
    with pytest.raises(ValidationError):
        Backlog.model_validate(data)


def test_body(data):
    t = data['issues'][1]
    body = build_body(t, '<!-- backlog-id:LAB00-002 -->')
    for key in ('description', 'business_value'):
        assert t[key] in body
    assert 'LAB00-001' in body


def test_inconsistent_phase(data):
    data['issues'][1]['phase'] = 'LAB 05'
    with pytest.raises(ValidationError, match='inconsistent phase'):
        Backlog.model_validate(data)


def test_done_requires_evidence(data):
    data['issues'][1]['initial_status'] = 'Done'
    data['issues'][1]['validation_evidence'] = []
    with pytest.raises(ValidationError, match='Done requires evidence'):
        Backlog.model_validate(data)


def test_duplicate_dependency(data):
    data['issues'][1]['dependencies'] = ['LAB00-001', 'LAB00-001']
    with pytest.raises(ValidationError, match='duplicate dependency'):
        Backlog.model_validate(data)


@pytest.mark.parametrize('field', ['priority', 'initial_status', 'id'])
def test_invalid_value(data, field):
    data['issues'][1][field] = 'invalid'
    with pytest.raises(ValidationError):
        Backlog.model_validate(data)


def test_unknown_field_is_rejected(data):
    data['issues'][1]['owner'] = 'someone'
    with pytest.raises(ValidationError):
        Backlog.model_validate(data)
