"""Keep the offline suite independent of a developer's enabled dashboard environment."""

import pytest


@pytest.fixture(autouse=True)
def disable_public_opt_in(monkeypatch):
    monkeypatch.delenv("GRAVEYARD_PUBLIC_SCAN", raising=False)
