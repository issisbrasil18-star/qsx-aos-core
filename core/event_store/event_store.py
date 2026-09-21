"""QSX-AOS Core — Persistent Event Store with hash chain (event.v1).

Autoridade única de verdade histórica: eventos imutáveis, hash chain,
replay e detecção de corrupção direta.

Regras (RC 1.7 / roadmap institucional, Frente 5):
- Todo evento carrega seq, prev_hash e hash (cadeia verificável).
- Evento duplicado (mesmo event_id) não cria segunda entrada.
- Telemetria persistida sobrevive a reload do EventStore.
- Corrupção direta do arquivo é detectada no reload e via verify_chain().
"""
import hashlib
import json
import os
import threading
from datetime import datetime, timezone


class EventStoreError(Exception):
    """Corrupção ou inconsistência detectada no event store."""


class EventStore:
    GENESIS = "0" * 64
    VERSION = "event.v1"

    def __init__(self, path=None):
        self._lock = threading.Lock()
        self.events = []
        self._path = path
        if path and os.path.exists(path):
            self._reload()

    # ------------------------------------------------------------------ hash
    @staticmethod
    def _hash_event(seq, prev_hash, event_id, event_type, payload):
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        blob = f"{seq}|{prev_hash}|{event_id}|{event_type}|{canonical}"
        return hashlib.sha256(blob.encode()).hexdigest()

    # ---------------------------------------------------------------- append
    def append(self, event_type, payload, event_id=None):
        """Anexa um evento. Retorna (evento, created). Idempotente por event_id."""
        with self._lock:
            if event_id is not None:
                for existing in self.events:
                    if existing["event_id"] == event_id:
                        return existing, False

            seq = len(self.events)
            prev_hash = self.events[-1]["hash"] if self.events else self.GENESIS
            event_id = event_id or f"evt-{seq:08d}"
            event = {
                "event_id": event_id,
                "type": event_type,
                "version": self.VERSION,
                "ts": datetime.now(timezone.utc).isoformat(),
                "seq": seq,
                "prev_hash": prev_hash,
                "payload": payload,
            }
            event["hash"] = self._hash_event(
                seq, prev_hash, event_id, event_type, payload
            )
            self.events.append(event)
            self._persist(event)
            return event, True

    # -------------------------------------------------------------- consulta
    def find_by_idempotency(self, idempotency_key):
        for event in self.events:
            if event["payload"].get("idempotency_key") == idempotency_key:
                return event
        return None

    def by_type(self, event_type):
        return [e for e in self.events if e["type"] == event_type]

    # ----------------------------------------------------------- integridade
    def verify_chain(self):
        """Retorna (ok, broken_seq). Recalcula a cadeia inteira."""
        prev_hash = self.GENESIS
        for index, event in enumerate(self.events):
            if event["seq"] != index:
                return False, event["seq"]
            if event["prev_hash"] != prev_hash:
                return False, event["seq"]
            expected = self._hash_event(
                event["seq"], prev_hash, event["event_id"],
                event["type"], event["payload"],
            )
            if event["hash"] != expected:
                return False, event["seq"]
            prev_hash = event["hash"]
        return True, None

    # ---------------------------------------------------------- persistência
    def _persist(self, event):
        if not self._path:
            return
        with open(self._path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, sort_keys=True) + "\n")

    def _reload(self):
        with open(self._path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise EventStoreError(
                        f"linha corrompida no event store ({self._path})"
                    ) from exc
                self.events.append(event)
        ok, broken = self.verify_chain()
        if not ok:
            raise EventStoreError(
                f"corrupção detectada na cadeia no evento seq={broken} ({self._path})"
            )
