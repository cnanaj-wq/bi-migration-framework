"""Reconcile GitHub issues and project fields; dry run unless --apply."""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import yaml
from backlog_contract import Backlog

ROOT = Path(__file__).resolve().parents[1]
BACKLOG = ROOT / 'config/project_backlog.yaml'
# A hung gh call must fail the run instead of blocking it forever.
GH_TIMEOUT = 120


def gh(*args):
    return subprocess.check_output(
        ['gh', *args], text=True, encoding='utf-8', timeout=GH_TIMEOUT
    ).strip()


def build_body(t, marker):
    return '\n\n'.join(
        [
            marker,
            '## Description\n' + t['description'],
            '## Valeur métier\n' + t['business_value'],
            '## Exigences\n' + ', '.join(t['requirement_ids']),
            '## Critères d’acceptation\n'
            + '\n'.join('- [ ] ' + x for x in t['acceptance_criteria']),
            '## Tags sémantiques\n' + ', '.join(t['tags']),
            '## Dépendances\n' + (', '.join(t['dependencies']) or 'Non renseignées'),
            '## Preuves référencées\n'
            + ('\n'.join('- ' + x for x in t['validation_evidence']) or 'À fournir'),
        ]
    )


QUERY = """query($id: ID!, $cursor: String) {
  node(id: $id) { ... on ProjectV2 {
    items(first: 50, after: $cursor) {
      pageInfo { hasNextPage endCursor }
      nodes { id content { ... on Issue { id } }
        fieldValues(first: 100) {
          pageInfo { hasNextPage }
          nodes {
            ... on ProjectV2ItemFieldTextValue { text field { ... on ProjectV2Field { name } } }
            ... on ProjectV2ItemFieldSingleSelectValue {
              name field { ... on ProjectV2SingleSelectField { name } }
            }
          }
        }
      }
    }
  } }
}"""


def project_items(pid):
    result = {}
    cursor = None
    while True:
        args = ['api', 'graphql', '-f', f'query={QUERY}', '-f', f'id={pid}']
        if cursor:
            args += ['-f', f'cursor={cursor}']
        payload = json.loads(gh(*args))
        if payload.get('errors'):
            raise ValueError(f'GraphQL errors: {payload["errors"]}')
        page = payload['data']['node']['items']
        for item in page['nodes']:
            issue_id = (item.get('content') or {}).get('id')
            if not issue_id:
                continue
            values = item['fieldValues']
            if values['pageInfo']['hasNextPage']:
                raise ValueError('Too many field values; cannot reconcile safely')
            item['values'] = {
                v['field']['name']: v.get('text', v.get('name'))
                for v in values['nodes']
                if v and v.get('field', {}).get('name')
            }
            if issue_id in result:
                raise ValueError(f'Duplicate project membership: {issue_id}')
            result[issue_id] = item
        if not page['pageInfo']['hasNextPage']:
            return result
        nxt = page['pageInfo']['endCursor']
        if not nxt or nxt == cursor:
            raise ValueError('Missing or repeated pagination cursor')
        cursor = nxt


def wait_for_project_item(pid, item_id, *, attempts=5, base_delay=1.0, sleep=time.sleep):
    """Refresh remote membership, retry only missing read results, never writes."""
    if attempts < 1 or base_delay < 0:
        raise ValueError('Invalid read retry configuration')
    for attempt in range(1, attempts + 1):
        fresh = next((i for i in project_items(pid).values() if i['id'] == item_id), None)
        if fresh is not None:
            return fresh
        if attempt < attempts:
            delay = min(base_delay * 2 ** (attempt - 1), 30)
            print(f'  RETRY_READ {attempt}/{attempts} item={item_id} delay={delay:g}s', flush=True)
            sleep(delay)
    raise ValueError(f'Project membership not visible after {attempts} reads: {item_id}')


def desired_fields(task, issue_state=None):
    status = task['initial_status']
    # Never reopen/close an existing issue merely from the YAML seed status.
    if issue_state == 'closed':
        status = 'Done'
    elif issue_state == 'open' and status == 'Done':
        status = 'Todo'
    return {
        'Priority': task['priority'],
        'Phase': task['phase'],
        'Requirement ID': ', '.join(task['requirement_ids']),
        'Validation Evidence': '; '.join(task['validation_evidence']),
        'Status': status,
    }


