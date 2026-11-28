"""DP-001: collect read-only GitHub data, validate and publish a local snapshot."""

import argparse
import json
import logging
import os
import re
import subprocess
import tempfile
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import preflight
import yaml
from backlog_contract import Backlog
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / 'data_products/dp_001_project_delivery/data_contract.yaml'
BACKLOG = ROOT / 'config/project_backlog.yaml'
# Output locations, relative to the repository; SNAPSHOT_PATH is declared in product.yaml.
SNAPSHOT_PATH = 'reports/project_progress.json'
REPORT_PATH = 'reports/dp001_quality.json'
REPO = 'cnanaj-wq/bi-migration-framework'
PROJECT = 2
MARKER = re.compile(r'<!-- backlog-id:(LAB\d{2}-\d{3}) -->')
LOG = logging.getLogger('dp001')


class QualityError(ValueError):
    """A blocking data quality rule failed."""


def command(*args):
    # Never echo command output or credentials on failure.
    return subprocess.check_output(args, cwd=ROOT, encoding='utf-8', timeout=120)


def gh(*args):
    return json.loads(command('gh', *args))


def load_backlog():
    local = yaml.safe_load(BACKLOG.read_text(encoding='utf-8-sig'))
    revision = command('git', 'rev-parse', 'HEAD').strip()
    committed = yaml.safe_load(command('git', 'show', f'{revision}:config/project_backlog.yaml'))
    if local != committed:
        raise QualityError('DQ-01: commit backlog before collecting a snapshot')
    return Backlog.model_validate(local).model_dump(), revision


QUERY = """query($id: ID!, $cursor: String) {
  node(id: $id) { ... on ProjectV2 {
    items(first: 50, after: $cursor) {
      totalCount pageInfo { hasNextPage endCursor }
      nodes { id content { __typename ... on Issue { id repository { nameWithOwner } } }
        fieldValues(first: 100) { pageInfo { hasNextPage } nodes {
          ... on ProjectV2ItemFieldTextValue { text field { ... on ProjectV2Field { name } } }
          ... on ProjectV2ItemFieldSingleSelectValue {
            name field { ... on ProjectV2SingleSelectField { name } }
          }
        } }
      }
    }
  } }
}"""


def collect_project(pid, fetch=None):
    # Resolve gh at call time so a replaced client is always honoured.
    fetch = fetch or gh
    cursor = None
    seen = set()
    nodes = []
    expected = None
    while True:
        args = ['api', 'graphql', '-f', f'query={QUERY}', '-f', f'id={pid}']
        if cursor:
            args += ['-f', f'cursor={cursor}']
        payload = fetch(*args)
        if payload.get('errors'):
            raise QualityError('DQ-04: GraphQL errors')
        page = payload['data']['node']['items']
        if expected is None:
            expected = page['totalCount']
        if expected != page['totalCount']:
            raise QualityError('DQ-04: project count changed during collection')
        for item in page['nodes']:
            if item['id'] in seen:
                raise QualityError('DQ-04: duplicate item across pages')
            seen.add(item['id'])
            values = item['fieldValues']
            if values['pageInfo']['hasNextPage']:
                raise QualityError('DQ-04: incomplete field values')
            item['values'] = {
                v['field']['name']: v.get('text', v.get('name'))
                for v in values['nodes']
                if v and v.get('field', {}).get('name')
            }
            nodes.append(item)
        info = page['pageInfo']
        if not info['hasNextPage']:
            if len(nodes) != expected:
                raise QualityError('DQ-04: incomplete project pagination')
            return nodes
        nxt = info['endCursor']
        if not nxt or nxt == cursor:
            raise QualityError('DQ-04: invalid cursor')
        cursor = nxt


