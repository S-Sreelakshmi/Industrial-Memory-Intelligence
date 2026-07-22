"""
Vector store using sentence-transformers + numpy for cosine similarity.
No chromadb or faiss required — pure numpy for Windows compatibility.
"""
import json, pathlib, numpy as np
from sentence_transformers import SentenceTransformer

BASE     = pathlib.Path(__file__).parent.parent
INC_PATH = BASE / "data" / "incident_library.json"
INDEX_PATH = BASE / "data" / "incident_embeddings.npy"
META_PATH  = BASE / "data" / "incident_meta.json"

_model      = None
_embeddings = None
_meta       = None

MODEL_NAME = "all-MiniLM-L6-v2"


def _get_model():
    global _model
    if _model is None:
        print("[VectorStore] Loading sentence-transformer model…")
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def _incident_text(inc: dict) -> str:
    parts = [
        inc["name"],
        inc["narrative"],
        f"Zone type: {inc['zone_type']}",
        f"Gas PPM: {inc['gas_ppm']}, rate of change: {inc['gas_rate_of_change']} ppm/min",
        f"Permit type: {inc['permit_type']}, distance: {inc['permit_distance_m']}m",
        f"Maintenance active: {inc['maintenance_active']}",
        f"Shift change proximity: {inc['shift_change_proximity_minutes']} minutes",
        " | ".join(inc.get("regulatory_violations", [])),
    ]
    return " ".join(str(p) for p in parts)


def _live_footprint_text(footprint: dict) -> str:
    return (
        f"Zone {footprint.get('zone_id','?')} | "
        f"Gas: {footprint.get('gas_ppm','?')} ppm, "
        f"Rate: {footprint.get('gas_rate_of_change','?')} ppm/min | "
        f"Permit: {footprint.get('permit_type','none')} "
        f"at {footprint.get('permit_distance_m','?')}m | "
        f"Maintenance: {footprint.get('maintenance_active','?')} | "
        f"Shift change in: {footprint.get('shift_change_proximity_minutes','?')} min | "
        f"Risk factors: {', '.join(footprint.get('contributing_factors', []))}"
    )


def _cosine_similarity(a: np.ndarray, B: np.ndarray) -> np.ndarray:
    """Cosine similarity between vector a and matrix B (rows)."""
    a_norm = a / (np.linalg.norm(a) + 1e-9)
    B_norm = B / (np.linalg.norm(B, axis=1, keepdims=True) + 1e-9)
    return B_norm @ a_norm


def get_collection():
    """Load or build the embedding index. Returns (embeddings, meta_list)."""
    global _embeddings, _meta

    if _embeddings is not None and _meta is not None:
        return _embeddings, _meta

    # Load from cache if exists
    if INDEX_PATH.exists() and META_PATH.exists():
        _embeddings = np.load(INDEX_PATH)
        with open(META_PATH) as f:
            _meta = json.load(f)
        print(f"[VectorStore] Loaded {len(_meta)} incident embeddings from cache.")
        return _embeddings, _meta

    # Build from scratch
    if not INC_PATH.exists():
        from data.generate_data import generate_incidents
        generate_incidents()

    with open(INC_PATH) as f:
        incidents = json.load(f)

    model = _get_model()
    texts = [_incident_text(inc) for inc in incidents]

    print(f"[VectorStore] Embedding {len(texts)} incidents…")
    embs = model.encode(texts, show_progress_bar=False, normalize_embeddings=True)

    np.save(INDEX_PATH, embs)
    meta_list = [
        {
            "id":              inc["id"],
            "name":            inc["name"],
            "date":            inc["date"],
            "zone_type":       inc["zone_type"],
            "gas_ppm":         inc["gas_ppm"],
            "permit_type":     inc["permit_type"],
            "permit_distance_m": inc["permit_distance_m"],
            "maintenance_active": inc["maintenance_active"],
            "shift_change_proximity_minutes": inc["shift_change_proximity_minutes"],
            "narrative":       inc["narrative"],
            "regulatory_violations": inc.get("regulatory_violations", []),
        }
        for inc in incidents
    ]
    with open(META_PATH, "w") as f:
        json.dump(meta_list, f, indent=2)
    _meta = meta_list
    _embeddings = embs

    print(f"[VectorStore] Indexed {len(incidents)} incidents.")
    return _embeddings, _meta


def retrieve_similar_incident(footprint: dict) -> dict:
    """Return top-1 most similar historical incident with cosine similarity score."""
    embs, meta = get_collection()
    model = _get_model()

    query     = _live_footprint_text(footprint)
    q_emb     = model.encode([query], normalize_embeddings=True)[0]
    sims      = _cosine_similarity(q_emb, embs)
    top_idx   = int(np.argmax(sims))
    sim_score = float(sims[top_idx])

    inc = meta[top_idx]
    return {
        "incident_id":    inc["id"],
        "name":           inc["name"],
        "date":           inc["date"],
        "zone_type":      inc["zone_type"],
        "similarity_score": round(sim_score, 3),
        "narrative":      inc["narrative"],
        "regulatory_violations": inc["regulatory_violations"],
        "feature_snapshot": {
            "gas_ppm":               inc["gas_ppm"],
            "permit_type":           inc["permit_type"],
            "permit_distance_m":     inc["permit_distance_m"],
            "maintenance_active":    inc["maintenance_active"],
            "shift_change_proximity_minutes": inc["shift_change_proximity_minutes"],
        },
    }


if __name__ == "__main__":
    embs, meta = get_collection()
    print(f"Index: {embs.shape}, {len(meta)} incidents")
    test = {
        "zone_id": "ZONE_4",
        "gas_ppm": 1400,
        "gas_rate_of_change": 50,
        "permit_type": "confined_space",
        "permit_distance_m": 12,
        "maintenance_active": True,
        "shift_change_proximity_minutes": 7,
        "contributing_factors": ["elevated_gas", "confined_space_permit", "shift_changeover"],
    }
    result = retrieve_similar_incident(test)
    print(json.dumps({k: v for k, v in result.items() if k != 'narrative'}, indent=2))
