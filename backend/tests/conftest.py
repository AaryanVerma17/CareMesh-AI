"""
Pytest fixtures: point the app at a throwaway SQLite DB before any app
module is imported, so tests never touch the real data/caremesh.db.
"""
from __future__ import annotations

import os
import tempfile

import pytest

_tmp_dir = tempfile.mkdtemp(prefix="caremesh_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_dir}/test_caremesh.db"
os.environ["SIMULATION_MODE"] = "false"  # keep background loop off during tests


@pytest.fixture(scope="session")
def app():
    from app.main import app as fastapi_app

    return fastapi_app
