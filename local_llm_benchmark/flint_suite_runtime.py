"""One-model prospective suite composition; historical kernels stay unchanged."""
from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

from . import core_live_qualification as base
from . import flint_qualification as tools
from . import mini_reasoning_history as mini_history
from .core_profile import ProfileBinding, ProfileSession, activate
from .comprehensive_runtime import SixProfileBackend

CONTEXT = 262144
REGISTRY = Path(__file__).resolve().parents[1]/'models/flint-suite-profiles-v0.1.json'
PROFILE = 'flint11-nvfp4-thinking-262k-suite-v1'
MODEL = 'flint-1.1:40b-a2b-nvfp4'


@contextmanager
def context_binding():
    original=base.CONTEXT
    base.CONTEXT=CONTEXT
    try:yield
    finally:base.CONTEXT=original


class SuiteBackend(SixProfileBackend):
    pass


@contextmanager
def lifecycle(binding, gateway):
    # The model-profile overlay imports all historical aliases first. Mini's
    # new opt-in history wrapper then composes with those exact dependencies.
    with context_binding(), activate(ProfileSession(binding,origin=gateway.origin,deadline=gateway.deadline)), mini_history.configured():
        yield


@contextmanager
def qualification_tools():
    # Reuse the qualified read-only CLI fixtures and path hints with the
    # explicit generic suite profile, rather than the old implicit profile.
    original=tools.FlintSession
    tools.FlintSession=ProfileSession
    try:
        with tools.configured_tools():yield
    finally:tools.FlintSession=original
