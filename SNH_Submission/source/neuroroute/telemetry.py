from collections import deque
from datetime import datetime, timezone
from threading import Lock

class InMemoryTelemetry:
    """Volatile single-process telemetry; replace with durable storage later."""
    def __init__(self, max_events=2000):
        self._events, self._lock = deque(maxlen=max_events), Lock()
    def record(self, event_type, request_id, payload):
        event = {"timestamp":datetime.now(timezone.utc).isoformat(),"event_type":event_type,"request_id":request_id,"payload":payload}
        with self._lock: self._events.append(event)
    def recent(self, limit=100):
        with self._lock: return list(self._events)[-limit:]

telemetry = InMemoryTelemetry()
