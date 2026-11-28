"""Run the automated LAB 00 acceptance checks and render the acceptance dashboard.

One command executes every automated case, records the outcome, then regenerates the
dashboard image and the results table between the markers of 03_test_results.md.

Two dimensions are kept apart: what the automated checks found, and whether the case is
accepted. Automated cases are accepted by their checks. Human cases are accepted only by the
decision a reviewer wrote in 02_test_cases.yaml: passing checks make a case READY FOR REVIEW,
never PASS; a failing check refuses a human PASS; a deliverable changed since the validated
revision asks for a new review. This script never writes the YAML, so a run cannot replace a
human decision.
Checks are a fixed registry in this file; the YAML only names them, it cannot inject commands.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import UTC, datetime
from html import escape as xml
from pathlib import Path

import acceptance_contract as contract
import generate_progress as gp
import yaml

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / 'docs/acceptance/lab00'
CASES = PACK / '02_test_cases.yaml'
RESULTS = PACK / '03_test_results.md'
ANOMALIES = PACK / '04_anomaly_register.md'
REPORT = PACK / '05_acceptance_report.md'
# Last automated run, and the dated history of every run (the acceptance journal).
RECORD = PACK / 'acceptance_run.json'
JOURNAL = PACK / 'acceptance_journal.json'
# Machine-readable results, published under contracts/acceptance_results.
EXPORT = PACK / 'acceptance_results.json'
JOURNAL_LIMIT = 200
# Only the criteria checks print findings that are safe to publish (repository-relative paths).
FINDINGS_FROM = 'scripts/acceptance_checks.py'
FINDING_CHARS = 160
IMAGE = 'acceptance_dashboard.svg'
# Full command output stays local (ignored by git): it may contain local paths.
LOGS = ROOT / 'reports/acceptance'

BEGIN = '<!-- BEGIN:LAB00_ACCEPTANCE -->'
END = '<!-- END:LAB00_ACCEPTANCE -->'
ANOMALIES_BEGIN = '<!-- BEGIN:LAB00_AUTO_ANOMALIES -->'
ANOMALIES_END = '<!-- END:LAB00_AUTO_ANOMALIES -->'
REPORT_BEGIN = '<!-- BEGIN:LAB00_ACCEPTANCE_SUMMARY -->'
REPORT_END = '<!-- END:LAB00_ACCEPTANCE_SUMMARY -->'
LAB = 'LAB 00'
TITLE = f'{LAB} — Acceptance Dashboard'
TIMEOUT = 900
PASS, FAIL, BLOCKED, NOT_RUN, SKIPPED = 'PASS', 'FAIL', 'BLOCKED', 'NOT_RUN', 'SKIPPED'
READY = 'READY_FOR_REVIEW'
# Acceptance statuses shown for a case, and the subset a reviewer or a check may produce.
VERDICTS = (PASS, FAIL, BLOCKED, READY, NOT_RUN)
DECISIONS = (PASS, FAIL, BLOCKED, NOT_RUN)
DECIDED = (PASS, FAIL, BLOCKED)
NEEDS_EVIDENCE = (PASS, FAIL)
SIGNATURE = ('validated_by', 'validated_at')
REVISION = re.compile(r'[0-9a-f]{7,40}')
DELIVERABLE = re.compile(r'[A-Za-z0-9_.][A-Za-z0-9_./-]*')
AUTOMATED, MANUAL = 'automated', 'manual'
MODES = {AUTOMATED: 'automatisée', MANUAL: 'humaine'}
NO_CRITERIA = '—'
PY = sys.executable

# name -> command. Every command is read-only for GitHub; dp001 publishes a local snapshot only.
CHECKS = {
    'lock': ['uv', 'lock', '--check'],
    'preflight_local': [PY, 'scripts/preflight.py', '--profile', 'all'],
    'preflight_remote': [PY, 'scripts/preflight.py', '--profile', 'all', '--remote'],
    'sync_dry_run': [PY, 'scripts/sync_github_issues.py', '--project', '2'],
    'ruff_lint': [PY, '-m', 'ruff', 'check', 'scripts/', 'tests/'],
    'ruff_format': [PY, '-m', 'ruff', 'format', '--check', 'scripts/', 'tests/'],
    'pytest': [PY, '-m', 'pytest', 'tests/', '-q', '--cov'],
    'dp001': [PY, 'scripts/dp001_engine.py', '--publish'],
    'dp001_contract': [PY, 'scripts/dp001_contract_check.py'],
    # Objective part of the human criteria: they prepare a review, they never accept a case.
    **{
        name: [PY, 'scripts/acceptance_checks.py', name]
        for name in (
            'architecture_views',
            'requirements_baseline',
            'decision_records',
            'traceability_matrix',
            'scheduled_refresh',
            'security_baseline',
        )
    },
}

# Status colours are reserved for status and always come with an icon and a word.
STATUS_COLOURS = {PASS: '#0ca30c', FAIL: '#d03b3b', BLOCKED: '#ec835a', READY: '#2a78d6'}
WIDTH = 1120
PAD = 28
TILE_TOP = 88
TILE_HEIGHT = 84
TILE_GAP = 16
PROGRESS_TOP = 196
HEADER_TOP = 262
LIST_TOP = 272
ROW = 54
TITLE_CHARS = 32
CRITERIA_CHARS = 54
CRITERIA_LINES = 3
# Column origins of the case list.
COL_ID, COL_TITLE, COL_CRITERIA, COL_MODE, COL_CHECKS = PAD + 30, PAD + 104, 350, 732, 866
BADGE_WIDTH = 112
NO_CHECKS = '—'


class AcceptanceError(ValueError):
    """The acceptance pack cannot be used; nothing is written."""


# --- cases and run record ----------------------------------------------------------------


def load_cases(path):
    """Read and validate the cases; returns the list in file order."""
    try:
        data = yaml.safe_load(path.read_text(encoding='utf-8-sig'))
    except yaml.YAMLError as exc:
        raise AcceptanceError('Cases file is not valid YAML') from exc
    cases = data.get('cases') if isinstance(data, dict) else None
    if not isinstance(cases, list) or not cases:
        raise AcceptanceError('Cases file must list at least one case')
    seen = set()
    for case in cases:
        if not isinstance(case, dict) or not isinstance(case.get('id'), str):
            raise AcceptanceError('Every case needs an id')
        key = case['id']
        if key in seen:
            raise AcceptanceError(f'{key}: duplicate case')
        seen.add(key)
        if not isinstance(case.get('title'), str) or not case['title'].strip():
            raise AcceptanceError(f'{key}: missing title')
        mode = case.get('mode', MANUAL)
        if mode not in MODES:
            raise AcceptanceError(f'{key}: unknown mode')
        checks = case.get('checks', [])
        names = checks if isinstance(checks, list) else None
        if names is None or any(name not in CHECKS for name in names):
            raise AcceptanceError(f'{key}: checks must name known automated checks')
        if mode == AUTOMATED:
            if not names:
                raise AcceptanceError(f'{key}: checks must name known automated checks')
            continue
        check_decision(key, case)
    return cases


def check_decision(key, case):
    """A human decision must be signed, justified and tied to a revision before it counts."""
    decision = case.get('result')
    if decision not in DECISIONS:
        raise AcceptanceError(f'{key}: unknown result')
    evidence = case.get('evidence')
    if not isinstance(evidence, list):
        raise AcceptanceError(f'{key}: evidence must be a list')
    if decision in NEEDS_EVIDENCE and not evidence:
        raise AcceptanceError(f'{key}: {decision} requires evidence')
    for field in SIGNATURE:
        if decision in DECIDED and not str(case.get(field) or '').strip():
            raise AcceptanceError(f'{key}: {decision} requires {field}')
    revision = case.get('source_revision')
    if decision == PASS and not (isinstance(revision, str) and REVISION.fullmatch(revision)):
        raise AcceptanceError(f'{key}: PASS requires source_revision (git commit)')
    deliverables = case.get('deliverables', [])
    if not isinstance(deliverables, list) or not all(
        isinstance(item, str) and DELIVERABLE.fullmatch(item) and '..' not in item
        for item in deliverables
    ):
        raise AcceptanceError(f'{key}: deliverables must be repository-relative paths')


def empty_record():
    return dict(lab=LAB, started_at=None, sha=None, dirty=None, cases={}, reviews={})


def load_record(path):
    """Last automated run; an empty record when no run was ever recorded."""
    if not path.exists():
        return empty_record()
    try:
        record = json.loads(path.read_text(encoding='utf-8'))
    except ValueError as exc:
        raise AcceptanceError('Run record is not valid JSON') from exc
    if not isinstance(record, dict) or not isinstance(record.get('cases'), dict):
        raise AcceptanceError('Run record has an unexpected structure')
    if not isinstance(record.get('reviews', {}), dict):
        raise AcceptanceError('Run record has an unexpected structure')
    return {**empty_record(), **record}


# --- execution ---------------------------------------------------------------------------


def call(run, argv):
    """Run one command from the repository root; None when it could not be started or timed out."""
    try:
        return run(
            argv,
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            timeout=TIMEOUT,
            # Child Python processes must write UTF-8 whatever the console code page is.
            env={**os.environ, 'PYTHONUTF8': '1'},
        )
    except (OSError, subprocess.SubprocessError):
        return None


def git_state(run):
    """Commit under test and whether the working tree differs from it (None when unknown)."""
    head = call(run, ['git', 'rev-parse', 'HEAD'])
    status = call(run, ['git', 'status', '--porcelain'])
    sha = head.stdout.strip() if head and head.returncode == 0 else ''
    dirty = bool(status.stdout.strip()) if status and status.returncode == 0 else None
    return dict(sha=sha or None, dirty=dirty)


def run_check(name, run, logs):
    """PASS on exit code 0, FAIL otherwise, BLOCKED when the command could not run."""
    done = call(run, CHECKS[name])
    if done is None:
        return dict(name=name, outcome=BLOCKED, exit_code=None)
    logs.mkdir(parents=True, exist_ok=True)
    output = f'{done.stdout or ""}{done.stderr or ""}'
    (logs / f'{name}.log').write_text(output, encoding='utf-8')
    check = dict(
        name=name, outcome=PASS if done.returncode == 0 else FAIL, exit_code=done.returncode
    )
    lines = (done.stdout or '').splitlines()
    if done.returncode and FINDINGS_FROM in CHECKS[name] and lines:
        more = f' (+{len(lines) - 1})' if len(lines) > 1 else ''
        check['finding'] = gp.clip(lines[0], FINDING_CHARS) + more
    return check


def run_case(case, run, logs, report):
    """Run the checks in order and stop at the first one that does not pass."""
    checks = []
    verdict = PASS
    for name in case['checks']:
        if verdict != PASS:
            checks.append(dict(name=name, outcome=SKIPPED, exit_code=None))
            continue
        check = run_check(name, run, logs)
        report(f'{case["id"]}  {name}: {check["outcome"]}')
        checks.append(check)
        verdict = check['outcome']
    return dict(verdict=verdict, checks=checks)


def changed(case, run):
    """Deliverables modified since the validated revision; None when git cannot tell."""
    if not case.get('deliverables'):
        return []
    argv = ['git', 'diff', '--name-only', case['source_revision'], '--', *case['deliverables']]
    done = call(run, argv)
    if done is None or done.returncode != 0:
        return None
    return sorted(done.stdout.split())


def execute(cases, run, logs, now, report):
    """Run every declared check, review the validated deliverables, return the run record."""
    record = dict(lab=LAB, started_at=now.strftime('%Y-%m-%dT%H:%M:%SZ'), **git_state(run))
    record['cases'] = {
        case['id']: run_case(case, run, logs, report) for case in cases if case.get('checks')
    }
    record['reviews'] = {
        case['id']: changed(case, run)
        for case in cases
        if case.get('mode', MANUAL) == MANUAL and case['result'] == PASS
    }
    return record


def accept(case, state, review):
    """Acceptance status of a human case, and why the written decision is not applied.

    The decision itself is never altered: it stays in the YAML and stays displayed.
    """
    decision = case['result']
    if state in (FAIL, BLOCKED):
        if decision == PASS:
            return state, 'validation humaine refusée : contrôle automatique non satisfait'
        return (state if decision == NOT_RUN else decision), ''
    if decision == PASS and case.get('checks') and state == NOT_RUN:
        return NOT_RUN, 'validation humaine en attente : contrôles automatiques non exécutés'
    if decision == PASS and review != []:
        if review is None:
            return READY, 'nouvelle revue requise : révision validée introuvable'
        return READY, 'nouvelle revue requise : livrable modifié depuis la validation'
    if decision == NOT_RUN and state == PASS:
        return READY, ''
    return decision, ''


def resolve(cases, record):
    """One row per case: what the checks found, and the resulting acceptance status."""
    rows = []
    for case in cases:
        key = case['id']
        mode = case.get('mode', MANUAL)
        entry = record['cases'].get(key)
        entry = entry if isinstance(entry, dict) else {}
        state = entry.get('verdict', NOT_RUN)
        if state not in DECISIONS:
            raise AcceptanceError(f'{key}: unknown verdict in run record')
        checks = entry.get('checks') or []
        detail = ', '.join(f'{c["name"]}: {c["outcome"]}' for c in checks)
        findings = [f'constat : {c["finding"]}' for c in checks if c.get('finding')]
        criteria = case.get('acceptance_criteria')
        criteria = criteria if isinstance(criteria, list) else []
        row = dict(
            id=key,
            title=case['title'],
            mode=mode,
            criteria=' ; '.join(str(item) for item in criteria),
            checks=state if case.get('checks') else None,
            detail=detail,
            verdict=state,
            decision=None,
            validated_by='',
            validated_at='',
            revision='',
            evidence=' ; '.join(findings),
        )
        if mode == MANUAL:
            verdict, note = accept(case, state, record['reviews'].get(key, []))
            proof = [str(item) for item in case['evidence']]
            comment = str(case.get('validation_comment') or '').strip()
            signed = case['result'] in DECIDED
            applied = f'décision humaine {word(case["result"])} non appliquée ({note})'
            row.update(
                verdict=verdict,
                decision=case['result'],
                validated_by=str(case.get('validated_by') or '') if signed else '',
                validated_at=str(case.get('validated_at') or '') if signed else '',
                revision=str(case.get('source_revision') or '')[:12] if signed else '',
                evidence=' ; '.join(
                    [*proof, *filter(None, [comment, applied if note else '']), *findings]
                ),
            )
        rows.append(row)
    return rows


def progress(rows, mode):
    """(cases with a final status, cases) for one validation mode."""
    mine = [row for row in rows if row['mode'] == mode]
    return sum(row['verdict'] in DECIDED for row in mine), len(mine)


def counts(rows):
    return {verdict: sum(row['verdict'] == verdict for row in rows) for verdict in VERDICTS}


def word(verdict):
    return verdict.replace('_', ' ')


def summary(rows):
    totals = counts(rows)
    return f'Recette {LAB} : ' + ', '.join(f'{totals[v]} {word(v)}' for v in VERDICTS) + '.'


def baseline(record):
    """Sentence describing what the automated run was executed on."""
    if not record['started_at']:
        return 'Aucune exécution automatisée enregistrée.'
    sha = f'`{gp.safe(record["sha"])[:12]}`' if record['sha'] else 'inconnu'
    tree = {True: 'répertoire de travail modifié', False: 'répertoire de travail propre'}
    state = tree.get(record['dirty'], 'état du répertoire inconnu')
    return f'SHA {sha} · {gp.safe(record["started_at"])} · {state}'


# --- dashboard image ---------------------------------------------------------------------


def icon(cx, cy, verdict, c):
    """Status mark: filled disc with a glyph, or a hollow ring for NOT_RUN."""
    x, y = gp.num(cx), gp.num(cy)
    if verdict == NOT_RUN:
        return [
            f'<circle cx="{x}" cy="{y}" r="8" fill="none" stroke="{c["muted"]}" stroke-width="2"/>'
        ]
    left, right, top = gp.num(cx - 3.5), gp.num(cx + 3.5), gp.num(cy - 3.5)
    dots = ' '.join(f'M{gp.num(cx + shift)} {y} h0.01' for shift in (-4, 0, 4))
    glyphs = {
        PASS: f'M{gp.num(cx - 4)} {y} l3 3 l5.5 -5.5',
        FAIL: f'M{left} {top} l7 7 M{right} {top} l-7 7',
        BLOCKED: f'M{gp.num(cx - 4.5)} {y} h9',
        READY: dots,
    }
    return [
        f'<circle cx="{x}" cy="{y}" r="9" fill="{STATUS_COLOURS[verdict]}"/>',
        f'<path d="{glyphs[verdict]}" fill="none" stroke="#ffffff" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round"/>',
    ]


def wrap(text, limit, lines=CRITERIA_LINES):
    """Greedy word wrap on at most `lines` lines; the last one is shortened if needed."""
    out, current = [], ''
    for token in text.split():
        candidate = f'{current} {token}'.strip()
        if current and len(candidate) > limit:
            out.append(current)
            current = token
        else:
            current = candidate
    out.append(current)
    if len(out) > lines:
        out = [*out[: lines - 1], ' '.join(out[lines - 1 :])]
    return [gp.clip(line, limit) for line in out]


def mode_mark(cx, cy, mode, c):
    """Who validates: a filled bolt for the automated run, an outlined person for a human."""
    if mode == AUTOMATED:
        bolt = f'M{gp.num(cx + 1)} {gp.num(cy - 6)} l-5 7 h4 l-1 5 l5 -7 h-4 z'
        return [f'<path d="{bolt}" fill="{c["series"]}"/>']
    body = f'M{gp.num(cx - 5)} {gp.num(cy + 6)} a5 5 0 0 1 10 0'
    stroke = f'fill="none" stroke="{c["ink"]}" stroke-width="1.6" stroke-linecap="round"'
    return [
        f'<circle cx="{gp.num(cx)}" cy="{gp.num(cy - 3)}" r="2.6" {stroke}/>',
        f'<path d="{body}" {stroke}/>',
    ]


def badge(x, middle, mode, c):
    """Validation pill: filled for automated, outlined for human, always with icon and word."""
    fill, stroke = (c['tile'], None) if mode == AUTOMATED else (c['surface'], c['muted'])
    return [
        gp.box(x, middle - 11, BADGE_WIDTH, 22, fill, radius=11, stroke=stroke),
        *mode_mark(x + 15, middle, mode, c),
        gp.label(x + 28, middle + 4, MODES[mode].capitalize(), c['ink']),
    ]


def progress_blocks(rows, c):
    """Two meters: how many automated and how many human cases already have a verdict."""
    width = (WIDTH - 2 * PAD - TILE_GAP) / 2
    parts = []
    for index, mode in enumerate((AUTOMATED, MANUAL)):
        x = PAD + index * (width + TILE_GAP)
        done, total = progress(rows, mode)
        parts += mode_mark(x + 8, PROGRESS_TOP + 8, mode, c)
        title = f'Validation {MODES[mode]}'
        parts.append(gp.label(x + 24, PROGRESS_TOP + 12, title, c['ink'], weight=600))
        status = f'{done} / {total} cas statués'
        parts.append(gp.label(x + width, PROGRESS_TOP + 12, status, c['secondary'], anchor='end'))
        parts.append(gp.box(x, PROGRESS_TOP + 24, width, 6, c['track'], radius=3))
        if done:
            filled = width * done / total
            parts.append(gp.box(x, PROGRESS_TOP + 24, filled, 6, c['series'], radius=3))
    return parts


def dashboard(rows, record):
    """Standalone SVG: verdict counters, validation meters, then one line per case."""
    c = gp.THEMES[gp.THEME]
    totals = counts(rows)
    height = LIST_TOP + len(rows) * ROW + 44
    when = gp.clip(str(record['started_at']), 20) if record['started_at'] else 'jamais exécutée'
    subtitle = f'{len(rows)} cas de recette · dernière exécution automatisée : {when}'
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'viewBox="0 0 {WIDTH} {height}" role="img" aria-labelledby="t d" '
        f'font-family="{gp.FONT}">',
        f'<title id="t">{xml(TITLE)}</title>',
        f'<desc id="d">{xml(summary(rows))}</desc>',
        gp.box(0.5, 0.5, WIDTH - 1, height - 1, c['surface'], radius=12, stroke=c['border']),
        gp.label(PAD, 46, TITLE, c['ink'], size=18, weight=600),
        gp.label(PAD, 68, subtitle, c['secondary']),
    ]
    tile = (WIDTH - 2 * PAD - (len(VERDICTS) - 1) * TILE_GAP) / len(VERDICTS)
    for index, verdict in enumerate(VERDICTS):
        x = PAD + index * (tile + TILE_GAP)
        parts.append(gp.box(x, TILE_TOP, tile, TILE_HEIGHT, c['tile'], radius=8))
        parts.append(gp.label(x + 16, TILE_TOP + 26, word(verdict), c['secondary']))
        parts += icon(x + 26, TILE_TOP + 54, verdict, c)
        parts.append(
            gp.label(x + 46, TILE_TOP + 64, totals[verdict], c['ink'], size=26, weight=600)
        )
    parts += progress_blocks(rows, c)
    headers = ((COL_ID, 'Cas'), (COL_TITLE, 'Titre'), (COL_CRITERIA, 'Acceptance criteria'))
    parts += [gp.label(x, HEADER_TOP, text, c['muted'], size=11) for x, text in headers]
    parts.append(gp.label(COL_MODE, HEADER_TOP, 'Validation', c['muted'], size=11))
    parts.append(gp.label(COL_CHECKS, HEADER_TOP, 'Contrôles auto.', c['muted'], size=11))
    parts.append(
        gp.label(WIDTH - PAD, HEADER_TOP, 'Acceptation', c['muted'], size=11, anchor='end')
    )
    for index, row in enumerate(rows):
        top = LIST_TOP + index * ROW
        middle = top + ROW / 2
        parts.append(gp.box(PAD, top, WIDTH - 2 * PAD, 1, c['track'], radius=0))
        parts += icon(PAD + 10, middle, row['verdict'], c)
        parts.append(gp.label(COL_ID, middle + 4, row['id'], c['ink'], weight=600))
        parts.append(gp.label(COL_TITLE, middle + 4, gp.clip(row['title'], TITLE_CHARS), c['ink']))
        criteria = wrap(row['criteria'] or NO_CRITERIA, CRITERIA_CHARS)
        first = middle + 4 - 7.5 * (len(criteria) - 1)
        for line, text in enumerate(criteria):
            parts.append(gp.label(COL_CRITERIA, first + 15 * line, text, c['secondary']))
        parts += badge(COL_MODE, middle, row['mode'], c)
        checks = word(row['checks']) if row['checks'] else NO_CHECKS
        parts.append(gp.label(COL_CHECKS, middle + 4, checks, c['secondary']))
        verdict = word(row['verdict'])
        parts.append(gp.label(WIDTH - PAD, middle + 4, verdict, c['ink'], weight=600, anchor='end'))
    footer = f'Source : 02_test_cases.yaml et {RECORD.name}'
    parts += [gp.label(PAD, height - 18, footer, c['muted']), '</svg>']
    return '\n'.join(parts) + '\n'


# --- results file ------------------------------------------------------------------------


def section(rows, record):
    """Markdown block written between the markers of the results file."""
    lines = [
        f'![{TITLE}]({IMAGE} "{xml(summary(rows))}")',
        '',
        f'**Baseline :** {baseline(record)}',
        '',
        '| Cas | Titre | Acceptance criteria | Validation | Contrôles automatiques '
        '| Acceptation | Validé par | Validé le | Révision | Preuves et justification |',
        '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |',
    ]
    for row in rows:
        checks = word(row['checks']) if row['checks'] else ''
        cells = (
            row['id'],
            row['title'],
            row['criteria'],
            MODES[row['mode']].capitalize(),
            f'{checks} ({row["detail"]})' if row['detail'] else checks,
            word(row['verdict']),
            row['validated_by'],
            row['validated_at'],
            row['revision'],
            row['evidence'],
        )
        lines.append('| ' + ' | '.join(gp.safe(cell) or '—' for cell in cells) + ' |')
    return '\n'.join(lines) + '\n'


# --- journal and automatic anomalies -----------------------------------------------------


def load_journal(path):
    """Dated history of the automated runs; empty when no run was ever journalised."""
    if not path.exists():
        return []
    try:
        journal = json.loads(path.read_text(encoding='utf-8'))
    except ValueError as exc:
        raise AcceptanceError('Journal is not valid JSON') from exc
    if not isinstance(journal, list):
        raise AcceptanceError('Journal has an unexpected structure')
    return journal


def journal_entry(record):
    """What one run adds to the journal: when, on what, which checks passed or not."""
    passed, failures = [], []
    for case, entry in record['cases'].items():
        for check in entry['checks']:
            if check['outcome'] == PASS:
                passed.append([case, check['name']])
            elif check['outcome'] != SKIPPED:
                failures.append(dict(case=case, **check))
    return dict(
        started_at=record['started_at'],
        sha=record['sha'],
        dirty=record['dirty'],
        passed=passed,
        failures=failures,
    )


def anomalies(journal):
    """One anomaly per (case, check) that ever failed, with its dated history.

    An anomaly is resolved only by a later run in which that very check passed; a skipped
    check proves nothing.
    """
    found = {}
    try:
        for run in journal:
            when = run['started_at']
            for failure in run['failures']:
                key = (failure['case'], failure['name'])
                item = found.setdefault(key, dict(first_seen=when, occurrences=0))
                item.update(
                    last_seen=when,
                    outcome=failure['outcome'],
                    exit_code=failure['exit_code'],
                    resolved_at=None,
                )
                item['occurrences'] += 1
            for case, name in run['passed']:
                item = found.get((case, name))
                if item and item['resolved_at'] is None:
                    item['resolved_at'] = when
    except (KeyError, TypeError, ValueError) as exc:
        raise AcceptanceError('Journal has an unexpected structure') from exc
    return [
        dict(id=f'AUTO-{index:03d}', case=case, check=name, **item)
        for index, ((case, name), item) in enumerate(found.items(), start=1)
    ]


def anomaly_section(journal):
    """Markdown block for the anomaly register: every failure the runs detected."""
    items = anomalies(journal)
    last = journal[-1]['started_at'] if journal else None
    lines = [
        f'Journal : {len(journal)} exécution(s) automatisée(s)'
        + (f', la dernière le {gp.safe(last)}.' if last else '.'),
        '',
    ]
    if not items:
        return '\n'.join([*lines, 'Aucune anomalie détectée par les exécutions automatisées.', ''])
    lines += [
        '| ID | Cas | Contrôle | Constat | Première détection | Dernière détection '
        '| Occurrences | État |',
        '| --- | --- | --- | --- | --- | --- | ---: | --- |',
    ]
    for item in items:
        code = '' if item['exit_code'] is None else f' (code {item["exit_code"]})'
        state = f'Résolue le {item["resolved_at"]}' if item['resolved_at'] else 'Ouverte'
        cells = (
            item['id'],
            item['case'],
            item['check'],
            f'{item["outcome"]}{code}',
            item['first_seen'],
            item['last_seen'],
            item['occurrences'],
            state,
        )
        lines.append('| ' + ' | '.join(gp.safe(cell) for cell in cells) + ' |')
    return '\n'.join(lines) + '\n'


# --- acceptance report -------------------------------------------------------------------


def report_section(cases, rows, record, journal):
    """Markdown block for the acceptance report: facts only, the decision stays human."""
    totals = counts(rows)
    verdict = {row['id']: row['verdict'] for row in rows}
    tickets = {}
    for case in cases:
        for ticket in case.get('ticket_ids') or []:
            tickets.setdefault(str(ticket), []).append(verdict[case['id']])
    validated = sorted(ticket for ticket, results in tickets.items() if set(results) == {PASS})
    opened = [item for item in anomalies(journal) if not item['resolved_at']]
    executed = sum(totals[verdict] for verdict in DECIDED)
    blockers = []
    if totals[NOT_RUN]:
        blockers.append(f'{totals[NOT_RUN]} cas non exécuté(s)')
    if totals[READY]:
        blockers.append(f'{totals[READY]} cas en attente de revue humaine')
    if totals[FAIL] or totals[BLOCKED]:
        blockers.append(f'{totals[FAIL]} FAIL, {totals[BLOCKED]} BLOCKED')
    if record['dirty'] is not False:
        blockers.append('exécution automatisée absente ou hors d’un répertoire de travail propre')
    closing = f'non remplie ({" ; ".join(blockers)})' if blockers else 'remplie'
    names = f' ({", ".join(gp.safe(ticket) for ticket in validated)})' if validated else ''
    lines = [
        f'- Baseline : {baseline(record)}',
        f'- Cas statués : {executed} / {len(rows)}',
        f'- {" / ".join(word(v) for v in VERDICTS)} : '
        + ' / '.join(str(totals[v]) for v in VERDICTS),
        f'- Tickets dont tous les cas sont PASS : {len(validated)} / {len(tickets)}{names}',
        f'- Anomalies automatiques ouvertes : {len(opened)}',
        f'- Condition de clôture sans réserve : {closing}',
    ]
    return '\n'.join(lines) + '\n'


# --- writing -----------------------------------------------------------------------------


REVIEWS = {None: 'UNVERIFIABLE', (): 'UNCHANGED'}
EXPORT_MODES = {AUTOMATED: 'AUTOMATED', MANUAL: 'HUMAN'}


def deliverables_review(case, reviews):
    """State of the deliverables a human PASS covers; NOT_REQUIRED for any other case."""
    if case.get('mode', MANUAL) != MANUAL or case['result'] != PASS:
        return 'NOT_REQUIRED'
    if case['id'] not in reviews:
        return 'PENDING'
    review = reviews[case['id']]
    return REVIEWS.get(None if review is None else tuple(review), 'CHANGED')


def export_case(case, row, record):
    """One case in the format of the acceptance results contract."""
    entry = record['cases'].get(case['id'])
    checks = (entry.get('checks') if isinstance(entry, dict) else None) or []
    checks = [
        {key: check[key] for key in ('name', 'outcome', 'exit_code', 'finding') if key in check}
        for check in checks
    ]
    human = row['mode'] == MANUAL
    criteria = case.get('acceptance_criteria')
    item = dict(
        case_id=case['id'],
        title=case['title'],
        validation_mode=EXPORT_MODES[row['mode']],
        acceptance_criteria=[str(c) for c in criteria] if isinstance(criteria, list) else [],
        automated_checks=checks,
        automated_checks_status=row['checks'] or 'NOT_APPLICABLE',
        human_decision=case['result'] if human else None,
        acceptance_status=row['verdict'],
        validated_by=row['validated_by'],
        validated_at=row['validated_at'],
        evidence=[f'{c["name"]}: {c["outcome"]} (code {c["exit_code"]})' for c in checks],
        validation_comment='',
        source_revision='',
        deliverables=[str(d) for d in case.get('deliverables', [])] if human else [],
        deliverables_review=deliverables_review(case, record['reviews']),
        review_note='',
    )
    if human:
        state = row['checks'] or NOT_RUN
        item.update(
            evidence=[str(proof) for proof in case['evidence']],
            validation_comment=str(case.get('validation_comment') or '').strip(),
            source_revision=str(case.get('source_revision') or '') if row['validated_by'] else '',
            review_note=accept(case, state, record['reviews'].get(case['id'], []))[1],
        )
    return item


def export(cases, rows, record, schema):
    """Results as the contract defines them; raises when they would break it."""
    payload = dict(
        schema_version=schema['properties']['schema_version']['const'],
        lab=LAB,
        run={key: record[key] for key in ('started_at', 'sha', 'dirty')},
        summary=counts(rows),
        cases=[export_case(case, row, record) for case, row in zip(cases, rows, strict=True)],
    )
    findings = contract.certify(payload, schema, contract.decisions_from(cases))
    if findings:
        raise AcceptanceError(f'results break their contract: {findings[0]}')
    return payload


def updated(path, block, begin, end):
    """New content of a generated file; raises before anything is written."""
    try:
        original = path.read_bytes().decode('utf-8')
    except UnicodeDecodeError as exc:
        raise AcceptanceError(f'{path.name} is not valid UTF-8') from exc
    return gp.replace_section(original, block, begin, end).encode('utf-8')


def build(cases, record, journal):
    """Resolve the verdicts and prepare every generated file in memory."""
    rows = resolve(cases, record)
    try:
        schema = contract.load_schema()
    except contract.ContractError as exc:
        raise AcceptanceError(str(exc)) from exc
    outputs = {
        EXPORT: dump(export(cases, rows, record, schema)),
        RESULTS.parent / IMAGE: dashboard(rows, record).encode('utf-8'),
        RESULTS: updated(RESULTS, section(rows, record), BEGIN, END),
        ANOMALIES: updated(ANOMALIES, anomaly_section(journal), ANOMALIES_BEGIN, ANOMALIES_END),
        REPORT: updated(
            REPORT, report_section(cases, rows, record, journal), REPORT_BEGIN, REPORT_END
        ),
    }
    return rows, outputs


def dump(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def main(argv=None, run=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        '--render-only',
        action='store_true',
        help='Do not run any check: redraw from the YAML, the last run and the journal',
    )
    args = parser.parse_args(argv)
    try:
        cases = load_cases(CASES)
        journal = load_journal(JOURNAL)
        if args.render_only:
            record = load_record(RECORD)
            rows, outputs = build(cases, record, journal)
        else:
            # Fail on a broken pack before spending minutes on the checks.
            build(cases, load_record(RECORD), journal)
            now = datetime.now(UTC)
            record = execute(cases, run or subprocess.run, LOGS, now, print)
            journal = [*journal, journal_entry(record)][-JOURNAL_LIMIT:]
            rows, outputs = build(cases, record, journal)
            outputs = {RECORD: dump(record), JOURNAL: dump(journal), **outputs}
        for path, payload in outputs.items():
            gp.write_if_changed(path, payload)
    except (AcceptanceError, gp.ProgressError) as exc:
        print(f'Acceptance failed: {exc}', file=sys.stderr)
        return 2
    except OSError as exc:
        # Never echo an absolute local path.
        print(f'Acceptance failed: file not accessible ({type(exc).__name__})', file=sys.stderr)
        return 2
    print(summary(rows))
    totals = counts(rows)
    return 1 if totals[FAIL] or totals[BLOCKED] else 0


if __name__ == '__main__':
    sys.exit(main())
