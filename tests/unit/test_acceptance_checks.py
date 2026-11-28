"""Objective checks behind the human acceptance criteria: one complete repository, then one
defect at a time. A missing and an empty deliverable must both be reported."""

import subprocess
from types import SimpleNamespace

import acceptance_checks as ac
import pytest
import yaml

APPROVED = '# Doc\n\n**Version :** 1.0\\\n**Statut :** Approuvé\\\n\nFR-001-01 NFR-X-1 ADR-001\n'
ADR = (
    '# ADR-001 — Titre\n\n**Statut :** Accepté  \n\n## 1. Options étudiées\n\n'
    '## 2. Décision\n\n## 3. Conséquences\n\n[C1](../diagrams/c1_context.md)\n'
)
ARCHITECTURE = (
    '# Architecture\n[C1](../architecture/diagrams/c1_context.md)\n'
    '[C2](../architecture/diagrams/c2_containers.md)\n'
    '[C3](../architecture/diagrams/c3_components.md#vue)\n'
    '[Site](https://example.org/a.md) [Mail](mailto:a@example.org)\n'
)
REGISTER = (
    '| ID | Constat | Priorité | État | Condition |\n|---|---|---|---|---|\n'
    '| AN-001 | a | P0 | Corrigé historiquement | x |\n'
    '| AN-002 | b | P1 | Ouvert | x |\n'
    '| AN-003 | c | P0 | Risque accepté le 28/11/2026 par C. N. | x |\n'
    '| AN-004 | ligne incomplète |\n'
)
BACKLOG = dict(
    issues=[
        dict(id='LAB00-001', phase='LAB 00', requirement_ids=['FR-001-01']),
        dict(id='LAB01-001', phase='LAB 01', requirement_ids=['NFR-X-1']),
        dict(id='LAB01-002', phase='LAB 01'),
        'not an issue',
    ]
)
FILES = {
    ac.BACKLOG: yaml.safe_dump(BACKLOG),
    ac.ARCHITECTURE: ARCHITECTURE,
    'architecture/diagrams/c1_context.md': 'c1',
    'architecture/diagrams/c2_containers.md': 'c2',
    'architecture/diagrams/c3_components.md': 'c3',
    'architecture/adr/ADR-001-titre.md': ADR,
    **dict.fromkeys(ac.REQUIREMENT_DOCS, APPROVED),
    ac.RTM: 'FR-001-01 -> test_a ; NFR-X-1 -> test_b\n',
    ac.CRITERIA: 'LAB00-001 : critère\n',
    ac.README: f'[Architecture]({ac.ARCHITECTURE})\n![Dashboard]({ac.DASHBOARD} "titre")\n',
    ac.DASHBOARD: '<svg/>',
    ac.REGISTER: REGISTER,
    'uv.lock': 'version = 1\n',
    '.env.example': 'TOKEN=\n',
}


@pytest.fixture
def repo(tmp_path):
    for relative, content in FILES.items():
        put(tmp_path, relative, content)
    return tmp_path


def put(root, relative, content):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


class FakeRun:
    """Stands in for subprocess.run: git lists the tracked files, gh lists the runs."""

    def __init__(self, tracked=None, runs='[{"databaseId": 1}]', code=0, error=None):
        self.tracked = list(FILES) if tracked is None else tracked
        self.runs, self.code, self.error = runs, code, error

    def __call__(self, argv, **options):
        assert options['timeout'] == ac.TIMEOUT and options['capture_output']
        if self.error:
            raise self.error
        out = '\n'.join(self.tracked) if argv[0] == 'git' else self.runs
        return SimpleNamespace(returncode=self.code, stdout=out)


def found(name, repo, run=None):
    return ac.CHECKS[name](repo, run or FakeRun())


@pytest.mark.parametrize('name', sorted(ac.CHECKS))
def test_a_complete_repository_has_no_finding(repo, name):
    assert found(name, repo) == []


# --- REC-002 -----------------------------------------------------------------------------


def test_a_missing_view_is_reported(repo):
    (repo / 'architecture/diagrams/c3_components.md').unlink()
    assert found('architecture_views', repo) == [
        'Vue C3 : aucun document architecture/diagrams/c3_*.md non vide',
        f'{ac.ARCHITECTURE} : lien vers ../architecture/diagrams/c3_components.md absent ou vide',
    ]


def test_an_empty_view_is_reported_like_a_missing_one(repo):
    put(repo, 'architecture/diagrams/c3_components.md', '')
    assert found('architecture_views', repo)[0] == (
        'Vue C3 : aucun document architecture/diagrams/c3_*.md non vide'
    )


