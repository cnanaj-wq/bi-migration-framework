"""Preflight validation: verify every prerequisite before a run and report all findings at once.

Local checks never touch the network. Remote checks are read-only.
The preflight answers "is everything in place to start?"; data quality stays with the
Quality Gate of each data product.
"""

import argparse
import json
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import yaml
from backlog_contract import Backlog
from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
BACKLOG = ROOT / 'config/project_backlog.yaml'
CONTRACT = ROOT / 'data_products/dp_001_project_delivery/data_contract.yaml'
COMPANIONS = ('product.yaml', 'data_quality_rules.yaml', 'service_level_objectives.yaml')
PRODUCT_ID = 'DP-001'
PROJECT = 2
GH_TIMEOUT = 120
MAX_CONTRACT_ERRORS = 10

SELECT_FIELDS = ('Priority', 'Phase', 'Status')
REQUIRED_FIELDS = (*SELECT_FIELDS, 'Requirement ID', 'Validation Evidence')
# The synchronization may set these statuses whatever the backlog seed says.
ALWAYS_NEEDED_STATUSES = ('Todo', 'Done')
PROFILES = {
    'sync': dict(contract=False, tools=('gh',)),
    'dp001': dict(contract=True, tools=('git', 'gh')),
    'all': dict(contract=True, tools=('git', 'gh')),
}


@dataclass(frozen=True)
class Finding:
    """One blocking prerequisite that is not met."""

    code: str
    target: str
    message: str

    def __str__(self):
        return f'[{self.code}] {self.target}: {self.message}'


class PreflightError(ValueError):
    """Raised when at least one prerequisite is missing; carries every finding."""

    def __init__(self, findings):
        self.findings = list(findings)
        super().__init__(format_findings(self.findings))


def format_findings(findings):
    lines = [f'Preflight failed ({len(findings)} finding(s)):']
    return '\n'.join(lines + [f'  - {f}' for f in findings])


def ensure(findings):
    """Raise PreflightError listing every finding; do nothing when the list is empty."""
    if findings:
        raise PreflightError(findings)


def display(path):
    """Path relative to the repository; never expose an absolute local path."""
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return Path(path).name


# --- local checks (no network) ----------------------------------------------------------


def check_file(path):
    """PF-01: the file exists, is a regular file and is not empty."""
    target = display(path)
    try:
        if not path.exists():
            return [Finding('PF-01', target, 'file not found')]
        if not path.is_file():
            return [Finding('PF-01', target, 'not a regular file')]
        if path.stat().st_size == 0:
            return [Finding('PF-01', target, 'file is empty')]
    except OSError as exc:
        return [Finding('PF-01', target, f'file not accessible ({type(exc).__name__})')]
    return []


def read_yaml(path):
    """PF-01/PF-02: return (mapping, findings); the mapping is None when unusable."""
    findings = check_file(path)
    if findings:
        return None, findings
    target = display(path)
    try:
        data = yaml.safe_load(path.read_text(encoding='utf-8-sig'))
    except (OSError, UnicodeDecodeError) as exc:
        return None, [Finding('PF-02', target, f'file not readable ({type(exc).__name__})')]
    except yaml.YAMLError as exc:
        mark = getattr(exc, 'problem_mark', None)
        where = f' at line {mark.line + 1}, column {mark.column + 1}' if mark else ''
        return None, [Finding('PF-02', target, f'invalid YAML{where}')]
    if not isinstance(data, dict):
        return None, [Finding('PF-02', target, 'expected a YAML mapping at top level')]
    return data, []


def check_backlog(path):
    """PF-03: the backlog honours its Pydantic contract. Returns (validated dict, findings)."""
    data, findings = read_yaml(path)
    if findings:
        return None, findings
    target = display(path)
    try:
        return Backlog.model_validate(data).model_dump(), []
    except ValidationError as exc:
        errors = exc.errors(include_url=False, include_input=False, include_context=False)
        findings = [
            Finding('PF-03', target, f'{".".join(map(str, e["loc"])) or "backlog"}: {e["msg"]}')
            for e in errors[:MAX_CONTRACT_ERRORS]
        ]
        if len(errors) > MAX_CONTRACT_ERRORS:
            more = len(errors) - MAX_CONTRACT_ERRORS
            findings.append(Finding('PF-03', target, f'{more} more contract violation(s)'))
        return None, findings


def check_contract(path):
    """PF-04: the data contract is a valid JSON Schema with the structure the engine reads."""
    schema, findings = read_yaml(path)
    if findings:
        return findings
    target = display(path)
    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError as exc:
        return [Finding('PF-04', target, f'not a valid JSON Schema: {exc.message}')]
    properties = schema.get('properties')
    properties = properties if isinstance(properties, dict) else {}
    findings = []
    records = properties.get('records')
    if not isinstance(records, dict) or not isinstance(records.get('items'), dict):
        findings.append(Finding('PF-04', target, 'properties.records.items is missing'))
    metrics = properties.get('metrics')
    metrics = metrics.get('properties') if isinstance(metrics, dict) else None
    metrics = metrics if isinstance(metrics, dict) else {}
    for key in ('by_status', 'by_phase', 'by_priority'):
        section = metrics.get(key)
        if not isinstance(section, dict) or not isinstance(section.get('required'), list):
            name = f'properties.metrics.properties.{key}.required'
            findings.append(Finding('PF-04', target, f'{name} is missing'))
    return findings


