# Facility Violence Detection & Monitoring Platform

## 1. Project Overview

A full-stack **AI application** for detecting violent behavior in offline surveillance-style videos within a secured facility workflow. Security staff upload video clips, a PyTorch classifier scores sliding 32-frame windows, and the system generates alerts with frame snapshots when violence is detected. Administrators manage records, tune detection sensitivity, review audit logs, and approve guard-submitted change requests.

This repository is a **portfolio edition** — focused on demonstrating Python backend, ML inference integration, and a Vue 3 dashboard for overseas job applications.

## 2. Key Features

- RESTful Flask API with Bearer-token authentication and CORS
- Offline video upload & analysis (mp4, avi, mov, mkv)
- Sliding-window violence detection (ResNet18 CNN, 32-frame windows, stride 16)
- Consecutive-hit alert state machine to reduce false positives
- Alert management with frame snapshots and prisoner linkage
- Role-based access control (admin vs guard)
- Change-request approval workflow
- Dashboard and analytics (ECharts)
- Model training & evaluation pipeline

## 3. Tech Stack

| Layer | Technologies |
|-------|--------------|
| **Backend** | Python 3, Flask, Flask-CORS, Waitress, SQLite |
| **Frontend** | Vue 3, TypeScript, Vite, Pinia, Element Plus, ECharts |
| **AI / ML** | PyTorch, torchvision, OpenCV, NumPy, scikit-learn |
| **Tooling** | Bash scripts, auto port allocation |

## 4. System Architecture

```mermaid
flowchart LR
    User[Browser] --> Frontend[Vue 3 Frontend]
    Frontend -->|/api proxy| API[Flask API]
    API --> DB[(SQLite)]
    API --> Inference[Inference Service]
    Inference --> Model[PyTorch CNN]
    Inference --> OpenCV[OpenCV Video Reader]
    Inference --> Snapshots[Alert Snapshots]
    Training[Training Scripts] --> Dataset[Video Manifests]
    Training --> Model
    Training --> Metrics[Evaluation Reports]
```

**Runtime flow:** upload video → decode 32-frame windows (stride 16) → model outputs violence probability → consecutive hits above threshold `T` reach count `K` → alert + snapshot persisted → displayed in UI.

## 5. Project Structure

```text
Github_Portfolio/
├── README.md / LICENSE / requirements.txt
├── PROJECT_INFO.md / DEMO.md / GITHUB_UPLOAD_CHECKLIST.md
├── .env.example / .gitignore
├── backend/              # Flask API, inference, SQLite layer
├── frontend/             # Vue 3 dashboard (source)
├── models/               # Training config (weights downloaded separately)
├── config/               # database.json, runtime_port.json
├── database/             # init.sql schema
├── src/                  # ML training & inference source
├── scripts/              # Deploy + training utilities
├── outputs/              # Evaluation metrics & reports
├── docs/                 # Documentation
├── screenshots/          # UI captures
├── launcher.py           # Process supervisor
└── install.sh / start.sh / dev.sh / stop.sh
```

## 6. My Contributions

- Designed SQLite schema for users, alerts, prisoners, audit logs, and change requests
- Built Flask REST API: auth, video analysis, CRUD, admin approval endpoints
- Implemented inference service with sliding-window decoding and consecutive-hit alerting
- Developed Vue 3 dashboard with role-gated routes and approval workflows
- Trained ResNet18-based `SimpleVideoCNN` on the Real Life Violence Situations Dataset
- Added threshold/consecutive tuning, audit logging, and cross-platform launch scripts

## 7. Results

**Dataset:** [Real Life Violence Situations Dataset](https://www.kaggle.com/datasets/mohamedmustafa/real-life-violence-situations-dataset) (Kaggle)

**Model:** `SimpleVideoCNN` — ResNet18 per-frame features + temporal average pooling

| Metric | Value |
|--------|-------|
| Accuracy | 74.8% |
| Precision | 82.8% |
| Recall | 64.0% |
| F1 | 72.2% |

Held-out test set: 294 clips. Full reports in `outputs/exp03_train_baseline/test_metrics.json` and `outputs/reports/`.

CPU latency: ~551 ms per 32-frame window (`outputs/exp05_latency/latency_summary.json`).

## 8. Screenshots

| View | Screenshot |
|------|-------------|
| Project structure | ![Project structure](screenshots/00-project-structure.png) |
| Login | ![Login](screenshots/01-login.png) |
| Dashboard | ![Dashboard](screenshots/02-dashboard.png) |
| Video analysis | ![Video analysis](screenshots/03-video-analysis.png) |
| Alerts | ![Alerts](screenshots/04-alerts.png) |
| Model status | ![Model status](screenshots/05-model-status.png) |
| Settings | ![Settings](screenshots/06-settings.png) |

## 9. How to Run

### Prerequisites

- Python 3.10+
- Node.js LTS + npm
- Model checkpoint: place `violence_cnnpool_best.pt` in `models/` (see `models/README.md`)

### Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
./install.sh
./start.sh
```

Open the URL printed at startup (commonly `http://127.0.0.1:5173`).

**Demo accounts:** `admin` / `admin123` · `test` / `test123` (captcha: `123456`)

### Development mode

```bash
./dev.sh      # hot-reload frontend
./stop.sh     # stop services
```

### Model evaluation

```bash
python src/train/test_evaluate.py
```

## 10. Future Improvements

- Docker Compose for reproducible deployment
- bcrypt/argon2 password hashing and refresh-token rotation
- API integration tests and frontend component tests
- GPU batching and async job queue for large videos
- Git LFS or Release assets for model weights
- CI/CD pipeline for lint, type-check, and build

## 11. License

[MIT License](LICENSE)
