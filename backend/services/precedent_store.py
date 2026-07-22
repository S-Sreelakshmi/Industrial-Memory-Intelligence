"""
PrecedentStore — hybrid vector similarity search for historical safety incidents.

Architecture
------------
A FAISS IndexFlatIP is built over *normalized numeric feature vectors* (not text).
Cosine similarity on those vectors gives precise, deterministic matching based on
actual measured conditions (gas_ppm, permit_type, distance, maintenance, shift).

A separate SentenceTransformer embedding index on incident narratives is maintained
for semantic enrichment, but the primary retrieval key is the numeric feature vector.

Public API
----------
    initialize_store(force_rebuild=False)
    find_closest_incident(risk_footprint: dict) -> dict
"""

from __future__ import annotations
import json
import pathlib
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

# ── paths ──────────────────────────────────────────────────────────────────────
BASE          = pathlib.Path(__file__).parent.parent
INCIDENTS_PATH = BASE / "data" / "incidents.json"
FEAT_INDEX     = BASE / "data" / "prec_feat.index"
TEXT_EMBS      = BASE / "data" / "prec_text.npy"
META_PATH      = BASE / "data" / "prec_meta.json"

MODEL_NAME = "all-MiniLM-L6-v2"

# ── permit encoding (must match correlation_agent.py) ─────────────────────────
PERMIT_MAP: dict[str, int] = {
    "none": 0, "hot_work": 1, "confined_space": 2, "electrical": 3
}

# ── module-level singletons ───────────────────────────────────────────────────
_feat_index: faiss.Index | None = None
_text_embs:  np.ndarray  | None = None
_meta:       list[dict]  | None = None
_st_model:   SentenceTransformer | None = None


# ── helpers ───────────────────────────────────────────────────────────────────

def _st() -> SentenceTransformer:
    global _st_model
    if _st_model is None:
        _st_model = SentenceTransformer(MODEL_NAME)
    return _st_model


def _feat_vec(snap: dict) -> np.ndarray:
    """Convert a feature-snapshot dict → scaled 6-D float32 vector (NOT normalised).
    We deliberately keep absolute magnitudes so L2 distance reflects numeric proximity."""
    gas  = float(snap.get("gas_ppm", 0))
    perm = float(PERMIT_MAP.get(str(snap.get("permit_type", "none")), 0))
    dist = float(snap.get("permit_distance", snap.get("permit_distance_m", 200)))
    mnt  = float(1 if snap.get("maintenance_active") else 0)
    shft = float(snap.get("shift_change_proximity_minutes", 120))
    pact = float(1 if snap.get("permit_active") else 0)

    # Scale each dimension into [0, 1] — but do NOT unit-normalise the whole vector
    return np.array(
        [gas / 3000.0, perm / 3.0, min(dist, 200) / 200.0,
         mnt,          min(shft, 120) / 120.0,   pact],
        dtype=np.float32,
    ).reshape(1, -1)


def _narrative_text(inc: dict) -> str:
    snap = inc["feature_snapshot"]
    return (
        f"{inc['incident_name']}. "
        f"Zone: {inc['zone_type']}. "
        f"{inc['narrative']} "
        f"Gas: {snap['gas_ppm']} ppm. "
        f"Permit: {snap['permit_type']} at {snap['permit_distance']} m. "
        f"Maintenance: {snap['maintenance_active']}. "
        f"Shift change: {snap['shift_change_proximity_minutes']} min."
    )


# ── store initialization ──────────────────────────────────────────────────────

def initialize_store(force_rebuild: bool = False) -> None:
    """Build or load the dual FAISS + text-embedding index."""
    global _feat_index, _text_embs, _meta

    if (not force_rebuild
            and FEAT_INDEX.exists()
            and TEXT_EMBS.exists()
            and META_PATH.exists()):
        _feat_index = faiss.read_index(str(FEAT_INDEX))
        _text_embs  = np.load(str(TEXT_EMBS))
        with open(META_PATH, encoding="utf-8") as f:
            _meta = json.load(f)
        print(f"[PrecedentStore] Loaded {len(_meta)} incidents from cache.")
        return

    if not INCIDENTS_PATH.exists():
        raise FileNotFoundError(f"Incident library not found: {INCIDENTS_PATH}")

    with open(INCIDENTS_PATH, encoding="utf-8") as f:
        incidents = json.load(f)

    # ── build numeric feature FAISS index ─────────────────────────────────────
    feat_vecs = np.vstack([_feat_vec(inc["feature_snapshot"]) for inc in incidents])
    feat_idx  = faiss.IndexFlatL2(feat_vecs.shape[1])   # L2 distance (lower = closer)
    feat_idx.add(feat_vecs)

    # ── build narrative text embeddings ───────────────────────────────────────
    print(f"[PrecedentStore] Embedding {len(incidents)} incident narratives…")
    texts     = [_narrative_text(inc) for inc in incidents]
    text_embs = _st().encode(texts, normalize_embeddings=True,
                              show_progress_bar=False).astype(np.float32)

    # ── persist ───────────────────────────────────────────────────────────────
    META_PATH.parent.mkdir(parents=True, exist_ok=True)
    faiss.write_index(feat_idx, str(FEAT_INDEX))
    np.save(str(TEXT_EMBS), text_embs)
    with open(META_PATH, "w", encoding="utf-8") as f:
        json.dump(incidents, f, indent=2, ensure_ascii=False)

    _feat_index = feat_idx
    _text_embs  = text_embs
    _meta       = incidents
    print("[PrecedentStore] Index built and cached.")