def collect_remote(backlog):
    project = gh('project', 'view', str(PROJECT), '--owner', 'cnanaj-wq', '--format', 'json')
    if project['title'] != backlog['project']['name']:
        raise QualityError('DQ-03: unexpected project title')
    pages = gh('api', '--paginate', '--slurp', f'repos/{REPO}/issues?state=all&per_page=100')
    if not isinstance(pages, list) or not all(isinstance(p, list) for p in pages):
        raise QualityError('DQ-04: invalid issues pagination response')
    issues = [i for page in pages for i in page if 'pull_request' not in i]
    return issues, collect_project(project['id'])


def metrics_for(records, expected, schema):
    defs = schema['properties']['metrics']['properties']
    done = [r for r in records if r['status'] == 'Done']
    evidence = sum(r['evidence_present'] for r in done)
    result = dict(
        expected_count=expected,
        matched_count=len(records),
        done_count=len(done),
        evidence_done_count=evidence,
        progress_ratio=len(done) / expected if expected else None,
        evidence_ratio=evidence / len(done) if done else None,
    )
    for key in ('status', 'phase', 'priority'):
        counts = Counter(r[key] for r in records)
        result['by_' + key] = {k: counts[k] for k in defs['by_' + key]['required']}
    return result


def description(body):
    match = re.search(r'^## Description\s*\n(.*?)(?=\n## |\Z)', body, re.M | re.S)
    return ' '.join(match.group(1).split()) if match else ''


def build_snapshot(backlog, issues, items, schema, revision):
    tasks = {t['id']: t for t in backlog['issues']}
    if len(tasks) != len(backlog['issues']):
        raise QualityError('DQ-02: duplicate backlog identity')
    if backlog['project']['owner'] + '/' + backlog['project']['repository'] != REPO:
        raise QualityError('DQ-03: unauthorized repository')
    mapped = {}
    warnings = []
    numbers = set()
    for issue in issues:
        if issue['number'] in numbers:
            raise QualityError('DQ-02: duplicate issue number')
        numbers.add(issue['number'])
        markers = MARKER.findall(issue.get('body') or '')
        title_id = re.match(r'^\[(LAB\d{2}-\d{3})\]', issue.get('title') or '')
        if len(markers) > 1 or (title_id and title_id[1] in tasks and markers != [title_id[1]]):
            raise QualityError('DQ-03: ambiguous issue identity')
        if not markers or markers[0] not in tasks:
            warnings.append('DQ-03: out-of-scope issue excluded')
            continue
        key = markers[0]
        if key in mapped:
            raise QualityError(f'DQ-02: duplicate identity {key}')
        mapped[key] = issue
    memberships = {}
    for item in items:
        content = item.get('content') or {}
        key = content.get('id')
        if (
            content.get('__typename') != 'Issue'
            or (content.get('repository') or {}).get('nameWithOwner') != REPO
        ):
            warnings.append('DQ-03: out-of-scope project item excluded')
            continue
        if key in memberships:
            raise QualityError('DQ-02: duplicate project membership')
        memberships[key] = item['values']
    matched_nodes = {i['node_id'] for i in mapped.values()}
    if memberships.keys() - matched_nodes:
        warnings.append('DQ-03: additional project issues excluded')
    records = []
    for key, task in tasks.items():
        if key not in mapped or mapped[key]['node_id'] not in memberships:
            raise QualityError(f'DQ-03: missing issue or membership for {key}')
        issue = mapped[key]
        fields = memberships[issue['node_id']]
        requirements = [
            s.strip() for s in (fields.get('Requirement ID') or '').split(',') if s.strip()
        ]
        if not requirements or any(
            not re.fullmatch(r'(BR|FR|NFR)-[A-Z0-9-]+', x) for x in requirements
        ):
            raise QualityError(f'DQ-05: invalid requirements for {key}')
        record = dict(
            backlog_id=key,
            issue_number=issue['number'],
            issue_state=issue['state'].upper(),
            status=fields.get('Status'),
            phase=fields.get('Phase'),
            priority=fields.get('Priority'),
            requirement_ids=requirements,
            evidence_present=bool((fields.get('Validation Evidence') or '').strip()),
        )
        # Validate before aggregation; no raw body/title/evidence enters output.
        if not Draft202012Validator(schema['properties']['records']['items']).is_valid(record):
            raise QualityError(f'DQ-05/09: invalid allowed fields for {key}')
        if (
            issue['title'] != f'[{key}] {task["title"]}'
            or description(issue.get('body') or '') != ' '.join(task['description'].split())
            or record['phase'] != task['phase']
            or record['priority'] != task['priority']
            or set(requirements) != set(task['requirement_ids'])
        ):
            warnings.append(f'DQ-06: metadata drift {key}')
        if (record['status'] == 'Done') != (record['issue_state'] == 'CLOSED'):
            warnings.append(f'DQ-07: issue/status mismatch {key}')
        records.append(record)
    result = dict(
        product_id='DP-001',
        schema_version='1.0.0',
        snapshot_at=datetime.now(UTC).isoformat().replace('+00:00', 'Z'),
        run_id=str(uuid4()),
        source_revision=revision,
        repository=REPO,
        project_number=PROJECT,
        records=records,
        metrics=metrics_for(records, len(tasks), schema),
    )
    validate_snapshot(result, schema)
    return result, warnings


