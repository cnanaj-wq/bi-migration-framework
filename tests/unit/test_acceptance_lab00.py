"""Consistency of the LAB 00 acceptance pack with the backlog and with itself.

These checks do not execute the acceptance; they stop the pack from drifting: unknown
tickets, verdicts without evidence, a results table out of step with the cases.
"""

import re
from pathlib import Path

import pytest
import run_acceptance
import yaml

ROOT = Path(__file__).resolve().parents[2]
PACK = ROOT / 'docs/acceptance/lab00'
LAB = 'LAB 00'
REQUIRED_KEYS = {
    'id',
    'title',
    'description',
    'ticket_ids',
    'requirement_ids',
    'priority',
    'historical_status',
    'historical_evidence',
    'steps',
    'acceptance_criteria',
    'result',
    'evidence',
}
OPTIONAL_KEYS = {
    'notes',
    'mode',
    'checks',
    'deliverables',
    'validated_by',
    'validated_at',
    'source_revision',
    'validation_comment',
}
PRIORITIES = ('P0', 'P1', 'P2')
HISTORICAL = {'PASS_HISTORIQUE', 'PARTIEL', 'A_VALIDER'}
RESULTS = {'NOT_RUN', 'PASS', 'FAIL', 'BLOCKED'}
NEEDS_EVIDENCE = {'PASS', 'FAIL'}
ANOMALY = re.compile(r'AN-\d{3}')


def read(name):
    return (PACK / name).read_text(encoding='utf-8')


@pytest.fixture(scope='module')
def cases():
    return yaml.safe_load(read('02_test_cases.yaml'))['cases']


@pytest.fixture(scope='module')
def tickets():
    backlog = yaml.safe_load((ROOT / 'config/project_backlog.yaml').read_text(encoding='utf-8'))
    return {issue['id']: issue for issue in backlog['issues'] if issue['phase'] == LAB}


@pytest.fixture(scope='module')
def anomalies():
    rows = re.findall(r'^\| (AN-\d{3}) \|', read('04_anomaly_register.md'), flags=re.M)
    return rows


def test_cases_have_exactly_the_expected_fields(cases):
    for case in cases:
        keys = set(case)
        assert REQUIRED_KEYS <= keys <= REQUIRED_KEYS | OPTIONAL_KEYS, case.get('id')
        for key in ('title', 'description', 'historical_evidence'):
            assert isinstance(case[key], str) and case[key].strip(), (case['id'], key)
        for key in ('ticket_ids', 'requirement_ids', 'steps', 'acceptance_criteria'):
            assert isinstance(case[key], list) and case[key], (case['id'], key)
        assert isinstance(case['evidence'], list), case['id']


def test_case_identifiers_are_unique_and_sequential(cases):
    assert [case['id'] for case in cases] == [f'REC-{n:03d}' for n in range(1, len(cases) + 1)]


def test_cases_use_known_values(cases):
    for case in cases:
        assert case['priority'] in PRIORITIES, case['id']
        assert case['historical_status'] in HISTORICAL, case['id']
        assert case['result'] in RESULTS, case['id']


def test_a_verdict_requires_evidence(cases):
    for case in cases:
        if case['result'] in NEEDS_EVIDENCE:
            assert case['evidence'], f'{case["id"]}: {case["result"]} without evidence'


def test_cases_reference_lab00_tickets_and_their_requirements(cases, tickets):
    for case in cases:
        unknown = set(case['ticket_ids']) - set(tickets)
        assert not unknown, f'{case["id"]}: unknown {LAB} tickets {sorted(unknown)}'
        allowed = {r for t in case['ticket_ids'] for r in tickets[t]['requirement_ids']}
        stray = set(case['requirement_ids']) - allowed
        assert not stray, f'{case["id"]}: requirements not carried by its tickets {sorted(stray)}'


def test_every_lab00_ticket_is_covered_by_a_case(cases, tickets):
    covered = {ticket for case in cases for ticket in case['ticket_ids']}
    assert covered == set(tickets)


def test_a_case_is_at_least_as_critical_as_its_tickets(cases, tickets):
    for case in cases:
        highest = min(PRIORITIES.index(tickets[t]['priority']) for t in case['ticket_ids'])
        assert PRIORITIES.index(case['priority']) <= highest, case['id']


def test_historical_table_matches_the_cases(cases):
    historical = read('03_test_results.md').split('## État avant recette')[1]
    rows = re.findall(r'^\| (REC-\d{3}) \| (\w+) \|', historical, flags=re.M)
    assert rows == [(case['id'], case['historical_status']) for case in cases]


def test_generated_table_lists_every_case_once(cases):
    text = read('03_test_results.md')
    block = text[text.index(run_acceptance.BEGIN) : text.index(run_acceptance.END)]
    rows = re.findall(r'^\| (REC-\d{3}) \|', block, flags=re.M)
    assert rows in ([], [case['id'] for case in cases])


def test_cases_file_is_accepted_by_the_runner(cases):
    loaded = run_acceptance.load_cases(PACK / '02_test_cases.yaml')
    assert [case['id'] for case in loaded] == [case['id'] for case in cases]
    automated = [case for case in loaded if case.get('mode') == run_acceptance.AUTOMATED]
    assert automated, 'at least one case must be automated'


def test_anomaly_identifiers_are_unique_and_sequential(anomalies):
    assert anomalies == [f'AN-{n:03d}' for n in range(1, len(anomalies) + 1)]


@pytest.mark.parametrize('name', ['01_test_plan.md', '02_test_cases.yaml', '03_test_results.md'])
def test_cited_anomalies_exist_in_the_register(name, anomalies):
    assert set(ANOMALY.findall(read(name))) <= set(anomalies)


def test_plan_references_existing_files():
    cited = set(re.findall(r'`(0\d_[a-z_]+\.(?:md|yaml))`', read('01_test_plan.md')))
    numbered = {path.name for path in PACK.iterdir() if re.match(r'0\d_', path.name)}
    assert cited == numbered - {'01_test_plan.md'}


def test_the_report_cannot_be_signed_while_cases_are_open(cases):
    report = read('05_acceptance_report.md')
    if any(case['result'] != 'PASS' for case in cases):
        assert 'NON SIGNÉ' in report
