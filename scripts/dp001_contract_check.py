"""DP-001: attest that the published snapshot honours its data contract.

The engine applies the contract while it builds a snapshot. This script re-reads what was
actually published and checks every requirement again, from files only: no GitHub call, and
nothing written outside reports/.

It attests that one snapshot conforms to one contract version at one moment. It does not
certify that the source data is true: a task wrongly marked Done upstream stays conforming.

Usage: python scripts/dp001_contract_check.py
Exit code 0: conforming. 1: at least one blocking requirement is not met.
Findings name fields and identifiers, never field values.
"""

import json
import operator
import os
import re
from datetime import UTC, datetime
from pathlib import Path

import yaml
from dp001_engine import SNAPSHOT_PATH, atomic_json, metrics_for
from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import SchemaError

ROOT = Path(__file__).resolve().parents[1]
PRODUCT = 'data_products/dp_001_project_delivery'
CONTRACT = f'{PRODUCT}/data_contract.yaml'
OBJECTIVES = f'{PRODUCT}/service_level_objectives.yaml'
DICTIONARY = f'{PRODUCT}/data_dictionary.md'
BACKLOG = 'config/project_backlog.yaml'
REPORT_PATH = 'reports/dp001_contract_compliance.json'

PASS, FAIL, NOT_EVALUATED, NOT_APPLICABLE = 'PASS', 'FAIL', 'NOT_EVALUATED', 'N/A'
BLOCKING, OBJECTIVE = 'bloquant', 'objectif'
CONFORMING, NOT_CONFORMING = 'CONFORME', 'NON CONFORME'
UNAVAILABLE = 'non évalué : contrat ou snapshot indisponible'
INVALID = 'non évalué : structure du snapshot non conforme'
PROVENANCE = ('schema_version', 'run_id', 'snapshot_at', 'source_revision')
STRUCTURE = {'required', 'additionalProperties'}
DOMAINS = {'const', 'enum'}
SHOWN = 5
FIELD = re.compile(r'^\| `([a-z_]+)` \|', re.M)

REQUIREMENTS = {
    'CT-01': 'Contrat lisible et JSON Schema valide',
    'CT-02': 'Snapshot publié présent et lisible',
    'CT-03': 'Champs obligatoires présents, aucun champ hors contrat',
    'CT-04': 'Types, formats et bornes des champs',
    'CT-05': 'Paramètres fixes et domaines de valeurs',
    'DOC-01': 'Dictionnaire de données aligné sur les champs du contrat',
    'DQ-02': 'Unicité de backlog_id et de issue_number',
    'DQ-03': 'Une ligne par tâche du backlog, ni plus ni moins',
    'DQ-08': 'Indicateurs égaux au recalcul depuis les lignes',
    'SLO-01': 'Couverture : tâches appariées / attendues',
    'SLO-02': 'Fraîcheur : âge du snapshot en heures',
    'SLO-03': 'Preuves : Done avec preuve / Done',
    'SLO-04': 'Latence entre collecte et publication',
}
CONTENT = ('CT-03', 'CT-04', 'CT-05', 'DOC-01', 'DQ-02', 'DQ-03', 'DQ-08')
SERVICE = ('SLO-01', 'SLO-02', 'SLO-03', 'SLO-04')


def load(root, relative, parse):
    """Parsed content of a file, or None when it is absent or unreadable."""
    try:
        return parse((root / relative).read_text(encoding='utf-8-sig'))
    except (OSError, ValueError, yaml.YAMLError):
        return None


def row(rid, status, detail, severity=BLOCKING):
    return dict(
        id=rid, requirement=REQUIREMENTS[rid], severity=severity, status=status, detail=detail
    )


def verdict(rid, findings):
    """PASS without finding; otherwise FAIL quoting the first findings."""
    if not findings:
        return row(rid, PASS, 'conforme')
    more = f' (+{len(findings) - SHOWN})' if len(findings) > SHOWN else ''
    return row(rid, FAIL, '; '.join(findings[:SHOWN]) + more)


def skipped(ids, reason, severity=BLOCKING):
    return [row(rid, NOT_EVALUATED, reason, severity) for rid in ids]


def gaps(wanted, found, unit, source, target):
    """Findings for identifiers present on one side only."""
    pairs = ((f'absent(s) de {target}', wanted - found), (f'absent(s) de {source}', found - wanted))
    return [
        f'{len(ids)} {unit} {label} ({", ".join(sorted(ids)[:SHOWN])})'
        for label, ids in pairs
        if ids
    ]


def moment(value):
    """A timezone-aware datetime, or None when the value is not one."""
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed.tzinfo else None


# --- requirements ------------------------------------------------------------------------


def contract_findings(schema):
    try:
        Draft202012Validator.check_schema(schema)
        properties = schema['properties']
        _ = properties['records']['items']['properties'], properties['metrics']['properties']
    except (SchemaError, TypeError, KeyError):
        return [f'{CONTRACT} : absent, illisible ou incomplet']
    return []


def violations(schema, snapshot):
    """Contract violations as (keyword, finding), without quoting any field value."""
    found = set()
    for error in Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(snapshot):
        path = '/'.join(str(part) for part in error.absolute_path) or '(racine)'
        # Structure messages only name properties; the others would quote the value.
        said = error.message if error.validator in STRUCTURE else error.validator
        found.add((error.validator, f'{path} : {said}'))
    if moment(snapshot.get('snapshot_at')) is None:
        found.add(('format', 'snapshot_at : date-time'))
    return sorted(found)


def family(keyword):
    return 'CT-03' if keyword in STRUCTURE else 'CT-05' if keyword in DOMAINS else 'CT-04'


