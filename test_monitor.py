"""Automatic checks. They use a temporary database and no internet."""

import pytest
import requests
from fastapi.testclient import TestClient

import checker
import database
from alerts import alert_if_needed
from api import app
from monitor import URLS


@pytest.fixture
def db(tmp_path, monkeypatch):
  monkeypatch.setattr(database, "DB", str(tmp_path / "test.db"))
  connection = database.open_db(database.DB)
  yield connection
  connection.close()


def record(db, ok, url=URLS[0]):
  database.save_check(db, url, ok, 200 if ok else 500, 100 if ok else None, None)
  return False if ok else alert_if_needed(db, url)


def test_one_alert_after_three_failures(db):
  assert [record(db, False) for _ in range(5)] == [False, False, True, False, False]
  assert len(database.alerts(db)) == 1


def test_success_resets_the_count(db):
  for ok in [False, False, False, True, False, False, False]:
    record(db, ok)
  assert len(database.alerts(db)) == 2


class Reply:
  status_code = 200


def test_retry_then_success(monkeypatch):
  calls = []

  def fake_get(*args, **kwargs):
    calls.append(1)
    if len(calls) == 1:
      raise requests.ConnectionError()
    return Reply()
  
  monkeypatch.setattr(checker.requests, "get", fake_get)
  assert checker.check("x", wait=0)["ok"] and len(calls) == 2


def test_gives_up_after_three_attempts(monkeypatch):
  calls = []

  def fake_get(*args, **kwargs):
    calls.append(1)
    raise requests.Timeout()
  
  monkeypatch.setattr(checker.requests, "get", fake_get)
  result = checker.check("x", wait=0)
  assert not result["ok"] and result["error"] == "Timeout" and len(calls) == 3


def test_api_summary_and_validation(db):
  record(db, True)
  record(db, False)
  client = TestClient(app)
  assert client.get("/summary").json()[0]["uptime_percent"] == 50.0
  assert client.get("/history", params={"url": "nope"}).status_code == 404
  bad = client.get("/history", params={"url": URLS[0], "limit": 0})
  assert bad.status_code == 422