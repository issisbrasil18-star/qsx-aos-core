"""Gate STRATEGY-01 — API read-only (PAPER_ONLY)."""
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from observability.api import create_app

NOW = datetime(2026, 9, 21, 12, 0, 0, tzinfo=timezone.utc)


def _client(tmp_path):
    app = create_app(store_path=str(tmp_path / "events.jsonl"))
    return TestClient(app), app


def test_health_endpoint_is_read_only_paper(tmp_path):
    client, app = _client(tmp_path)
    r = client.get("/strategy/health")
    assert r.status_code == 200
    body = r.json()
    assert body["live_trading_enabled"] is False
    assert body["mode"] == "PAPER"
    assert body["chain_integrity"] == "OK"
    # read-only: chamar de novo não muda nada
    assert client.get("/strategy/health").json() == body


def test_health_counts_after_telemetry(tmp_path):
    client, app = _client(tmp_path)
    from observability.strategy_monitor import StrategyMonitor, StrategySignal
    m = StrategyMonitor()
    app.state.monitor.ingest(m.evaluate(StrategySignal(
        strategy_id="t", alpha_id="a", signal_id="s", model_id="m",
        direction="long", confidence=0.5, score=0.5,
        source_timestamp=NOW - timedelta(milliseconds=50)), NOW))
    body = client.get("/strategy/health").json()
    assert body["counts"]["OK"] == 1
    assert body["health_events"] == 1


def test_endpoint_never_creates_orders(tmp_path):
    client, _ = _client(tmp_path)
    assert client.post("/strategy/health").status_code == 405
    assert client.get("/strategy/health").json()["live_trading_enabled"] is False