def test_an_unlinked_view_and_an_empty_architecture_document_are_reported(repo):
    put(repo, ac.ARCHITECTURE, ARCHITECTURE.replace('c2_containers.md', 'c1_context.md'))
    assert found('architecture_views', repo) == [f'Vue C2 : non référencée dans {ac.ARCHITECTURE}']
    put(repo, ac.ARCHITECTURE, ' \n')
    assert found('architecture_views', repo)[0] == f'{ac.ARCHITECTURE} : absent ou vide'


# --- REC-003 -----------------------------------------------------------------------------


def test_a_draft_an_unstated_and_a_missing_requirement_document_are_reported(repo):
    first, second, third, _ = ac.REQUIREMENT_DOCS
    put(repo, first, APPROVED.replace('Approuvé', 'Draft'))
    put(repo, second, '# Doc\nFR-001-01 NFR-X-1\n')
    (repo / third).unlink()
    assert found('requirements_baseline', repo) == [
        f'{third} : absent ou vide',
        f'{first} : statut « Draft », version approuvée attendue',
        f'{second} : statut « absent », version approuvée attendue',
    ]


def test_a_tracked_requirement_missing_from_the_documents_is_reported(repo):
    for doc in ac.REQUIREMENT_DOCS:
        put(repo, doc, APPROVED.replace('NFR-X-1', ''))
    assert found('requirements_baseline', repo) == [
        'docs/01 à docs/03 : 1 exigence(s) du backlog sur 2 absent(s) (NFR-X-1)'
    ]


@pytest.mark.parametrize('backlog', ['issues: [unclosed', '- a list', 'issues: none', ''])
def test_an_unreadable_backlog_is_reported(repo, backlog):
    put(repo, ac.BACKLOG, backlog)
    assert found('requirements_baseline', repo) == [f'{ac.BACKLOG} : aucune exigence lisible']
    assert found('traceability_matrix', repo) == [f'{ac.BACKLOG} : aucune exigence lisible']


# --- REC-004 -----------------------------------------------------------------------------


def test_incomplete_or_missing_decision_records_are_reported(repo):
    record = 'architecture/adr/ADR-001-titre.md'
    put(repo, record, '# ADR-001\n\n## Décision\n\n[D](../diagrams/absent.md)\n')
    put(repo, ac.README, 'Voir ADR-002 et ADR-001. [D8](architecture/diagrams/d8.md)\n')
    put(repo, 'architecture/diagrams/d8.md', '')
    assert found('decision_records', repo) == [
        f'{record} : statut absent',
        f'{record} : section « option » absente',
        f'{record} : section « conséquence » absente',
        f'{record} : lien vers ../diagrams/absent.md absent ou vide',
        'architecture/adr : 1 ADR cité(s) sur 2 absent(s) (ADR-002)',
        f'{ac.README} : lien vers architecture/diagrams/d8.md absent ou vide',
    ]


def test_no_decision_record_and_many_cited_ones_are_summarised(repo):
    (repo / 'architecture/adr/ADR-001-titre.md').unlink()
    put(
        repo,
        'docs/04_solution_architecture.md',
        ARCHITECTURE + 'ADR-002 ADR-003 ADR-004 ADR-005 ADR-006',
    )
    assert found('decision_records', repo) == [
        'architecture/adr : aucun ADR',
        'architecture/adr : 6 ADR cité(s) sur 6 absent(s) '
        '(ADR-001, ADR-002, ADR-003, ADR-004, ADR-005…)',
    ]


# --- REC-006 -----------------------------------------------------------------------------


def test_empty_traceability_documents_are_reported(repo):
    put(repo, ac.RTM, '')
    (repo / ac.CRITERIA).unlink()
    assert found('traceability_matrix', repo) == [
        f'{ac.RTM} : absent ou vide',
        f'{ac.CRITERIA} : absent ou vide',
    ]


def test_untraced_requirements_and_tickets_are_reported(repo):
    put(repo, ac.RTM, 'FR-001-01\n')
    put(repo, ac.CRITERIA, 'rien\n')
    assert found('traceability_matrix', repo) == [
        f'{ac.RTM} : 1 exigence(s) du backlog sur 2 absent(s) (NFR-X-1)',
        f'{ac.CRITERIA} : 1 ticket(s) LAB 00 sur 1 absent(s) (LAB00-001)',
    ]