def dictionary(schema, root):
    properties = schema['properties']
    wanted = set(properties['records']['items']['properties']) | set(
        properties['metrics']['properties']
    )
    listed = set(FIELD.findall(load(root, DICTIONARY, str) or ''))
    return gaps(wanted, listed, 'champ(s)', 'contrat', 'dictionnaire')


def duplicates(snapshot):
    records = snapshot['records']
    return [
        f'{key} : valeurs en double'
        for key in ('backlog_id', 'issue_number')
        if len({record[key] for record in records}) != len(records)
    ]


def reconciliation(snapshot, root):
    backlog = load(root, BACKLOG, yaml.safe_load)
    try:
        expected = {issue['id'] for issue in backlog['issues']}
    except (TypeError, KeyError):
        return [f'{BACKLOG} : absent ou illisible']
    found = {record['backlog_id'] for record in snapshot['records']}
    return gaps(expected, found, 'tâche(s)', 'backlog', 'snapshot')


def aggregates(schema, snapshot):
    records, metrics = snapshot['records'], snapshot['metrics']
    expected = metrics_for(records, len(records), schema)
    return [
        f'metrics.{key} : différent du recalcul'
        for key in expected
        if metrics[key] != expected[key]
    ]


# --- service level objectives ------------------------------------------------------------


def objectives(root):
    """Targets by id and their severity: proposed objectives inform, adopted ones block."""
    declared = load(root, OBJECTIVES, yaml.safe_load)
    try:
        targets = {item['id']: item for item in declared['objectives']}
    except (TypeError, KeyError):
        return {}, BLOCKING
    return targets, OBJECTIVE if declared.get('status') == 'proposed' else BLOCKING


def measures(snapshot, now):
    """Requirement id -> (target key, measured value, comparison)."""
    metrics = snapshot['metrics']
    expected = metrics['expected_count']
    age = (now - moment(snapshot['snapshot_at'])).total_seconds() / 3600
    return {
        'SLO-01': (
            'target_ratio',
            metrics['matched_count'] / expected if expected else None,
            operator.ge,
        ),
        'SLO-02': ('target_max_hours', age, operator.le),
        'SLO-03': ('target_ratio', metrics['evidence_ratio'], operator.ge),
        'SLO-04': ('target', None, operator.le),
    }


def objective(rid, key, value, meets, targets, severity):
    target = targets.get(f'DP001-{rid}', {}).get(key)
    if target is None or value is None:
        return row(rid, NOT_APPLICABLE, 'non mesurable : cible ou mesure absente', severity)
    status = PASS if meets(value, target) else FAIL
    return row(rid, status, f'mesuré {value:.2f}, cible {target}', severity)


# --- attestation -------------------------------------------------------------------------


def assess(root=ROOT, now=None):
    """Every requirement row, and the provenance of the snapshot when it is conforming."""
    now = now or datetime.now(UTC)
    schema = load(root, CONTRACT, yaml.safe_load)
    snapshot = load(root, SNAPSHOT_PATH, json.loads)
    targets, severity = objectives(root)
    inputs = {
        'CT-01': contract_findings(schema),
        'CT-02': [] if isinstance(snapshot, dict) else [f'{SNAPSHOT_PATH} : absent ou illisible'],
    }
    rows = [verdict(rid, findings) for rid, findings in inputs.items()]
    if any(inputs.values()):
        return rows + skipped(CONTENT, UNAVAILABLE) + skipped(SERVICE, UNAVAILABLE, severity), {}
    found = violations(schema, snapshot)
    for rid in ('CT-03', 'CT-04', 'CT-05'):
        rows.append(verdict(rid, [said for keyword, said in found if family(keyword) == rid]))
    rows.append(verdict('DOC-01', dictionary(schema, root)))
    if found:
        late = ('DQ-02', 'DQ-03', 'DQ-08')
        return rows + skipped(late, INVALID) + skipped(SERVICE, INVALID, severity), {}
    rows += [
        verdict('DQ-02', duplicates(snapshot)),
        verdict('DQ-03', reconciliation(snapshot, root)),
        verdict('DQ-08', aggregates(schema, snapshot)),
    ]
    rows += [
        objective(rid, *measure, targets, severity)
        for rid, measure in measures(snapshot, now).items()
    ]
    return rows, {key: snapshot[key] for key in PROVENANCE}


def conforming(rows):
    """No blocking requirement may be failed or left unevaluated."""
    return not any(r['severity'] == BLOCKING and r['status'] in (FAIL, NOT_EVALUATED) for r in rows)


def summary(report):
    lines = [
        f'### DP-001 - conformité au contrat : {report["verdict"]}',
        '',
        '| Exigence | Sévérité | Résultat | Constat |',
        '|---|---|---|---|',
    ]
    lines += [
        f'| {r["id"]} {r["requirement"]} | {r["severity"]} | {r["status"]} | {r["detail"]} |'
        for r in report['requirements']
    ]
    return '\n'.join(lines) + '\n'


def main(root=ROOT, now=None, environ=None):
    environ = os.environ if environ is None else environ
    now = now or datetime.now(UTC)
    rows, provenance = assess(root, now)
    report = dict(
        product_id='DP-001',
        verdict=CONFORMING if conforming(rows) else NOT_CONFORMING,
        checked_at=now.isoformat().replace('+00:00', 'Z'),
        snapshot=provenance,
        requirements=rows,
    )
    atomic_json(root / REPORT_PATH, report)
    text = summary(report)
    print(text + f'\nRapport : {REPORT_PATH}')
    # On GitHub Actions the same table is shown on the run page.
    if environ.get('GITHUB_STEP_SUMMARY'):
        with open(environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as page:
            page.write(text)
    return 0 if report['verdict'] == CONFORMING else 1


if __name__ == '__main__':  # pragma: no cover
    raise SystemExit(main())