def field_plan(desired, current, *, new_issue=False):
    """Return missing fields to fill and differences to report, never overwrite existing values."""
    repairs, differences = {}, {}
    for key, value in desired.items():
        if not value:
            continue
        actual = current.get(key)
        if actual is None or actual == '' or (new_issue and key == 'Status' and actual != value):
            repairs[key] = value
        elif actual != value:
            differences[key] = (actual, value)
    return repairs, differences


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=int, required=True)
    parser.add_argument('--limit', type=int)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--read-attempts', type=int, default=5)
    parser.add_argument('--read-backoff', type=float, default=1.0)
    args = parser.parse_args(argv)
    if args.read_attempts < 1 or not 0 <= args.read_backoff <= 30:
        parser.error('read attempts must be positive; backoff must be between 0 and 30 seconds')
    if args.limit is not None and args.limit < 1:
        parser.error('--limit must be positive')
    data = Backlog.model_validate(
        yaml.safe_load(BACKLOG.read_text(encoding='utf-8-sig'))
    ).model_dump()
    print(f'Contract valid: {len(data["issues"])} tickets', flush=True)
    owner = data['project']['owner']
    repo = owner + '/' + data['project']['repository']
    tasks = data['issues'][: args.limit]
    fields = {
        f['name']: f
        for f in json.loads(
            gh(
                'project',
                'field-list',
                str(args.project),
                '--owner',
                owner,
                '--format',
                'json',
                '--limit',
                '100',
            )
        )['fields']
    }
    project = json.loads(
        gh('project', 'view', str(args.project), '--owner', owner, '--format', 'json')
    )
    if project['title'] != data['project']['name']:
        raise ValueError('Project title does not match backlog')
    pid = project['id']
    for key in ('Priority', 'Phase', 'Requirement ID', 'Validation Evidence', 'Status'):
        if key not in fields:
            raise ValueError(f'Missing field: {key}')

    def normalize(field, value):
        opts = {x['name']: x['id'] for x in fields[field]['options']}
        if field == 'Status' and value == 'Backlog' and value not in opts:
            value = 'Todo'
        if value not in opts:
            raise ValueError(f'Unknown option {field}: {value}')
        return value

    def edit(item, field, value):
        if field in ('Priority', 'Phase', 'Status'):
            flag = '--single-select-option-id'
            value = next(x['id'] for x in fields[field]['options'] if x['name'] == value)
        else:
            flag = '--text'
        gh(
            'project',
            'item-edit',
            '--id',
            item,
            '--project-id',
            pid,
            '--field-id',
            fields[field]['id'],
            flag,
            value,
        )

    raw = gh('api', '--paginate', '--slurp', f'repos/{repo}/issues?state=all&per_page=100')
    existing = [i for page in json.loads(raw) for i in page if 'pull_request' not in i]
    items = project_items(pid)
    plan = []
    for t in tasks:
        marker = f'<!-- backlog-id:{t["id"]} -->'
        matches = [i for i in existing if marker in (i.get('body') or '')]
        if len(matches) > 1:
            raise ValueError(f'Duplicate issues for {t["id"]}')
        issue = matches[0] if matches else None
        if not issue and any((i.get('title') or '').startswith(f'[{t["id"]}]') for i in existing):
            raise ValueError(f'Issue with matching title but missing marker: {t["id"]}')
        desired = desired_fields(t, issue['state'] if issue else None)
        for key in ('Priority', 'Phase', 'Status'):
            desired[key] = normalize(key, desired[key])
        item = items.get(issue['node_id']) if issue else None
        repairs, differences = field_plan(desired, item['values'] if item else {})
        plan.append((t, marker, issue, item, desired, repairs, differences))
    counts = dict(created=0, linked=0, repaired=0, preserved=0, review=0)
    for t, marker, issue, item, desired, repairs, differences in plan:
        print('EXISTS' if issue else 'CREATE', t['id'], t['title'], flush=True)
        if not item:
            print('  LINK project', flush=True)
        for key, value in repairs.items():
            print(f'  FILL {key}: {value}', flush=True)
        for key, (actual, expected) in differences.items():
            print(f'  PRESERVE {key}: {actual!r} (seed/state: {expected!r})', flush=True)
            counts['preserved'] += 1
        if issue and (
            (
                issue['state'] == 'closed'
                and item
                and item['values'].get('Status') not in (None, '', 'Done')
            )
            or (
                issue['state'] == 'open'
                and (
                    t['initial_status'] == 'Done'
                    or (item and item['values'].get('Status') == 'Done')
                )
            )
        ):
            print('  REVIEW issue state/status; no automatic closure or reopening', flush=True)
            counts['review'] += 1
        if not args.apply:
            continue
        new = issue is None
        if new:
            url = gh(
                'issue',
                'create',
                '--repo',
                repo,
                '--title',
                f'[{t["id"]}] {t["title"]}',
                '--body',
                build_body(t, marker),
            )
            counts['created'] += 1
            print('  CREATED', url, flush=True)
        else:
            url = issue['html_url']
        if not item:
            item_id = json.loads(
                gh(
                    'project',
                    'item-add',
                    str(args.project),
                    '--owner',
                    owner,
                    '--url',
                    url,
                    '--format',
                    'json',
                )
            )['id']
            counts['linked'] += 1
            print('  LINKED', item_id, flush=True)
        else:
            item_id = item['id']
        # Refresh after adding (native workflows may have populated default fields).
        fresh = wait_for_project_item(
            pid, item_id, attempts=args.read_attempts, base_delay=args.read_backoff
        )
        repairs, _ = field_plan(desired, fresh['values'], new_issue=new)
        # For newly linked existing issues, preserve even default Status;
        # report mismatch on next run.
        for key, value in repairs.items():
            edit(item_id, key, value)
            counts['repaired'] += 1
            print(f'  FILLED {key}', flush=True)
        if new and t['initial_status'] == 'Done':
            gh('issue', 'close', url, '--repo', repo)
        print('  Reconciled:', url, flush=True)
    print('Summary:', json.dumps(counts), flush=True)
    print('Applied' if args.apply else 'Dry run: no remote changes', flush=True)


def cli(argv=None):
    """Run main and turn every expected failure into exit code 1, never a traceback."""
    try:
        main(argv)
    except (ValueError, KeyError, OSError, yaml.YAMLError, subprocess.SubprocessError) as exc:
        print(f'FAILED: {exc}; inspect remote state before retry', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(cli())
