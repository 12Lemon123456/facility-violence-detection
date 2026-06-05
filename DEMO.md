# Demo Guide

## 1. Login

| Role | Username | Password |
|------|----------|----------|
| Admin | `admin` | `admin123` |
| Guard | `test` | `test123` |

Captcha: `123456`

## 2. Main Workflow

### Guard

1. Open **Dashboard** — view system KPIs
2. Go to **Monitor** — upload a surveillance video (mp4/avi/mov/mkv)
3. Click **Analyze** — backend runs sliding-window inference
4. Check **Alerts** — review detections with probabilities and snapshots
5. Submit **change requests** for alert edits (pending admin approval)

### Admin

1. **Settings** — tune threshold `T` and consecutive hits `K`
2. **Approvals** — approve or reject guard requests
3. **Permissions** — manage users and roles
4. **Audit** — review action logs

## 3. Core Functions

| Function | View | API |
|----------|------|-----|
| Video analysis | Monitor | `POST /api/analyze` |
| Alert list | Alerts | `GET /api/alerts` |
| Threshold config | Settings | `PUT /api/config` |
| Approval workflow | Approvals | `POST /api/approvals/...` |
| Model status | Monitor | `GET /api/model/status` |

## 4. Example Results

```json
{
  "alerts": [
    {
      "time": "2026-05-21T10:00:00",
      "frame_idx": 320,
      "prob": 0.91,
      "snapshot_path": "uploads/demo_alert/snap_320.jpg"
    }
  ],
  "stats": {
    "total_frames": 900,
    "alert_count": 1,
    "max_prob": 0.91,
    "model_loaded": true
  }
}
```

Evaluation metrics (`outputs/exp03_train_baseline/test_metrics.json`):

- Accuracy: 74.8%
- Precision: 82.8%
- Recall: 64.0%
- F1: 72.2%

## 5. Screenshot List

| # | Description | Path |
|---|-------------|------|
| 00 | Project structure | `screenshots/00-project-structure.png` |
| 01 | Login page | `screenshots/01-login.png` |
| 02 | Dashboard | `screenshots/02-dashboard.png` |
| 03 | Video analysis | `screenshots/03-video-analysis.png` |
| 04 | Alert records | `screenshots/04-alerts.png` |
| 05 | Model status | `screenshots/05-model-status.png` |
| 06 | Admin settings | `screenshots/06-settings.png` |
