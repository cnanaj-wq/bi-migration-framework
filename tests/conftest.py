"""Shared test guards: fail fast on missing prerequisites, never reach git, gh or the network."""

import subprocess

import pytest


def pytest_sessionstart(session):
    """One clear message instead of a cascade of setup errors when a prerequisite is missing."""
    import preflight

    # Tools are not needed here: every external command is replaced in unit tests.
    findings = preflight.local_findings('all', tools=())
    if findings:
        pytest.exit(preflight.format_findings(findings), returncode=2)


@pytest.fixture(autouse=True)
def forbid_real_subprocess(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError(f'Real subprocess call attempted in a test: {args[:1]}')

    for name in ('check_output', 'run', 'Popen', 'call', 'check_call'):
        monkeypatch.setattr(subprocess, name, refuse)


@pytest.fixture(autouse=True)
def tools_installed(monkeypatch):
    """Unit tests must not depend on the tools installed on the host."""
    import preflight

    monkeypatch.setattr(preflight.shutil, 'which', lambda name: f'/usr/bin/{name}')
