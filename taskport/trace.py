"""Always flush Playwright evidence, including when a locator or verifier fails."""
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def retained_trace(tracing, destination):
    destination=Path(destination)
    destination.parent.mkdir(parents=True,exist_ok=True)
    tracing.start(screenshots=True,snapshots=True,sources=True)
    try:
        yield
    finally:
        tracing.stop(path=str(destination))