def validate_snapshot(snapshot, schema):
    if not Draft202012Validator(schema, format_checker=FormatChecker()).is_valid(snapshot):
        raise QualityError('DQ-01/09: snapshot schema rejected')
    records = snapshot['records']
    for key in ('backlog_id', 'issue_number'):
        if len({r[key] for r in records}) != len(records):
            raise QualityError('DQ-02: duplicate snapshot identity')
    if snapshot['metrics'] != metrics_for(records, len(records), schema):
        raise QualityError('DQ-08: aggregate reconciliation failed')


def atomic_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(
            mode='w', encoding='utf-8', dir=path.parent, delete=False
        ) as f:
            tmp = Path(f.name)
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write('\n')
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--publish', action='store_true', help='Publish local JSON only; never writes GitHub'
    )
    args = parser.parse_args(argv)
    report = ROOT / REPORT_PATH
    try:
        # Preflight: every prerequisite is checked and reported before any collection.
        preflight.ensure(preflight.local_findings('dp001', backlog=BACKLOG, contract=CONTRACT))
        schema = yaml.safe_load(CONTRACT.read_text(encoding='utf-8'))
        Draft202012Validator.check_schema(schema)
        backlog, revision = load_backlog()
        preflight.ensure(preflight.remote_state(backlog, PROJECT, gh)[0])
        issues, items = collect_remote(backlog)
        snapshot, warnings = build_snapshot(backlog, issues, items, schema, revision)
        if args.publish:
            atomic_json(ROOT / SNAPSHOT_PATH, snapshot)
        atomic_json(
            report,
            dict(
                status='PASS',
                run_id=snapshot['run_id'],
                warnings=warnings,
                metrics=snapshot['metrics'],
                published=args.publish,
                snapshot_path=SNAPSHOT_PATH if args.publish else None,
            ),
        )
        print(json.dumps(snapshot['metrics'], ensure_ascii=False, indent=2))
        print(f'Quality Gate PASS | warnings={len(warnings)} | published={args.publish}')
        # Say where the outputs are: nobody should have to guess the folder.
        print(f'Quality report: {REPORT_PATH}')
        print(f'Snapshot: {SNAPSHOT_PATH}' if args.publish else 'Snapshot: not published')
    except Exception as exc:
        # Avoid leaking arbitrary API payloads or source data.
        known = (QualityError, preflight.PreflightError)
        reason = str(exc) if isinstance(exc, known) else type(exc).__name__
        atomic_json(report, dict(status='FAIL', reason=reason, published=False))
        LOG.error('Quality Gate FAIL: %s (report: %s)', reason, REPORT_PATH)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
