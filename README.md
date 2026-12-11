# AI-Powered Network Intrusion Detection System

An academic, beginner-maintainable **defensive network security analytics prototype** that analyses structured network-flow records using supervised and unsupervised machine learning to highlight suspicious traffic patterns through an interactive React dashboard.

> **Important Scope Notice:** This is an academic research prototype, **not** a production intrusion prevention system (IPS). Flagged records represent statistical indicators requiring human analyst review—not confirmed attacks. Performance metrics reported below were measured on a reproducible **synthetic** dataset and do not validate real-world threat detection.

---

## Table of Contents

- [Overview](#overview)
- [Problem Statement](#problem-statement)
- [Objectives](#objectives)
- [Features](#features)
- [Technologies Used](#technologies-used)
- [System Architecture](#system-architecture)
- [Folder Structure](#folder-structure)
- [Dataset Description](#dataset-description)
- [Methodology](#methodology)
- [Model Evaluation](#model-evaluation)
- [Installation Instructions (Windows)](#installation-instructions-windows)
- [How to Run](#how-to-run)
- [Screenshots](#screenshots)
- [Limitations](#limitations)
- [Future Enhancements](#future-enhancements)
- [Author](#author)

---

## Overview

Modern networks generate high volumes of flow metadata (durations, byte counts, packet counts, destination ports, connection failures, and TCP flag ratios). Manually inspecting raw flow logs is slow and error-prone. This project demonstrates how a **Random Forest Classifier** (supervised baseline) and an **Isolation Forest** (unsupervised anomaly detector) can work together inside a FastAPI + SQLite + React application to surface suspicious flows, explain contributing feature indicators, and manage analyst review alerts.

## Problem Statement

Security analysts and students learning network defense often lack transparent, end-to-end tools that connect machine learning pipelines to practical triage workflows without hiding logic inside opaque black boxes or requiring complex enterprise infrastructure.

## Objectives

1. Build a clean, leak-free Python machine learning pipeline for network-flow classification (`normal` vs. `suspicious`).
2. Compare supervised classification (Random Forest) against unsupervised anomaly detection (Isolation Forest).
3. Serve real-time single-flow inspection and batch CSV analysis via a validated FastAPI REST API with SQLite persistence.
4. Present live database metrics, alerts, traffic distributions, and honest model evaluations in a modern cybersecurity dashboard.
5. Maintain strict defensive boundaries—zero offensive scanning, packet injection, exploitation, or automated blocking.

## Features

- **Overview Dashboard:** Real-time SQLite KPIs (total analysed flows, normal vs. suspicious counts, suspicious percentage), traffic distribution chart, alert severity chart, and recent alerts table.
- **Network Traffic Analytics:** Filterable & searchable flow table, destination port distribution chart, summary statistics, and validated CSV batch upload (`POST /api/upload`).
- **Threat Detection Inspector:** Interactive single-flow analysis form (`POST /api/detect`) with quick demo presets, dual-model confidence/anomaly scoring, `0–100` risk gauge, Low/Medium/High severity categorization, and transparent feature indicators.
- **Alert History & Triage:** SQLite-backed alert management with severity/status filters and interactive status updates (`Open`, `Under Review`, `Resolved`, `Dismissed`).
- **Model Performance View:** Held-out test evaluation metrics (Accuracy, Precision, Recall, F1-Score, ROC-AUC), confusion matrix, feature importance chart, and Random Forest vs. Isolation Forest comparison.
- **Automated Test Suite:** `pytest` coverage for preprocessing, missing-value handling, invalid CSVs, ML predictions, and FastAPI endpoints.

## Technologies Used

- **Backend & ML:** Python 3.13, FastAPI, Uvicorn, Scikit-learn, Pandas, NumPy, Joblib, Pydantic
- **Database:** SQLite (`sqlite3`)
- **Frontend:** React 18, Vite, JavaScript, CSS3, Recharts, Lucide React
- **Testing & Notebooks:** Pytest, HTTPX TestClient, Jupyter Notebooks

## System Architecture

```text
React + Vite Dashboard (Recharts)
        |
        |  REST API (/api/*)
        v
FastAPI Backend (Pydantic Validation + CORS)
        |
        +---> Preprocessing & Domain Bounds Check (backend/services/preprocessing.py)
        +---> ML Inference (Random Forest + Isolation Forest Pipelines)
        +---> Risk Scoring & Transparent Indicators (Low / Medium / High)
        +---> SQLite Database (traffic_flows & alerts tables)
```

For deeper architectural details, see [docs/architecture.md](docs/architecture.md).

## Folder Structure

```text
AI-Network-Intrusion-Detection/
├── backend/
│   ├── main.py
│   ├── config.py
│   ├── schemas.py
│   ├── database.py
│   ├── routes/
│   │   ├── alerts.py
│   │   ├── detection.py
│   │   ├── metrics.py
│   │   └── traffic.py
│   └── services/
│       ├── alert_service.py
│       ├── model_service.py
│       ├── prediction.py
│       └── preprocessing.py
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── components/
│       ├── pages/
│       ├── services/
│       └── styles/
├── data/
│   ├── sample_network_flows.csv
│   └── DATASET_CARD.md
├── models/
│   ├── train.py
│   ├── evaluate.py
│   └── predict.py
├── notebooks/
│   ├── 01_data_exploration.ipynb
│   └── 02_model_training.ipynb
├── tests/
│   ├── test_api.py
│   ├── test_model.py
│   └── test_preprocessing.py
├── docs/
│   ├── architecture.md
│   ├── methodology.md
│   └── limitations.md
├── screenshots/
├── .env.example
├── .gitignore
├── CONTRIBUTING.md
├── LICENSE
├── README.md
├── requirements.txt
└── run.bat
```

## Dataset Description

`data/sample_network_flows.csv` contains **1,000 reproducible synthetic network-flow records** (750 `normal`, 250 `suspicious`) modeled on common flow-level attributes inspired by CIC-IDS2017 semantics:

- `duration_seconds`, `bytes_sent`, `bytes_received`, `packets`, `destination_port`, `failed_connections`, `unique_destinations`, `syn_packet_ratio`

Full feature definitions, provenance, and limitations are documented in [data/DATASET_CARD.md](data/DATASET_CARD.md).

## Methodology

1. **Leak-Free Split:** Stratified 80/20 train/test split (`800` train / `200` test, `random_state=42`) performed before fitting any imputation or scaling transformers.
2. **Pipelines:** Both models use `SimpleImputer(strategy="median")` + `StandardScaler()` fit strictly on `X_train`.
3. **Random Forest:** Supervised `RandomForestClassifier` trained on `X_train, y_train`.
4. **Isolation Forest:** Unsupervised `IsolationForest` trained on `X_train` only (without labels).
5. **Risk Categorisation:** Weighted combination (`70%` Random Forest probability + `30%` normalized Isolation Forest anomaly score) mapped to `Low`, `Medium`, or `High` severity with explicit rule-based indicators.

See [docs/methodology.md](docs/methodology.md) for mathematical and pipeline details.

## Model Evaluation

The metrics below were measured on the **held-out 20% synthetic test split (200 flows)** produced by `python models/train.py`:

| Model | Paradigm | Accuracy | Precision | Recall | F1-Score | ROC-AUC |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Random Forest** | Supervised | 99.00% | 98.00% | 98.00% | 98.00% | 0.9999 |
| **Isolation Forest** | Unsupervised | 85.00% | 69.23% | 72.00% | 70.59% | 0.9083 |

- **Random Forest Confusion Matrix (Test Split):** `TN = 149`, `FP = 1`, `FN = 1`, `TP = 49`
- **Top Features by Importance:** `failed_connections` (32.04%), `syn_packet_ratio` (22.42%), `bytes_received` (18.10%), `bytes_sent` (9.47%)

> **Note:** Synthetic test scores measure performance on the synthetic distribution only and must not be equated with real-world network validation.

## Installation Instructions (Windows)

### Prerequisites
- Python 3.11+
- Node.js 20+ and npm

### 1. Backend Setup

```powershell
cd AI-Network-Intrusion-Detection
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

### 2. Train the Machine Learning Models

```powershell
.\.venv\Scripts\python.exe models\train.py
```

This trains the Random Forest and Isolation Forest pipelines and saves artifacts to `models\artifacts\`.

### 3. Frontend Setup

```powershell
cd frontend
npm install
cd ..
```

## How to Run

### Option A: Using `run.bat` (Windows Helper)

Double-click `run.bat` or execute from the project root:

```powershell
.\run.bat
```

`run.bat` checks `.venv`, `frontend\node_modules`, and model artifacts (training if missing), then launches both FastAPI (`http://127.0.0.1:8000`) and Vite (`http://localhost:5173`) in separate windows so errors remain visible.

### Option B: Manual Startup (Two Terminals)

**Terminal 1 (Backend):**
```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 (Frontend):**
```powershell
cd frontend
npm run dev
```

Open `http://localhost:5173` in your browser. Interactive API docs are also available at `http://127.0.0.1:8000/docs`.

### Running Automated Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

## Screenshots

Store captured screenshots of the running dashboard in `screenshots/` (for example `overview.png`, `traffic.png`, `detection.png`, `alerts.png`, `performance.png`) and link them here:

- `screenshots/overview.png` — Security Overview KPIs & Traffic Distribution
- `screenshots/detection.png` — Single-Flow Threat Inspection & Risk Breakdown
- `screenshots/performance.png` — Model Comparison & Feature Importance

## Limitations

- Trained and evaluated on a synthetic dataset rather than live enterprise network captures.
- Analyses 8 aggregated flow features only (no deep packet inspection or encrypted payload analysis).
- Generates statistical indicators for human review, not confirmed incident verdicts.
- Strictly defensive: does not include packet capture, scanning, exploitation, or automated blocking.

Read [docs/limitations.md](docs/limitations.md) for full details.

## Future Enhancements

- Adapter module to map real public benchmark datasets (e.g., CIC-IDS2017 CSV subsets) directly into the training pipeline.
- Time-window aggregation and drift monitoring across uploaded flow batches.
- Exportable analyst triage reports (JSON / CSV).
- Multi-class traffic categorization when trained on labeled multi-attack benchmark datasets.

## Author

Academic Research Prototype — Developed as a clean, extensible Python + FastAPI + Scikit-learn + React cybersecurity analytics reference project.