def check_companions(folder, product_id=PRODUCT_ID):
    """PF-05: the product descriptors exist, are readable and describe the same product."""
    findings = []
    for name in COMPANIONS:
        path = folder / name
        data, issues = read_yaml(path)
        findings += issues
        if data is not None and data.get('product_id') != product_id:
            findings.append(Finding('PF-05', display(path), f'product_id must be {product_id}'))
    return findings


def check_tools(names, which=None):
    """PF-06: every required command-line tool is installed."""
    which = which or shutil.which
    return [
        Finding('PF-06', name, 'command not found on PATH') for name in names if not which(name)
    ]


def local_findings(profile='all', *, backlog=None, contract=None, tools=None):
    """Run every local check of a profile and return all findings, never raising."""
    settings = PROFILES[profile]
    _, findings = check_backlog(backlog or BACKLOG)
    if settings['contract']:
        contract = contract or CONTRACT
        findings += check_contract(contract)
        findings += check_companions(contract.parent)
    findings += check_tools(settings['tools'] if tools is None else tools)
    return findings


# --- remote checks (read-only) ----------------------------------------------------------


def gh_json(*args):
    """Read-only gh call returning parsed JSON; bounded so a hung call fails the run."""
    return json.loads(subprocess.check_output(['gh', *args], encoding='utf-8', timeout=GH_TIMEOUT))


def needed_options(backlog, available_statuses):
    """Options each single-select field must offer for this backlog."""
    issues = backlog['issues']
    statuses = set(ALWAYS_NEEDED_STATUSES)
    for issue in issues:
        status = issue['initial_status']
        # 'Backlog' falls back to 'Todo' when the board has no such column.
        statuses.add('Todo' if status == 'Backlog' and status not in available_statuses else status)
    return {
        'Priority': sorted({i['priority'] for i in issues}),
        'Phase': sorted({i['phase'] for i in issues}),
        'Status': sorted(statuses),
    }


def check_project(project, fields, backlog):
    """PF-11/12/13: the project matches the backlog and offers every field and option used."""
    target = 'GitHub Project'
    findings = []
    if not project.get('id'):
        findings.append(Finding('PF-11', target, 'Project id is missing'))
    if project.get('title') != backlog['project']['name']:
        findings.append(Finding('PF-11', target, 'Project title does not match backlog'))
    for key in REQUIRED_FIELDS:
        if key not in fields:
            findings.append(Finding('PF-12', target, f'Missing field: {key}'))
    options = {}
    for key in SELECT_FIELDS:
        if key not in fields:
            continue
        raw = fields[key].get('options')
        if not isinstance(raw, list):
            findings.append(Finding('PF-13', target, f'Field is not a single select: {key}'))
            continue
        options[key] = {o.get('name') for o in raw if isinstance(o, dict)}
    needed = needed_options(backlog, options.get('Status', set()))
    for key, available in options.items():
        for value in needed[key]:
            if value not in available:
                findings.append(Finding('PF-13', target, f'Unknown option {key}: {value}'))
    return findings


def remote_state(backlog, number, fetch=None):
    """Authenticate, read the project and its fields. Returns (findings, project, fields).

    Every gh failure becomes a finding: the caller gets a clear report, never a traceback.
    """
    fetch = fetch or gh_json
    owner = backlog['project']['owner']
    target = f'GitHub Project {number}'

    def call(code, where, *args):
        try:
            return fetch(*args), []
        except (subprocess.SubprocessError, OSError, ValueError) as exc:
            return None, [Finding(code, where, f'gh call failed ({type(exc).__name__})')]

    user, findings = call('PF-10', 'GitHub authentication', 'api', 'user')
    if not findings and not (isinstance(user, dict) and user.get('login')):
        findings = [Finding('PF-10', 'GitHub authentication', 'no authenticated GitHub user')]
    if findings:
        return findings, {}, {}
    scope = (str(number), '--owner', owner, '--format', 'json')
    project, failed = call('PF-11', target, 'project', 'view', *scope)
    listing, more = call('PF-12', target, 'project', 'field-list', *scope, '--limit', '100')
    findings = failed + more
    if findings:
        return findings, {}, {}
    raw = listing.get('fields') if isinstance(listing, dict) else None
    if not isinstance(project, dict) or not isinstance(raw, list):
        return [Finding('PF-11', target, 'unexpected response from gh')], {}, {}
    fields = {f['name']: f for f in raw if isinstance(f, dict) and f.get('name')}
    return check_project(project, fields, backlog), project, fields


# --- command line -----------------------------------------------------------------------


def write_report(path, findings, remote):
    report = dict(
        status='FAIL' if findings else 'PASS',
        remote_checked=remote,
        findings=[asdict(f) for f in findings],
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--profile', choices=sorted(PROFILES), default='all')
    parser.add_argument('--remote', action='store_true', help='Also run read-only GitHub checks')
    parser.add_argument('--project', type=int, default=PROJECT)
    parser.add_argument('--report', type=Path, help='Write a JSON report to this path')
    args = parser.parse_args(argv)
    findings = local_findings(args.profile)
    remote = False
    if args.remote and not findings:
        backlog, _ = check_backlog(BACKLOG)
        findings, _, _ = remote_state(backlog, args.project)
        remote = True
    elif args.remote:
        print('Remote checks skipped: fix local findings first', file=sys.stderr)
    if args.report:
        try:
            write_report(args.report, findings, remote)
        except OSError as exc:
            print(f'Preflight report not written ({type(exc).__name__})', file=sys.stderr)
            return 1
    if findings:
        print(format_findings(findings), file=sys.stderr)
        return 1
    scope = 'local and remote' if remote else 'local'
    print(f'Preflight PASS | profile={args.profile} | checks={scope}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
