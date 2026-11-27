"""Shared test guards: unit tests must never reach git, gh or the network."""

import subprocess

import pytest


@pytest.fixture(autouse=True)
def forbid_real_subprocess(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError(f'Real subprocess call attempted in a test: {args[:1]}')

    for name in ('check_output', 'run', 'Popen', 'call', 'check_call'):
        monkeypatch.setattr(subprocess, name, refuse)
