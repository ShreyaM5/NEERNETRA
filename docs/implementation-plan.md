# NEERNETRA – Implementation Plan (Phase 2: Production Pipeline)

## 1. Replace Placeholder Data with Real Data

| Item | File(s) |
|---|---|
| Replace demo/seed spill records with real detections ingested via API | `backend/app/seed/demo_data.py` -> remove; ingest spill records through the API or a data-loading pipeline |
| Replace reference GIS with authoritative Indian datasets (INCOIS, DG Shipping, ICZM, IUCN-MPA) | `backend/app/data/gis/coastal_regions.geojson`, `backend/app/data/gis/fisheries_zones.geojson`, `backend/app/data/gis/marine_areas.geojson` - replace contents, or fetch on load |
| Replace hardcoded vessel observations with real AIS + SAR feeds | `backend/app/data/vessels/satellite_observations.geojson`, `backend/app/data/vessels/ais_tracking.geojson` -> remove; read from AIS archive in `backend/app/core/vessels/loader.py` |

## 2. Detection Engine (SAR / EO Slick Segmentation & Characterisation)

New files:

| Item | File |
|---|---|
| Slick segmentation model + inference (CNN / U-Net on Sentinel-1) | `backend/app/core/detection/__init__.py`, `backend/app/core/detection/segmenter.py` |
| Slick geometry, extent, area and age estimation | `backend/app/core/detection/characterize.py` |
| Satellite payload ingestion (Sentinel-1 via GEE / EO API) | `backend/app/core/detection/ingest.py` |
| Service layer and API endpoints for detection/ingestion | `backend/app/services/satellite_service.py`, `backend/app/routers/satellite.py` |

Suggested endpoints:

- `POST /api/satellite/ingest` - submit raw satellite payload
- `POST /api/satellite/detect` - run detection + characterisation
- `GET /api/satellite/detections/{id}` - retrieval

## 3. Drift Modelling (Hindcast + Forecast)

New files:

| Item | File |
|---|---|
| Met-ocean data client (wind, current, SST, waves) | `backend/app/core/met.py` or `backend/app/core/ocean.py` |
| Lagrangian / advection-diffusion drift engine | `backend/app/core/drift.py` |
| Service + router for hindcast/forecast endpoints | `backend/app/services/drift_service.py`, `backend/app/routers/drift.py` |

Suggested endpoints:

- `GET /api/drift/{spill_id}/hindcast` - trace slick to origin point/time
- `GET /api/drift/{spill_id}/forecast` - predict future slick path
- `GET /api/ocean/conditions/{bbox}` - met/ocean data for map overlay

## 4. AIS Correlation & Attribution (Suspect Scoring)

| Item | File |
|---|---|
| Vessel trajectory reconstruction from AIS archive (space-time grid around origin window) | `backend/app/core/vessels/trajectory.py` |
| Suspect scoring model: proximity, trajectory coherence, behavioural anomalies | `backend/app/core/attribution/score.py` |
| Replace current rule-based scoring with the model | `backend/app/services/vessel_service.py` (rewrite the `DarkVesselAnalyzer` scoring) |
| Async job queue for heavy analysis | `backend/app/worker.py` + Celery/Redis configuration |

## 5. Database & Models

| Item | File |
|---|---|
| Move SQLite -> PostgreSQL + PostGIS | `backend/app/config.py` (`DATABASE_URL`), `backend/app/database.py` |
| New tables: SlickDetection, SlickTrajectory, VesselTrajectory, AttributionScore | `backend/app/models/detection.py`, `backend/app/models/trajectory.py`, `backend/app/models/attribution.py` |
| Register new models | `backend/app/models/__init__.py` |
| Add geospatial column types | `backend/app/models/spill.py` and dependent models |

## 6. API Routers & Authentication

| Item | File |
|---|---|
| Satellite detection router | `backend/app/routers/satellite.py` |
| Drift router | `backend/app/routers/drift.py` |
| JWT auth router for operational users | `backend/app/routers/auth.py` |
| Register new routers and attach auth dependencies | `backend/app/main.py` |

## 7. Frontend

| Item | File |
|---|---|
| Traffic/drift trajectory layer with animation (forecast + hindcast) | `frontend/src/components/map/TrajectoryLayer.tsx` (integrate in `MapView.tsx`) |
| Replace modelled overlay with real met-ocean rendering | `frontend/src/components/map/FlowLayer.tsx` (consume `/api/ocean` / `/api/drift`) |
| Time slider for detection age -> drift simulation | `frontend/src/components/map/TimeSlider.tsx`, wired into `MapView.tsx` |
| Login UI and authenticated API client | `frontend/src/components/auth/LoginPage.tsx`, `frontend/src/services/authService.ts`; attach token in `frontend/src/services/*` |
| Real-time spill updates (polling / websocket) | `frontend/src/hooks/useSpills.ts`, `frontend/src/hooks/useSpillIntel.ts` |

## 8. Infrastructure / Deployment

| Item | File |
|---|---|
| Containerise backend and frontend | `backend/Dockerfile`, `frontend/Dockerfile` |
| Orchestration: API + UI + PostGIS + Redis + worker | `docker-compose.yml` |
| CI pipeline (lint + test + build) | `.github/workflows/ci.yml` |
| Backend tests | `backend/tests/` |

## Recommended Implementation Priority

1. Real GIS reference data (replace placeholder GeoJSON)
2. Spill ingestion pipeline (remove `demo_data.py`)
3. Drift / met-ocean engine
4. AIS archive ingestion + suspect-scoring model
5. SAR detection model
6. PostgreSQL / PostGIS migration
7. Containerisation + deployment