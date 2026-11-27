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
