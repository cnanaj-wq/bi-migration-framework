"""Objective checks behind the human acceptance criteria of LAB 00.

A human criterion such as "three views integrated and coherent" has a part a machine can
settle (the three documents exist and are linked) and a part it cannot (coherence). These
checks cover the first part only. They never turn a missing deliverable into a PASS.

Usage: python scripts/acceptance_checks.py <check>
Exit code 0: nothing found. 1: findings listed on stdout. 2: unknown check.
Findings only quote repository-relative paths.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
BACKLOG = 'config/project_backlog.yaml'
ARCHITECTURE = 'docs/04_solution_architecture.md'
DIAGRAMS = 'architecture/diagrams'
ADR_DIR = 'architecture/adr'
REQUIREMENT_DOCS = (
    'docs/01_business_requirements.md',
    'docs/02_functional_requirements.md',
    'docs/03_non_functional_requirements.md',
    'docs/12_glossary.md',
)
RTM = 'docs/13_requirements_traceability.md'
CRITERIA = 'docs/14_acceptance_criteria.md'
README = 'README.md'
REGISTER = 'docs/acceptance/lab00/04_anomaly_register.md'
DASHBOARD = 'dashboards/project_delivery_dashboard.svg'
PROGRESS_WORKFLOW = 'update_progress.yml'
VIEWS = ('c1', 'c2', 'c3')
PHASE = 'LAB 00'
APPROVED = ('approuvé', 'validé')
SETTLED = ('corrigé', 'risque accepté')
ADR_SECTIONS = ('option', 'décision', 'conséquence')
SHOWN = 5
SCAN_LIMIT = 1_000_000
TIMEOUT = 60

LINK = re.compile(r'\]\(([^)\s#]+)')
STATUS = re.compile(r'\*\*Statut\s*:\*\*([^\\\n]*)')
ADR_ID = re.compile(r'\bADR-\d{3}\b')
SECRET = re.compile(
    r'ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{22,}|AKIA[0-9A-Z]{16}'
    r'|-----BEGIN [A-Z ]*PRIVATE KEY-----'
)


def text(root, relative):
    path = root / relative
    return path.read_text(encoding='utf-8', errors='replace') if path.is_file() else ''


def empty(root, paths):
    return [f'{path} : absent ou vide' for path in paths if not text(root, path).strip()]


def broken_links(root, source):
    """Relative links of a document that lead to a missing or empty file."""
    base = (root / source).parent
    findings = []
    for target in LINK.findall(text(root, source)):
        if '://' in target or target.startswith('mailto:'):
            continue
        path = base / target
        if not path.is_file() or not path.stat().st_size:
            findings.append(f'{source} : lien vers {target} absent ou vide')
    return findings


def status(body):
    found = STATUS.search(body)
    return found.group(1).strip() if found else ''


def issues(root):
    """Backlog issues; an unreadable backlog yields none, which every caller reports."""
    try:
        data = yaml.safe_load(text(root, BACKLOG))
    except yaml.YAMLError:
        return []
    found = data.get('issues') if isinstance(data, dict) else None
    return [issue for issue in found if isinstance(issue, dict)] if isinstance(found, list) else []


def requirement_ids(found):
    return sorted({str(rid) for issue in found for rid in issue.get('requirement_ids') or []})


def missing(label, wanted, body, source):
    """One finding naming the first identifiers a document does not mention."""
    absent = [item for item in wanted if item not in body]
    if not absent:
        return []
    shown = ', '.join(absent[:SHOWN]) + ('…' if len(absent) > SHOWN else '')
    return [f'{source} : {len(absent)} {label} sur {len(wanted)} absent(s) ({shown})']


def call(run, argv, root):
    """stdout of a read-only command, or None when it failed or could not run."""
    try:
        done = run(
            argv,
            cwd=root,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            timeout=TIMEOUT,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


# --- checks ------------------------------------------------------------------------------


def architecture_views(root, run):
    """REC-002: the C1, C2 and C3 views exist and the architecture document links them."""
    findings = empty(root, [ARCHITECTURE])
    body = text(root, ARCHITECTURE)
    for view in VIEWS:
        files = [f for f in sorted((root / DIAGRAMS).glob(f'{view}_*.md')) if f.stat().st_size]
        if not files:
            findings.append(f'Vue {view.upper()} : aucun document {DIAGRAMS}/{view}_*.md non vide')
        elif not any(f.name in body for f in files):
            findings.append(f'Vue {view.upper()} : non référencée dans {ARCHITECTURE}')
    return findings + broken_links(root, ARCHITECTURE)


def requirements_baseline(root, run):
    """REC-003: requirement documents are written, approved, and define every tracked id."""
    findings = empty(root, REQUIREMENT_DOCS)
    for doc in REQUIREMENT_DOCS:
        body = text(root, doc)
        state = status(body)
        if body.strip() and not state.lower().startswith(APPROVED):
            findings.append(f'{doc} : statut « {state or "absent"} », version approuvée attendue')
    wanted = requirement_ids(issues(root))
    if not wanted:
        return [*findings, f'{BACKLOG} : aucune exigence lisible']
    body = ''.join(text(root, doc) for doc in REQUIREMENT_DOCS)
    return findings + missing('exigence(s) du backlog', wanted, body, 'docs/01 à docs/03')


def decision_records(root, run):
    """REC-004: every cited ADR has its own complete record and linked diagrams exist."""
    records = sorted((root / ADR_DIR).glob('ADR-*.md'))
    findings = [] if records else [f'{ADR_DIR} : aucun ADR']
    for record in records:
        relative = f'{ADR_DIR}/{record.name}'
        body = text(root, relative)
        if not status(body):
            findings.append(f'{relative} : statut absent')
        headings = [line.lower() for line in body.splitlines() if line.startswith('#')]
        for section in ADR_SECTIONS:
            if not any(section in heading for heading in headings):
                findings.append(f'{relative} : section « {section} » absente')
        findings += broken_links(root, relative)
    sources = [
        README,
        *sorted(p.relative_to(root).as_posix() for p in (root / 'docs').glob('*.md')),
    ]
    cited = sorted({adr for source in sources for adr in ADR_ID.findall(text(root, source))})
    names = ' '.join(record.name for record in records)
    findings += missing('ADR cité(s)', cited, names, ADR_DIR)
    return findings + broken_links(root, README)


def traceability_matrix(root, run):
    """REC-006: the RTM covers every tracked requirement, the criteria every LAB 00 ticket."""
    findings = empty(root, [RTM, CRITERIA])
    found = issues(root)
    wanted = requirement_ids(found)
    if not wanted:
        return [*findings, f'{BACKLOG} : aucune exigence lisible']
    tickets = sorted(str(i.get('id')) for i in found if i.get('phase') == PHASE)
    if text(root, RTM).strip():
        findings += missing('exigence(s) du backlog', wanted, text(root, RTM), RTM)
    if text(root, CRITERIA).strip():
        findings += missing(f'ticket(s) {PHASE}', tickets, text(root, CRITERIA), CRITERIA)
    return findings


def scheduled_refresh(root, run):
    """REC-009: the dashboard is published and a scheduled refresh has succeeded on GitHub."""
    findings = empty(root, [DASHBOARD])
    if DASHBOARD not in text(root, README):
        findings.append(f'{README} : image {DASHBOARD} non référencée')
    argv = ['gh', 'run', 'list', '--workflow', PROGRESS_WORKFLOW, '--event', 'schedule']
    output = call(run, [*argv, '--status', 'success', '--limit', '1', '--json', 'databaseId'], root)
    try:
        runs = json.loads(output) if output is not None else None
    except ValueError:
        runs = None
    if not isinstance(runs, list):
        findings.append(f'{PROGRESS_WORKFLOW} : historique des runs illisible (gh)')
    elif not runs:
        findings.append(f'{PROGRESS_WORKFLOW} : aucun run planifié réussi observé')
    return findings


def security_baseline(root, run):
    """REC-010: no known secret pattern in tracked files, locked dependencies, P0 risks decided.

    A pattern scan shows that no known secret format was found; it cannot prove that the
    repository holds no secret at all. That residual judgement stays with the reviewer.
    """
    findings = empty(root, ['uv.lock'])
    listing = call(run, ['git', 'ls-files'], root)
    if listing is None:
        findings.append('Fichiers suivis : liste illisible (git)')
    for relative in (listing or '').splitlines():
        path = root / relative
        name = Path(relative).name
        if name == '.env' or name.startswith('.env.') and name != '.env.example':
            findings.append(f'{relative} : fichier d’environnement suivi par git')
        if (
            path.is_file()
            and path.stat().st_size <= SCAN_LIMIT
            and SECRET.search(text(root, relative))
        ):
            findings.append(f'{relative} : motif de secret connu détecté')
    rows = [
        line.split('|') for line in text(root, REGISTER).splitlines() if line.startswith('| AN-')
    ]
    if not rows:
        findings.append(f'{REGISTER} : aucune anomalie lisible')
    for cells in rows:
        cells = [cell.strip() for cell in cells]
        if len(cells) > 4 and cells[3] == 'P0' and not cells[4].lower().startswith(SETTLED):
            findings.append(f'{cells[1]} : risque P0 sans correction ni acceptation ({cells[4]})')
    return findings


CHECKS = {
    'architecture_views': architecture_views,
    'requirements_baseline': requirements_baseline,
    'decision_records': decision_records,
    'traceability_matrix': traceability_matrix,
    'scheduled_refresh': scheduled_refresh,
    'security_baseline': security_baseline,
}


def main(argv=None, run=None, root=ROOT):
    names = sys.argv[1:] if argv is None else argv
    if len(names) != 1 or names[0] not in CHECKS:
        print('Usage: acceptance_checks.py <' + '|'.join(CHECKS) + '>')
        return 2
    findings = CHECKS[names[0]](root, run or subprocess.run)
    for finding in findings:
        print(finding)
    if not findings:
        print(f'{names[0]} : aucun écart')
    return 1 if findings else 0


if __name__ == '__main__':  # pragma: no cover
    raise SystemExit(main())
