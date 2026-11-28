"""Acceptance results contract: one conforming export, then one broken rule at a time.

The contract is LAB-agnostic; these tests use a LAB 01 export on purpose.
"""

import copy
import json

import acceptance_contract as ac
import pytest
import yaml

SHA = 'c' * 40


def automated_case(**changes):
    base = dict(
        case_id='REC-001',
        title='Socle',
        validation_mode='AUTOMATED',
        acceptance_criteria=['Installation reproductible'],
        automated_checks=[dict(name='lock', outcome='PASS', exit_code=0)],
        automated_checks_status='PASS',
        human_decision=None,
        acceptance_status='PASS',
        validated_by='',
        validated_at='',
        evidence=['lock: PASS (code 0)'],
        validation_comment='',
        source_revision='',
        deliverables=[],
        deliverables_review='NOT_REQUIRED',
        review_note='',
    )
    return {**base, **changes}


def human_case(**changes):
    base = automated_case(
        case_id='REC-002',
        validation_mode='HUMAN',
        automated_checks=[
            dict(name='architecture_views', outcome='PASS', exit_code=0),
        ],
        human_decision='PASS',
        validated_by='C. N.',
        validated_at='2026-11-28T10:00:00Z',
        evidence=['Revue du 28/11'],
        validation_comment='Vues cohérentes',
        source_revision=SHA,
        deliverables=['docs/04_solution_architecture.md'],
        deliverables_review='UNCHANGED',
    )
    return {**base, **changes}


def payload(*cases):
    cases = list(cases) or [automated_case(), human_case()]
    summary = {status: 0 for status in ac.STATUSES}
    for case in cases:
        summary[case['acceptance_status']] += 1
    return dict(
        schema_version='1.0.0',
        lab='LAB 01',
        run=dict(started_at='2026-11-28T09:00:00Z', sha=SHA, dirty=False),
        summary=summary,
        cases=cases,
    )


@pytest.fixture(scope='module')
def schema():
    return ac.load_schema()


def test_conforming_export_has_no_finding(schema):
    assert ac.certify(payload(), schema, {'REC-002': 'PASS'}) == []


def test_every_lab_of_the_roadmap_is_accepted_and_no_other(schema):
    for number in range(14):
        assert ac.certify({**payload(), 'lab': f'LAB {number:02d}'}, schema) == []
    assert ac.certify({**payload(), 'lab': 'LAB 14'}, schema) == ['CT-01 lab : pattern']


def test_structure_findings_never_quote_a_value(schema):
    broken = payload()
    broken['cases'][0]['title'] = 42
    broken['cases'][1]['secret'] = 'valeur-confidentielle'
    del broken['run']['sha']
    found = ac.certify(broken, schema)
    assert found == [
        'CT-01 cases/0/title : type',
        "CT-01 cases/1 : Additional properties are not allowed ('secret' was unexpected)",
        "CT-01 run : 'sha' is a required property",
    ]
    assert 'valeur-confidentielle' not in json.dumps(found) or 'secret' in found[1]
    assert ac.certify([], schema) == ['CT-01 (racine) : type']


def test_an_older_contract_version_is_rejected(schema):
    assert ac.certify({**payload(), 'schema_version': '0.9.0'}, schema) == [
        'CT-01 schema_version : const'
    ]


@pytest.mark.parametrize(
    ('cases', 'expected'),
    [
        # DQ-01: unique identifiers.
        (
            [automated_case(), automated_case()],
            ['DQ-01 REC-001 : identifiant en double'],
        ),
        # DQ-02: no human PASS without a validator.
        (
            [human_case(validated_by=' ')],
            ['DQ-02 REC-002 : PASS sans validateur ni date de validation'],
        ),
        (
            [human_case(validated_at='')],
            ['DQ-02 REC-002 : PASS sans validateur ni date de validation'],
        ),
        # DQ-03: no PASS while a check is not satisfied.
        (
            [human_case(automated_checks_status='FAIL')],
            ['DQ-03 REC-002 : PASS alors que les contrôles ne sont pas satisfaits'],
        ),
        (
            [automated_case(automated_checks_status='NOT_RUN')],
            [
                'DQ-03 REC-001 : verdict différent du résultat des contrôles',
                'DQ-03 REC-001 : PASS alors que les contrôles ne sont pas satisfaits',
            ],
        ),
        # DQ-04: every PASS has evidence.
        ([automated_case(evidence=[])], ['DQ-04 REC-001 : PASS sans preuve']),
        ([human_case(evidence=[])], ['DQ-04 REC-002 : PASS sans preuve']),
        # DQ-05: the machine never makes or hides a human decision.
        (
            [human_case(human_decision='NOT_RUN')],
            ['DQ-05 REC-002 : PASS sans décision humaine PASS'],
        ),
        (
            [human_case(acceptance_status='READY_FOR_REVIEW')],
            ['DQ-05 REC-002 : décision humaine non appliquée sans motif'],
        ),
        (
            [automated_case(human_decision='PASS')],
            ['DQ-05 REC-001 : cas automatisé portant une décision humaine'],
        ),
        # DQ-06: a changed or unverifiable deliverable needs a new review.
        (
            [human_case(deliverables_review='CHANGED')],
            ['DQ-06 REC-002 : PASS sur des livrables modifiés ou non vérifiables'],
        ),
        (
            [human_case(deliverables_review='UNVERIFIABLE')],
            ['DQ-06 REC-002 : PASS sur des livrables modifiés ou non vérifiables'],
        ),
    ],
)
def test_each_quality_rule_blocks(schema, cases, expected):
    assert ac.certify(payload(*cases), schema) == expected


