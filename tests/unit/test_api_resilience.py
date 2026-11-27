"""Mocked read-after-write tests: no remote writes."""

import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
import sync_github_issues as sync  # noqa: E402


def test_delayed_visibility(monkeypatch):
    item = {'id': 'item-3', 'values': {}}
    read = Mock(side_effect=[{}, {}, {'issue-3': item}])
    sleep = Mock()
    monkeypatch.setattr(sync, 'project_items', read)
    assert sync.wait_for_project_item('project', 'item-3', sleep=sleep) == item
    assert read.call_count == 3
    assert [c.args for c in sleep.call_args_list] == [(1.0,), (2.0,)]


def test_immediate_visibility(monkeypatch):
    item = {'id': 'item-3', 'values': {}}
    read = Mock(return_value={'issue-3': item})
    sleep = Mock()
    monkeypatch.setattr(sync, 'project_items', read)
    assert sync.wait_for_project_item('project', 'item-3', sleep=sleep) == item
    sleep.assert_not_called()
    assert read.call_count == 1


def test_missing_membership_stops(monkeypatch):
    read = Mock(return_value={})
    sleep = Mock()
    monkeypatch.setattr(sync, 'project_items', read)
    with pytest.raises(ValueError, match='not visible after 5 reads'):
        sync.wait_for_project_item('project', 'item-3', sleep=sleep)
    assert read.call_count == 5
    assert [c.args for c in sleep.call_args_list] == [(1.0,), (2.0,), (4.0,), (8.0,)]


def test_read_error_not_silently_ignored(monkeypatch):
    read = Mock(side_effect=ValueError('GraphQL errors'))
    sleep = Mock()
    monkeypatch.setattr(sync, 'project_items', read)
    with pytest.raises(ValueError, match='GraphQL errors'):
        sync.wait_for_project_item('project', 'item-3', sleep=sleep)
    sleep.assert_not_called()
    assert read.call_count == 1
