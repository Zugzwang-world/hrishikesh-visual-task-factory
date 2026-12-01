"""In CI only: a test that fails because the Poly Haven asset cache is missing is reported as
skipped, with the reason.

GitHub's ci workflow never downloads assets/cache (the CC0 models, about 60 MB). On a checkout
with the cache, which is how the suite runs locally (under scripts/blender_lock.sh), nothing here
changes anything: every test runs and every failure fails. The rerun workflow fetches the
quickstart's assets and runs the whole factory on a GitHub machine.

A failure becomes a skip only when all three hold: the CI variable is set, assets/cache is
missing or empty, and the error is a missing file under assets/cache. Any other failure still
fails.
"""

import os
from pathlib import Path

import pytest

CACHE = Path(__file__).resolve().parents[1] / "assets" / "cache"
REASON = (
    "needs the Poly Haven asset cache (assets/cache), which the ci workflow does not download; "
    "the local suite and the rerun workflow run this test"
)


def _cache_missing() -> bool:
    return not CACHE.is_dir() or not any(CACHE.iterdir())


SKIP_MISSING_ASSETS = bool(os.environ.get("CI")) and _cache_missing()


def _missing_asset(excinfo) -> bool:
    if excinfo is None or not isinstance(excinfo.value, (FileNotFoundError, ValueError)):
        return False
    return "assets/cache" in str(excinfo.value)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    if not SKIP_MISSING_ASSETS:
        return
    report = outcome.get_result()
    if report.failed and _missing_asset(call.excinfo):
        report.outcome = "skipped"
        report.longrepr = (str(item.path), item.location[1] or 0, f"Skipped: {REASON}")
