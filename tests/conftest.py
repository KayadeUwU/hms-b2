import os
import sqlite3
from pathlib import Path

import pytest

os.environ.setdefault("HMS_SECRET_KEY", "khoa-chi-dung-khi-kiem-thu")

import config  # noqa: E402
from app import app as flask_app  # noqa: E402

DB_DIR = Path(__file__).resolve().parent.parent / "db"


def build_db(path, with_r05=False):
    conn = sqlite3.connect(path)
    conn.executescript((DB_DIR / "schema.sql").read_text(encoding="utf-8"))
    conn.executescript((DB_DIR / "seed.sql").read_text(encoding="utf-8"))
    if with_r05:
        conn.executescript((DB_DIR / "seed_r05.sql").read_text(encoding="utf-8"))
    conn.commit()
    conn.close()


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "hotel.db"
    build_db(path)
    monkeypatch.setattr(config, "DB_PATH", str(path))
    return path


@pytest.fixture
def db_path_r05(tmp_path, monkeypatch):
    path = tmp_path / "hotel_r05.db"
    build_db(path, with_r05=True)
    monkeypatch.setattr(config, "DB_PATH", str(path))
    return path


@pytest.fixture
def client(db_path):
    flask_app.config.update(TESTING=True)
    return flask_app.test_client()


@pytest.fixture
def client_r05(db_path_r05):
    flask_app.config.update(TESTING=True)
    client = flask_app.test_client()
    client.post("/api/login", json={"username": "nhanvien", "password": "nhanvien@123"})
    return client


@pytest.fixture
def logged_in(client):
    res = client.post("/api/login", json={"username": "nhanvien", "password": "nhanvien@123"})
    assert res.status_code == 200
    return client