# --- REC-009 -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ('run', 'finding'),
    [
        (FakeRun(runs='[]'), 'aucun run planifié réussi observé'),
        (FakeRun(runs='{}'), 'historique des runs illisible (gh)'),
        (FakeRun(runs='not json'), 'historique des runs illisible (gh)'),
        (FakeRun(code=1), 'historique des runs illisible (gh)'),
        (FakeRun(error=FileNotFoundError()), 'historique des runs illisible (gh)'),
        (FakeRun(error=subprocess.TimeoutExpired('gh', 1)), 'historique des runs illisible (gh)'),
    ],
)
def test_a_scheduled_refresh_must_have_been_observed(repo, run, finding):
    assert found('scheduled_refresh', repo, run) == [f'{ac.PROGRESS_WORKFLOW} : {finding}']


def test_an_unpublished_dashboard_is_reported(repo):
    put(repo, ac.DASHBOARD, '')
    put(repo, ac.README, 'sans image\n')
    assert found('scheduled_refresh', repo) == [
        f'{ac.DASHBOARD} : absent ou vide',
        f'{ac.README} : image {ac.DASHBOARD} non référencée',
    ]


def test_the_refresh_history_is_read_without_writing(repo):
    seen = []

    def run(argv, **options):
        seen.append(argv)
        return SimpleNamespace(returncode=0, stdout='[{"databaseId": 7}]')

    assert found('scheduled_refresh', repo, run) == []
    assert seen[0][:3] == ['gh', 'run', 'list'] and '--event' in seen[0] and 'schedule' in seen[0]


# --- REC-010 -----------------------------------------------------------------------------


def test_known_secret_patterns_and_tracked_environment_files_are_reported(repo):
    token = 'ghp_' + 'a' * 36
    put(repo, 'scripts/leak.py', f'TOKEN = "{token}"\n')
    put(repo, '.env', 'A=1\n')
    put(repo, '.env.local', 'A=1\n')
    put(repo, 'big.bin', 'x' * 20 + token)
    tracked = [*FILES, 'scripts/leak.py', '.env', '.env.local', 'deleted.txt', 'big.bin']
    assert found('security_baseline', repo, FakeRun(tracked=tracked)) == [
        'scripts/leak.py : motif de secret connu détecté',
        '.env : fichier d’environnement suivi par git',
        '.env.local : fichier d’environnement suivi par git',
        'big.bin : motif de secret connu détecté',
    ]


def test_large_files_are_not_scanned(repo, monkeypatch):
    monkeypatch.setattr(ac, 'SCAN_LIMIT', 10)
    put(repo, 'big.bin', 'x' * 20 + 'ghp_' + 'a' * 36)
    assert found('security_baseline', repo, FakeRun(tracked=['big.bin'])) == []


def test_an_undecided_critical_risk_is_reported(repo):
    put(repo, ac.REGISTER, REGISTER.replace('Risque accepté le 28/11/2026 par C. N.', 'Ouvert'))
    assert found('security_baseline', repo) == [
        'AN-003 : risque P0 sans correction ni acceptation (Ouvert)'
    ]


def test_unreadable_inputs_are_reported_not_ignored(repo):
    (repo / 'uv.lock').unlink()
    put(repo, ac.REGISTER, '# vide\n')
    assert found('security_baseline', repo, FakeRun(code=128)) == [
        'uv.lock : absent ou vide',
        'Fichiers suivis : liste illisible (git)',
        f'{ac.REGISTER} : aucune anomalie lisible',
    ]


# --- command line ------------------------------------------------------------------------


def test_main_reports_findings_with_exit_code_one(repo, capsys):
    put(repo, ac.RTM, '')
    assert ac.main(['traceability_matrix'], run=FakeRun(), root=repo) == 1
    out = capsys.readouterr().out
    assert out == f'{ac.RTM} : absent ou vide\n'
    assert str(repo) not in out


def test_main_exits_zero_without_finding(repo, capsys):
    assert ac.main(['architecture_views'], run=FakeRun(), root=repo) == 0
    assert capsys.readouterr().out == 'architecture_views : aucun écart\n'


@pytest.mark.parametrize('argv', [[], ['unknown'], ['architecture_views', 'extra']])
def test_main_rejects_anything_but_one_known_check(repo, capsys, argv):
    assert ac.main(argv, root=repo) == 2
    assert capsys.readouterr().out.startswith('Usage: acceptance_checks.py <')


def test_main_reads_the_check_from_the_command_line(repo, capsys, monkeypatch):
    monkeypatch.setattr(ac.sys, 'argv', ['acceptance_checks.py', 'nope'])
    assert ac.main(root=repo) == 2
