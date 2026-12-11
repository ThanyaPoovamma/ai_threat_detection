# System Architecture

## 1. High-Level Overview

The **AI-Powered Network Intrusion Detection System** follows a clean three-tier architecture designed for readability, modularity, and academic maintainability:

```text
+---------------------------+        HTTP / JSON / Multipart CSV        +-------------------------------+
|  React + Vite Dashboard   | <---------------------------------------> |        FastAPI Backend        |
|  (Recharts + CSS UI)      |                                           |  /api/health, /metrics,       |
+---------------------------+                                           |  /traffic, /detect, /upload,  |
                                                                        |  /alerts, /model/performance  |
                                                                        +---------------+---------------+
                                                                                        |
                                                                                        v
+---------------------------+        +---------------------------+        +-------------+---------------+
|   SQLite Persistence      | <----- |  Alert & Risk Scoring     | <----- | Preprocessing & ML Inference  |
|   - traffic_flows         |        |  - Low / Medium / High    |        | - Random Forest Pipeline      |
|   - alerts                |        |  - Analyst review status  |        | - Isolation Forest Pipeline   |
+---------------------------+        +---------------------------+        +-----------------------------+
```

## 2. Backend Layers (`backend/`)

- **`backend/config.py`**: Loads environment variables (`.env` optional) and resolves paths for SQLite, dataset, and model artifacts.
- **`backend/database.py`**: Manages SQLite connections and initializes `traffic_flows` and `alerts` tables with indexes.
- **`backend/schemas.py`**: Enforces strict Pydantic v2 request/response validation and domain bounds.
- **`backend/services/preprocessing.py`**: Validates feature schemas, coerces numeric types, guards domain bounds, preserves missing values for pipeline imputation, and extracts human-readable heuristic indicators.
- **`backend/services/model_service.py`**: Loads and caches serialized `rf_pipeline.joblib`, `if_pipeline.joblib`, and `model_metrics.json`.
- **`backend/services/prediction.py`**: Executes dual-model inference, combines supervised probability and unsupervised anomaly scores into a 0–100 risk score, assigns severity (`Low`, `Medium`, `High`), and persists flows/alerts.
- **`backend/services/alert_service.py`**: Formats defensive analyst alerts, queries alert history with filters, and updates analyst triage status (`Open`, `Under Review`, `Resolved`, `Dismissed`).
- **`backend/routes/`**: Separates HTTP route handlers by domain (`traffic.py`, `detection.py`, `alerts.py`, `metrics.py`).

## 3. Frontend Layers (`frontend/src/`)

- **`services/api.js`**: Centralized `fetch` client targeting `/api/*` (proxied by Vite during local development or configured via `VITE_API_BASE_URL`).
- **`components/`**: Reusable `Sidebar`, `StatCard`, and `SeverityBadge` UI components.
- **`pages/`**: Six dedicated analytical views (`OverviewPage`, `TrafficPage`, `DetectionPage`, `AlertsPage`, `PerformancePage`, `AboutPage`) with Recharts visualizations and interactive controls.