def test_a_refused_human_decision_is_conforming_when_explained(schema):
    refused = human_case(
        acceptance_status='FAIL',
        automated_checks_status='FAIL',
        review_note='validation humaine refusée : contrôle automatique non satisfait',
    )
    assert ac.certify(payload(refused), schema) == []


def test_exported_decision_must_match_the_cases_file(schema):
    assert ac.certify(payload(), schema, {'REC-002': 'NOT_RUN'}) == [
        'DQ-05 REC-002 : décision différente du fichier des cas'
    ]
    assert ac.certify(payload(), schema, {}) == [
        'DQ-05 REC-002 : décision différente du fichier des cas'
    ]


def test_summary_must_equal_the_recount(schema):
    broken = payload()
    broken['summary']['PASS'] = 3
    assert ac.certify(broken, schema) == ['DQ-07 summary : différent du recalcul depuis cases']


def test_decisions_are_read_from_human_cases_only():
    cases = [
        dict(id='REC-001', mode='automated', result='PASS'),
        dict(id='REC-002', result='FAIL'),
        'not a case',
    ]
    assert ac.decisions_from(cases) == {'REC-002': 'FAIL'}


@pytest.mark.parametrize('content', [None, 'a: [unclosed', 'type: 12'])
def test_unusable_schema_is_reported(tmp_path, content):
    path = tmp_path / 'schema.yaml'
    if content is not None:
        path.write_text(content, encoding='utf-8')
    with pytest.raises(ac.ContractError, match='missing or invalid'):
        ac.load_schema(path)


# --- command line ------------------------------------------------------------------------


@pytest.fixture
def files(tmp_path):
    results = tmp_path / 'acceptance_results.json'
    results.write_text(json.dumps(payload()), encoding='utf-8')
    cases = tmp_path / 'cases.yaml'
    cases.write_text(yaml.safe_dump(dict(cases=[dict(id='REC-002', result='PASS')])), 'utf-8')
    return results, cases


def test_command_line_attests_a_conforming_export(files, capsys):
    results, cases = files
    assert ac.main([str(results), str(cases)]) == 0
    assert capsys.readouterr().out == 'Résultats de recette - contrat 1.0.0 : CONFORME\n'


def test_command_line_lists_findings(files, capsys):
    results, cases = files
    broken = payload()
    broken['summary']['FAIL'] = 1
    results.write_text(json.dumps(broken), encoding='utf-8')
    assert ac.main([str(results)]) == 1
    assert capsys.readouterr().out.splitlines() == [
        'DQ-07 summary : différent du recalcul depuis cases',
        'Résultats de recette - contrat 1.0.0 : NON CONFORME',
    ]


def test_command_line_compares_with_the_cases_file(files, capsys):
    results, cases = files
    cases.write_text(yaml.safe_dump(dict(cases=[dict(id='REC-002', result='FAIL')])), 'utf-8')
    assert ac.main([str(results), str(cases)]) == 1
    assert 'DQ-05 REC-002' in capsys.readouterr().out


@pytest.mark.parametrize('argv', [[], ['a', 'b', 'c']])
def test_command_line_usage(argv, capsys, monkeypatch):
    monkeypatch.setattr(ac.sys, 'argv', ['acceptance_contract.py', *argv])
    assert ac.main() == 2
    assert capsys.readouterr().out.startswith('Usage:')


@pytest.mark.parametrize('cases_content', ['cases: [unclosed', 'cases: 3', '[1, 2]'])
def test_command_line_rejects_unusable_cases(files, capsys, cases_content):
    results, cases = files
    cases.write_text(cases_content, encoding='utf-8')
    assert ac.main([str(results), str(cases)]) == 2
    assert capsys.readouterr().out.startswith('Contract check failed: cases.yaml')


def test_command_line_rejects_missing_results_and_schema(files, tmp_path, capsys):
    results, _ = files
    assert ac.main([str(tmp_path / 'absent.json')]) == 2
    assert 'absent.json is missing' in capsys.readouterr().out
    assert ac.main([str(results)], schema_path=tmp_path / 'none.yaml') == 2
    assert 'contract schema is missing' in capsys.readouterr().out


def test_payload_helper_is_not_shared_between_tests():
    first = payload()
    second = copy.deepcopy(first)
    first['cases'][0]['title'] = 'changed'
    assert second['cases'][0]['title'] == 'Socle'
