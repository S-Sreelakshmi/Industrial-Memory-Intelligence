"""
PrecedentAgent: queries vector store for most similar historical incident.
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from models.vector_store import retrieve_similar_incident

CRITICAL_THRESHOLD = 65.0   # risk score above which we trigger memory search

class PrecedentAgent:
    def __init__(self):
        self._cache: dict = {}   # zone_id → last retrieved incident

    def query(self, zone_id: str, risk_score: float, footprint: dict) -> dict | None:
        """Return similar incident if risk is critical, else None."""
        if risk_score < CRITICAL_THRESHOLD:
            return None

        result = retrieve_similar_incident(footprint)
        self._cache[zone_id] = result
        return result

    def get_cached(self, zone_id: str) -> dict | None:
        return self._cache.get(zone_id)

    def run(self, zone_id: str, risk_score: float, footprint: dict) -> dict | None:
        """Query vector store for precedent match and log search."""
        from agents.log_bus import log
        log("Querying vector store for precedent match")
        result = self.query(zone_id, risk_score, footprint)
        return result
