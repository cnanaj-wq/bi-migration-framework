"""Interface contract of acceptance results: a JSON Schema plus blocking quality rules.

Nothing here is specific to one LAB: any acceptance pack that exports its results in this
format can be certified with the same command.

Usage: python scripts/acceptance_contract.py <results.json> [<cases.yaml>]
With the cases file, every exported human decision is also compared to the one written.
Exit code 0: conforming. 1: findings listed on stdout. 2: unusable input.
Findings name cases, fields and rules, never field values.
"""

import json
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

ROOT = Path(__file__).resolve().parents[1]
FOLDER = 'contracts/acceptance_results'
SCHEMA = ROOT / FOLDER / 'acceptance_results.schema.yaml'
STATUSES = ('PASS', 'FAIL', 'BLOCKED', 'READY_FOR_REVIEW', 'NOT_RUN')
PASS, HUMAN = 'PASS', 'HUMAN'
DECIDED = ('PASS', 'FAIL', 'BLOCKED')
SATISFIED = ('PASS', 'NOT_APPLICABLE')
NOT_REVIEWED = ('CHANGED', 'UNVERIFIABLE')
STRUCTURE = {'required', 'additionalProperties'}


class ContractError(ValueError):
    """The contract or an input file cannot be used."""


def load_schema(path=SCHEMA):
    try:
        schema = yaml.safe_load(path.read_text(encoding='utf-8'))
        Draft202012Validator.check_schema(schema)
    except (OSError, yaml.YAMLError, SchemaError) as exc:
        raise ContractError('contract schema is missing or invalid') from exc
    return schema


def structure(payload, schema):
    """Schema violations; structure messages only name properties, others only the keyword."""
    found = set()
    for error in Draft202012Validator(schema).iter_errors(payload):
        path = '/'.join(str(part) for part in error.absolute_path) or '(racine)'
        said = error.message if error.validator in STRUCTURE else error.validator
        found.add(f'CT-01 {path} : {said}')
    return sorted(found)


def case_rules(case, decisions):
    key, status = case['case_id'], case['acceptance_status']
    decision, checks = case['human_decision'], case['automated_checks_status']
    found = []
    if case['validation_mode'] != HUMAN:
        if status != checks:
            found.append('DQ-03 verdict différent du résultat des contrôles')
        if decision is not None:
            found.append('DQ-05 cas automatisé portant une décision humaine')
    else:
        signed = case['validated_by'].strip() and case['validated_at'].strip()
        if status == PASS and not signed:
            found.append('DQ-02 PASS sans validateur ni date de validation')
        if status == PASS and decision != PASS:
            found.append('DQ-05 PASS sans décision humaine PASS')
        if decision in DECIDED and status != decision and not case['review_note'].strip():
            found.append('DQ-05 décision humaine non appliquée sans motif')
        if decisions is not None and decisions.get(key) != decision:
            found.append('DQ-05 décision différente du fichier des cas')
        if status == PASS and case['deliverables_review'] in NOT_REVIEWED:
            found.append('DQ-06 PASS sur des livrables modifiés ou non vérifiables')
    if status == PASS and checks not in SATISFIED:
        found.append('DQ-03 PASS alors que les contrôles ne sont pas satisfaits')
    if status == PASS and not case['evidence']:
        found.append('DQ-04 PASS sans preuve')
    return [f'{rule[:5]} {key} : {rule[6:]}' for rule in found]


def rules(payload, decisions=None):
    """Blocking quality rules; the payload must already match the schema."""
    cases = payload['cases']
    ids = [case['case_id'] for case in cases]
    found = [
        f'DQ-01 {key} : identifiant en double' for key in sorted(set(ids)) if ids.count(key) > 1
    ]
    for case in cases:
        found += case_rules(case, decisions)
    recount = {status: sum(c['acceptance_status'] == status for c in cases) for status in STATUSES}
    if payload['summary'] != recount:
        found.append('DQ-07 summary : différent du recalcul depuis cases')
    return found


def certify(payload, schema, decisions=None):
    """Every finding; the quality rules are only evaluated on a well-formed payload."""
    return structure(payload, schema) or rules(payload, decisions)


def decisions_from(cases):
    """Written decision of every human case of a cases file."""
    return {
        case['id']: case.get('result')
        for case in cases
        if isinstance(case, dict) and case.get('mode') != 'automated'
    }


def read(path, parse):
    try:
        return parse(Path(path).read_text(encoding='utf-8-sig'))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise ContractError(f'{Path(path).name} is missing or unreadable') from exc


def main(argv=None, schema_path=SCHEMA):
    names = sys.argv[1:] if argv is None else argv
    if len(names) not in (1, 2):
        print('Usage: acceptance_contract.py <results.json> [<cases.yaml>]')
        return 2
    try:
        schema = load_schema(schema_path)
        payload = read(names[0], json.loads)
        decisions = None
        if len(names) == 2:
            cases = read(names[1], yaml.safe_load)
            listed = cases.get('cases') if isinstance(cases, dict) else None
            if not isinstance(listed, list):
                raise ContractError(f'{Path(names[1]).name} lists no case')
            decisions = decisions_from(listed)
    except ContractError as exc:
        print(f'Contract check failed: {exc}')
        return 2
    findings = certify(payload, schema, decisions)
    for finding in findings:
        print(finding)
    version = schema['properties']['schema_version']['const']
    verdict = 'NON CONFORME' if findings else 'CONFORME'
    print(f'Résultats de recette - contrat {version} : {verdict}')
    return 1 if findings else 0


if __name__ == '__main__':  # pragma: no cover
    raise SystemExit(main())
