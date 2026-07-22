"""
One-shot setup script: generates data, trains models, builds vector store.
Run once before starting the server.
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).parent
sys.path.insert(0, str(ROOT))

import pathlib
(ROOT / "models").mkdir(exist_ok=True)
(ROOT / "data").mkdir(exist_ok=True)

print("=" * 60)
print("Industrial Memory Intelligence — Setup")
print("=" * 60)

print("\n[1/3] Generating synthetic dataset and incident library…")
from data.generate_data import generate_dataset, generate_incidents
generate_dataset(5000)
generate_incidents()

print("\n[2/3] Training XGBoost + LSTM models…")
from models.train_models import train_xgb, train_lstm
train_xgb()
train_lstm()

print("\n[3/3] Building numpy vector store…")
from models.vector_store import get_collection
embs, meta = get_collection()
print(f"Vector store ready — {len(meta)} incidents indexed.")

print("\n" + "=" * 60)
print("Setup complete! Start the backend with:")
print("  cd backend && uvicorn main:app --reload --port 8000")
print("=" * 60)
