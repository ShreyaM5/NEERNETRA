# 🌊 NEERNETRA

**Satellite-Driven Maritime Oil Spill Intelligence & Vessel Attribution Platform**

*Leveraging satellite imagery to determine oil spills at sea along with AIS data correlations to identify the vessel responsible for the spill.*

NEERNETRA is an automated intelligence pipeline that fuses remote-sensing satellite imagery (SAR/EO) with vessel traffic data (AIS) to detect, characterise and attribute oil spills at sea — surfacing investigative leads, quantifying environmental impact and generating ready-to-share reports through a single interactive dashboard.

---

## 🎯 About the Problem

Marine oil spills cause severe, often irreversible damage to coastal and marine ecosystems, yet in many cases the polluting vessel is never identified. The core challenge is threefold:

1. **Detect & characterise** the oil slick from satellite imagery — location, extent, geometry, and estimated age.
2. **Model the drift** of the slick — using oceanographic and meteorological data to *hindcast* the original release point and time, and to *forecast* the slick's future trajectory.
3. **Attribute the spill to a vessel** — reconstructing vessel traffic from historic AIS data around the origin window (space + time), filtering out irrelevant traffic, and scoring potential suspects on proximity, trajectory and behavioural anomalies.

---

## 💡 The Solution

NEERNETRA implements this end-to-end workflow as a modular, extensible pipeline with a rich visual interface:

| Capability | What it does |
|---|---|
| 📡 Spill Detection & Characterisation | Ingests detected slicks (location, extent, geometry, severity, confidence, satellite source) from satellite payloads and maintains a live spatio-temporal catalogue. |
| 🌀 Slick Drift Modelling | Integrates wind, surface current and sea-state environment for the incident window to support both backward tracing (origin point/time) and forward prediction of slick movement. |
| 🚢 Dark Vessel Intelligence | Correlates satellite-observed vessel detections with AIS tracking; identifies vessels near the slick with no tracking correspondence, inconsistent positional/temporal tracking, behavioural anomalies and dark contacts that may have switched off tracking and departed the area. |
| ⚖️ Cause Analysis | Infers possible causes (vessel-related, infrastructure-related, natural/other, unknown) from an evidence-based scoring model with uncertainty surfaced alongside confidence. |
| 🐠 Impact Assessment | Quantifies environmental and socio-economic exposure against coastal regions, fisheries zones and marine protected areas. |
| 📄 Automated Reporting | Generates individual spill reports and area-wise aggregate reports as rendered HTML documents on demand. |

An intuitive **Interactive Spill Intelligence Map** ties it all together — select any spill on the map and step through a guided investigation journey: **Map → Spill → Vessel Intelligence → Cause Analysis → Report → Impact**.

