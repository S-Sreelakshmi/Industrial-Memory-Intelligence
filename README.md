# Industrial Memory Intelligence (IMI)

> AI-powered industrial safety platform — hackathon prototype
> Detects compound risk conditions in real time and explains them using historical incident precedent.
https://industrial-memory-intelligence.onrender.com
---

## Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+
- ~4 GB RAM (for sentence-transformer model)

---

### 1 — Backend Setup

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate

# Mac / Linux
source .venv/bin/activate

pip install -r requirements.txt

# Generate data + train models + build vector store (run ONCE, ~2-3 min)
python setup.py

# Start the API server
uvicorn main:app --reload --port 8000
```

Backend will be live at: http://localhost:8000

---

### 2 — Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Frontend will be live at: http://localhost:5173

---

### 3 — Run the Demo

1. Open http://localhost:5173 in your browser
2. Click **"Run Demo Scenario"** in the top-right header
3. Watch ZONE_4 escalate over ~30 seconds:
   - Gas readings ramp from baseline to 1450 ppm
   - Confined space permit at 12m, maintenance active, shift change in 8 min injected
   - Legacy system stays **GREEN** — IME engine turns **RED**
   - Memory card shows Visakhapatnam Steel Plant match + similarity score
   - Regulatory citations and mitigation checklist populate
   - Trace log shows live agent pipeline activity

---

## Architecture

```
backend/
├── main.py                  ← FastAPI app + background tick loop
├── setup.py                 ← One-shot setup (data + models + vectorstore)
├── requirements.txt
├── agents/
│   ├── telemetry_agent.py   ← Sensor simulation + scenario ramps
│   ├── registry_agent.py    ← Permit / maintenance / shift state
│   ├── correlation_agent.py ← XGBoost + LSTM fusion → risk score
│   ├── precedent_agent.py   ← Vector similarity search trigger
│   ├── compliance_agent.py  ← OISD + Factories Act citations
│   └── response_agent.py    ← Alert assembly + mitigation checklist
├── models/
│   ├── train_models.py      ← XGBoost + LSTM training
│   ├── vector_store.py      ← ChromaDB incident embedding + retrieval
│   └── [generated artifacts: xgb_risk.joblib, lstm_drift.pt, ...]
└── data/
    ├── generate_data.py     ← Synthetic 5000-row dataset + 15 incidents
    └── [generated: training_data.csv, incident_library.json, chroma_db/]

frontend/
├── src/
│   ├── App.jsx              ← Main layout
│   ├── hooks/useApi.js      ← Polling + SSE hooks
│   └── components/
│       ├── PlantHeatmap.jsx     ← SVG zone schematic
│       ├── ValidationMatrix.jsx ← Legacy vs IME side-by-side
│       ├── MemoryCard.jsx       ← Incident match + checklist
│       ├── TraceLog.jsx         ← Terminal log panel
│       └── Header.jsx           ← Demo button + lead-time badge
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/zones` | All zones risk state |
| GET | `/zones/{id}/alert` | Full alert for a zone |
| POST | `/simulate/scenario` | Trigger demo scenario |
| POST | `/simulate/reset` | Reset all zones |
| GET | `/trace` | SSE stream of processing log |
| GET | `/health` | Health check |

### Endpoint Reference & Example `curl` Commands

#### 1. GET `/zones`
Returns the current unified risk assessment, telemetry snapshots, active permits, and contributing factors for all monitored zones.
* **Example curl:**
  ```bash
  curl -s http://localhost:8000/zones
  ```

#### 2. GET `/zones/{zone_id}/alert`
Runs the full agent pipeline synchronously for the requested zone and returns the compiled alert output (including historical precedent matches and regulatory citations). Returns a `404 Not Found` if the zone is not in a critical risk state.
* **Example curl:**
  ```bash
  curl -s http://localhost:8000/zones/ZONE_4/alert
  ```

#### 3. POST `/simulate/scenario`
Triggers the playback of a scripted scenario JSON file from `backend/data/scenarios/`, slowly ramping up zone parameters in real-time using time-based keyframe interpolation.
* **Body:** `{"scenario_name": "vizag_pattern"}`
* **Example curl:**
  * **Unix/macOS (or Windows Git Bash):**
    ```bash
    curl -X POST -H "Content-Type: application/json" -d '{"scenario_name": "vizag_pattern"}' http://localhost:8000/simulate/scenario
    ```
  * **Windows Cmd / PowerShell:**
    ```powershell
    curl.exe -X POST -H "Content-Type: application/json" -d "{\""scenario_name\"": \""vizag_pattern\""}" http://localhost:8000/simulate/scenario
    ```

#### 4. GET `/trace`
Streams the live event processing logs in a standard Server-Sent Events (SSE) format, outputting logging lines emitted by agents during runtime.
* **Example curl:**
  ```bash
  curl -N -s http://localhost:8000/trace
  ```

---

## Demo Scenario: `vizag_pattern`

Modelled on the Visakhapatnam Steel Plant coke oven battery incident pattern (Jan 2025):
- Gas ramps from baseline to 1450 ppm over ~60 seconds
- Confined space permit at 12 m injected
- Maintenance active flag set
- Shift change countdown set to 8 minutes
- Legacy threshold: stays GREEN (no single threshold crossed until ~1200 ppm)
- IME compound score: goes CRITICAL at ~600-700 ppm (compound factors)
- Memory search returns Visakhapatnam match with ~85% similarity

---

## Optional: LLM-Enhanced Alert Text

Set `OPENAI_API_KEY` environment variable before starting the backend for GPT-4 phrased alert text. Falls back to template-based text if not set.

```bash
set OPENAI_API_KEY=sk-...   # Windows
export OPENAI_API_KEY=sk-... # Mac/Linux
```
