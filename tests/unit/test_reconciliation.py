"""Local reconciliation policy tests; no GitHub writes."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from sync_github_issues import desired_fields, field_plan  # noqa: E402


def task():
    return dict(
        priority='P0',
        phase='LAB 00',
        requirement_ids=['FR-013-01'],
        validation_evidence=['commit'],
        initial_status='Done',
    )


def test_missing_fields():
    repairs, differences = field_plan({'Priority': 'P0', 'Phase': 'LAB 00'}, {'Phase': 'LAB 00'})
    assert repairs == {'Priority': 'P0'} and not differences


def test_preserve_manual_priority():
    assert field_plan({'Priority': 'P0'}, {'Priority': 'P1'}) == ({}, {'Priority': ('P1', 'P0')})


def test_no_write_when_complete():
    assert field_plan({'Status': 'Done'}, {'Status': 'Done'}) == ({}, {})


def test_empty_evidence_not_written():
    assert field_plan({'Validation Evidence': ''}, {}) == ({}, {})


def test_closed_issue_status():
    assert desired_fields(task(), 'closed')['Status'] == 'Done'


def test_existing_open_not_closed_from_seed():
    assert desired_fields(task(), 'open')['Status'] == 'Todo'


def test_preserve_existing_status():
    assert field_plan({'Status': 'Done'}, {'Status': 'In Progress'}) == (
        {},
        {'Status': ('In Progress', 'Done')},
    )


def test_new_issue_default_status():
    assert field_plan({'Status': 'In Progress'}, {'Status': 'Todo'}, new_issue=True) == (
        {'Status': 'In Progress'},
        {},
    )


def test_repeated_repair_noop():
    desired = {'Priority': 'P0', 'Phase': 'LAB 00'}
    repairs, _ = field_plan(desired, {})
    assert field_plan(desired, repairs) == ({}, {})
