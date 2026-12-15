"""A fast subset: python -m pytest -m "not slow".

The slow tests run a system many times: by workers, under random schedules, with killed or
interrupted workers, on every store. The full suite still runs them all.
"""
import pytest

SLOW_WORDS = ("workers", "random_schedules", "interrupted", "every_store", "killed", "consensus", "histories",
              "blind_to", "agree_with_all_assignments", "committed_instances", "asymmetric_neighborhood")


def pytest_collection_modifyitems(config, items):
    for item in items:
        if any(w in item.name for w in SLOW_WORDS):
            item.add_marker(pytest.mark.slow)
