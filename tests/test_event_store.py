"""Gate STRATEGY-01 — INTEGRITY TEST (EventStore)."""
import json

import pytest

from core.event_store.event_store import EventStore, EventStoreError


def test_append_and_verify_chain(tmp_path):
    store = EventStore(str(tmp_path / "events.jsonl"))
    for i in range(5):
        store.append("strategy.health", {"i": i})
    ok, broken = store.verify_chain()
    assert ok and broken is None
    assert [e["seq"] for e in store.events] == [0, 1, 2, 3, 4]


def test_duplicate_event_id_creates_no_second_event(tmp_path):
    store = EventStore(str(tmp_path / "events.jsonl"))
    first, created = store.append("x", {"a": 1}, event_id="evt-1")
    assert created
    again, created = store.append("x", {"a": 2}, event_id="evt-1")
    assert not created and again["event_id"] == "evt-1"
    assert len(store.events) == 1


def test_persisted_telemetry_survives_reload(tmp_path):
    path = str(tmp_path / "events.jsonl")
    store = EventStore(path)
    for i in range(3):
        store.append("strategy.health", {"idempotency_key": f"k{i}"})
    reloaded = EventStore(path)
    assert len(reloaded.events) == 3
    assert reloaded.verify_chain() == (True, None)
    assert reloaded.find_by_idempotency("k1") is not None


def test_direct_payload_corruption_is_detected(tmp_path):
    path = str(tmp_path / "events.jsonl")
    store = EventStore(path)
    store.append("strategy.health", {"idempotency_key": "k0"})
    store.append("strategy.health", {"idempotency_key": "k1"})
    del store

    # adultera o payload de uma linha
    lines = open(path).read().strip().split("\n")
    doc = json.loads(lines[1])
    doc["payload"]["idempotency_key"] = "tampered"
    lines[1] = json.dumps(doc, sort_keys=True)
    open(path, "w").write("\n".join(lines) + "\n")

    with pytest.raises(EventStoreError):
        EventStore(path)


def test_corrupt_line_is_detected(tmp_path):
    path = str(tmp_path / "events.jsonl")
    store = EventStore(path)
    store.append("x", {"a": 1})
    with open(path, "a") as fh:
        fh.write("{{{not json\n")
    with pytest.raises(EventStoreError):
        EventStore(path)