# ── public API ────────────────────────────────────────────────────────────────

def find_closest_incident(risk_footprint: dict) -> dict:
    """
    Match a live risk footprint against the historical incident library.

    Retrieval strategy
    ------------------
    Primary key  : cosine similarity on normalized numeric feature vectors
                   (gas_ppm, permit_type, permit_distance, maintenance_active,
                    shift_change_proximity_minutes, permit_active).
    Secondary key: cosine similarity on SentenceTransformer narrative embedding,
                   used only to break exact feature ties.
    Final score  : 0.8 × feat_sim + 0.2 × text_sim   (reported as similarity_score)

    Parameters
    ----------
    risk_footprint : dict
        Must contain keys matching the feature_snapshot schema.

    Returns
    -------
    dict with keys: incident_name, date, zone_type, narrative,
                    regulatory_violations, feature_snapshot, similarity_score.
    """
    global _feat_index, _text_embs, _meta
    if _feat_index is None or _meta is None:
        initialize_store()

    # ── numeric feature similarity (L2 → invert to similarity) ──────────────────
    q_feat  = _feat_vec(risk_footprint)                          # (1, 6)
    feat_D, feat_I = _feat_index.search(q_feat, len(_meta))     # L2 distances

    # Convert L2 distance to similarity: sim = 1 / (1 + distance)
    feat_scores = np.zeros(len(_meta), dtype=np.float32)
    for rank, idx in enumerate(feat_I[0]):
        feat_scores[idx] = 1.0 / (1.0 + float(feat_D[0][rank]))

    # ── narrative text similarity ──────────────────────────────────────────────
    # Build query text the same way we build the incident description
    q_text = (
        f"Incident conditions: gas {risk_footprint.get('gas_ppm', '?')} ppm, "
        f"permit {risk_footprint.get('permit_type','none')} "
        f"at {risk_footprint.get('permit_distance', risk_footprint.get('permit_distance_m','?'))} m, "
        f"maintenance {'active' if risk_footprint.get('maintenance_active') else 'inactive'}, "
        f"shift change in {risk_footprint.get('shift_change_proximity_minutes','?')} min."
    )
    q_txt_emb = _st().encode([q_text], normalize_embeddings=True).astype(np.float32)
    text_scores = (_text_embs @ q_txt_emb.T).flatten()          # cosine via dot

    # ── fused score ───────────────────────────────────────────────────────────
    fused = 0.8 * feat_scores + 0.2 * text_scores
    top_idx     = int(np.argmax(fused))
    top_feat    = float(feat_scores[top_idx])
    top_text    = float(text_scores[top_idx])
    top_fused   = float(fused[top_idx])

    inc = _meta[top_idx]
    return {
        "incident_name":         inc["incident_name"],
        "date":                  inc["date"],
        "zone_type":             inc["zone_type"],
        "narrative":             inc["narrative"],
        "regulatory_violations": inc.get("regulatory_violations", []),
        "feature_snapshot":      inc["feature_snapshot"],
        "similarity_score":      round(top_fused, 4),
        "_debug": {
            "feature_similarity": round(top_feat, 4),
            "text_similarity":    round(top_text, 4),
        },
    }


# ── self-test ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys

    print("=" * 60)
    print("PrecedentStore — Self Test")
    print("=" * 60)

    initialize_store(force_rebuild=True)

    # Footprint closely matching INC-001 (Visakhapatnam coke oven explosion)
    vizag_footprint = {
        "gas_ppm":                      1450.0,
        "permit_active":                True,
        "permit_type":                  "confined_space",
        "permit_distance":              12.0,
        "maintenance_active":           True,
        "shift_change_proximity_minutes": 8.0,
    }

    print("\nQuerying with Visakhapatnam-like footprint…")
    result = find_closest_incident(vizag_footprint)

    print(f"\n  Match       : {result['incident_name']}")
    print(f"  Date        : {result['date']}")
    print(f"  Fused score : {result['similarity_score']}")
    print(f"  Feat  score : {result['_debug']['feature_similarity']}")
    print(f"  Text  score : {result['_debug']['text_similarity']}")
    print(f"  Narrative   : {result['narrative'][:120]}…")
    print(f"\n  Violations  :")
    for v in result["regulatory_violations"]:
        print(f"    • {v}")

    # Assertions
    ok = True
    if "Visakhapatnam" not in result["incident_name"]:
        print("\n❌ FAIL: Wrong incident retrieved.")
        ok = False
    if result["similarity_score"] < 0.85:
        print(f"\n❌ FAIL: Score {result['similarity_score']} below 0.85 threshold.")
        ok = False
    if ok:
        print("\n✅ SUCCESS — Visakhapatnam incident retrieved with high confidence.")
    else:
        sys.exit(1)