---
Prototype: [NEERNETRA](https://neernetra-mocha.vercel.app/overview)
## 🧠 System Architecture

```
                     ┌─────────────────────────────┐
 Satellite SAR/EO ──►│  Detection & Characterisation │
                     └──────────────┬──────────────┘
                     ┌──────────────▼──────────────┐
 Wind / Current /    │  Drift Modelling             │
 Met-Ocean data ────►│  (hindcast ↔ forecast)       │
                     └──────────────┬──────────────┘
                     ┌──────────────▼──────────────┐
 AIS feeds /         │  Vessel extraction &         │
 satellite detections│  attribution scoring         │
 of vessels ────────►│  (Dark Vessel Intelligence)  │
                     └──────────────┬──────────────┘
                                    ▼
              ┌────────────────────────────────────────────┐
              │  Intelligence Bundle (REST API, FastAPI)     │
              │  impact · cause · vessels · reports          │
              └────────────────────────────────────────────┘
                                    ▼
                    ┌───────────────────────────────┐
                    │  Interactive Dashboard        │
                    │  (React · TypeScript · Leaflet)│
                    └───────────────────────────────┘
```

The platform is organised around a clean **backend service layer** (FastAPI) and a **feature-rich React frontend**, connected over a documented REST API.

---

## 🧩 Key Modules

### 1. Interactive Spill Intelligence Map
- Multi-source basemaps (Mapbox satellite/streets, Esri satellite, OSM, CARTO) with an in-map layer controller.
- Animated, clearly-labelled modelling of monsoon **wind and surface currents** to support drift comprehension.
- Spill and vessel layers with confidence scores; flagged (dark) vessels are highlighted and linked to their spill by an association line.
- Click any spill or vessel to open the dedicated investigation panel.

### 2. Dark Vessel Intelligence (AIS Correlation)
- Compares satellite-observed vessel detections against AIS tracking reports.
- Flags vessels that require investigation on objective signals:
  - observed near the spill **without** corresponding tracking information;
  - tracked position/time **diverging materially** from the observation;
  - **dark contacts** — detected with no identifier/tracking, searched over a wider radius, since a vessel may disable AIS and move away to distance itself from the incident.
- Confidence is proximity-weighted: vessels **closer** to the spill carry a **stronger** investigative signal.
- Investigative only — flags are surfaced as *potential associations requiring investigation*, never as assertions of guilt.

### 3. Cause Analysis
- Evidence-based scoring across vessel-related, infrastructure-related, natural/other and unknown categories.
- Reports a possible cause with confidence, supporting factors, uncertainty and the exact evidence used.

### 4. Environmental & Socio-economic Impact
- Exposure computed against coastal reference regions, fisheries zones and marine protected areas.
- Contextual flags for spills sensitive to fishing grounds / protected ecosystems.

### 5. Automated Reporting
- Individual spill reports and area-wise aggregate reports rendered as standalone HTML.
- Full recommendation history retained by the API.

---

## 🛠 Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11 · FastAPI · SQLAlchemy 2 · Pydantic v2 · Shapely |
| Database | SQLite (SQLAlchemy ORM — swappable to PostgreSQL/PostGIS) |
| Frontend | React 18 · TypeScript · Vite · Leaflet / react-leaflet |
| Mapping | Mapbox GL / Esri World Imagery / OSM / CARTO basemaps |

---

## 📁 Repository Structure

```
NEERNETRA/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI application entry point
│   │   ├── config.py          # Environment-driven settings
│   │   ├── database.py        # SQLAlchemy engine & session
│   │   ├── core/              # Geo, vessel ingestion and domain helpers
│   │   ├── models/            # ORM models (spill, flagged vessel, cause, reports)
│   │   ├── schemas/           # API request/response models
│   │   ├── routers/           # map · vessels · impact · cause · reports
│   │   ├── services/          # Business logic layer
│   │   │   ├── map_service.py
│   │   │   ├── vessel_service.py     # Dark Vessel Intelligence
│   │   │   ├── impact_service.py
│   │   │   ├── cause_service.py
│   │   │   ├── intel_service.py
│   │   │   └── report_service.py
│   │   └── seed/              # Reference-data seeding
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── components/        # Map, investigation, reports UI
    │   ├── hooks/             # Data-fetching hooks
    │   ├── services/          # API client services
    │   └── types/             # Shared TypeScript types
    ├── .env.example
    └── package.json
```

---

## 🔌 API Reference

All endpoints are served under the `/api` prefix. Interactive documentation is available at `http://localhost:8000/docs` (Swagger).

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Service health check |
| `GET` | `/api/map/spills?bbox=…` | List detected spills (optionally by bounding box) |
| `GET` | `/api/map/spills/{spill_id}` | Spill detail with impact context |
| `GET` | `/api/map/spills/{spill_id}/intel` | Consolidated intelligence bundle (impact + vessels + cause) |
| `GET` | `/api/map/bounds` | Overall catalogue bounds |
| `POST` | `/api/vessels/analyze/{spill_id}` | Run Dark Vessel Intelligence for a spill |
| `GET` | `/api/vessels/flagged/{spill_id}` | Persisted flagged-vessel cases |
| `GET` | `/api/vessels/datasets` | Ingestion source availability status |
| `GET` | `/api/impact/{spill_id}` | Impact assessment for a spill |
| `POST` | `/api/impact/{spill_id}/analyze` | (Re)compute impact assessment |
| `GET` | `/api/impact/zones` | Geographic reference layers |
| `POST` | `/api/cause/analyze/{spill_id}` | Cause analysis for a spill |
| `GET` | `/api/cause/{spill_id}` | Persisted cause assessment |
| `GET` | `/api/cause` | Recent cause assessments |
| `POST` | `/api/reports/spill` | Generate an individual spill report |
| `POST` | `/api/reports/area` | Generate an area-wise aggregate report |
| `GET` | `/api/reports` | List generated reports |
| `GET` | `/api/reports/{report_id}` | Full report payload + HTML |
| `GET` | `/api/reports/{report_id}/html` | Rendered HTML document |

---

## 🚀 Getting Started

### Prerequisites
- Python 3.11+
- Node.js 18+

### 1. Backend (API)

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate  # Linux / macOS

pip install -r requirements.txt
uvicorn backend.app.main:app --reload --port 8000
```

The API is now live at `http://127.0.0.1:8000` — Swagger docs at `http://127.0.0.1:8000/docs`.

### 2. Frontend (Dashboard)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The dev server proxies `/api` requests to the backend at `127.0.0.1:8000`.

### Optional — Mapbox basemaps
Copy `frontend/.env.example` to `frontend/.env` and add your Mapbox public access token:

```
VITE_MAPBOX_TOKEN=your_mapbox_public_token
```

Without a token the dashboard automatically falls back to the bundled Esri/OSM/CARTO basemaps.

### Production build

```bash
cd frontend
npm run build      # type-checks with tsc and bundles with Vite
npm run preview
```

---

## 🧭 Investigation Workflow

1. **Map** — browse detected slicks over live basemaps with modelled wind/current overlay.
2. **Spill** — inspect the slick's characteristics, geometry and environment.
3. **Vessel Intelligence** — review satellite detections vs AIS tracking; flagged dark vessels are shown with confidence and association lines on the map.
4. **Cause Analysis** — inferred possible cause with evidence and uncertainty.
5. **Report** — generate a shareable HTML spill report.
6. **Impact** — final environmental & socio-economic impact reading.

---

## 🗺 Roadmap

- **Detection engine** — ML-based slick segmentation and characterisation directly from raw SAR/EO imagery (age estimation from backscatter signatures and morphology).
- **Drift engine refinement** — operational hindcasting from release-point probability fields and ensemble trajectory forecasting with met-ocean forcings.
- **AIS archive ingestion** — streaming of historical AIS feeds for traffic reconstruction around any origin window.
- **Attribution scoring model** — probabilistic vessel-suspect ranking integrating proximity, trajectory coherence and behavioural anomaly features.
- **Scalable storage** — PostgreSQL/PostGIS deployment for region-scale operations.

---

Built for **Smart India Hackathon 2026** — problem statement ID **26143**.
