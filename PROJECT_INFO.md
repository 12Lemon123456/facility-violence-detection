# Project Info

## Project Name

**Facility Violence Detection & Monitoring Platform**

## Project Type

Full-stack **AI application** — offline video violence detection, alert management, and role-based admin workflows. Portfolio / demo edition for job applications.

## Tech Stack

- **Backend:** Python, Flask, Waitress, SQLite
- **Frontend:** Vue 3, TypeScript, Vite, Element Plus, ECharts
- **AI / ML:** PyTorch, torchvision, OpenCV, scikit-learn
- **DevOps:** Bash launch scripts, auto port binding

## Dataset

- **Source:** [Real Life Violence Situations Dataset](https://www.kaggle.com/datasets/mohamedmustafa/real-life-violence-situations-dataset)
- **Splits:** ~1,365 train / 292 val / 294 test (70/15/15)
- **Note:** Raw videos are not bundled. Download from Kaggle for training.

## Architecture

```text
Vue 3 UI → Flask REST API → Inference Service → PyTorch Model
                ↓
            SQLite DB (users, alerts, audit, approvals)
```

Sliding-window inference: 32 frames, stride 16, threshold `T`, consecutive hits `K`.

## My Contributions

- End-to-end system design: schema, API, inference, UI, training pipeline
- PyTorch video classifier training and evaluation
- Role-based workflow with audit logs and admin approval gates
- Cross-platform deployment scripts

## Key Features

- Video upload & offline analysis
- Violence detection with snapshot evidence
- Configurable threshold and consecutive-hit alerting
- Admin/guard RBAC with change-request workflow
- Dashboard analytics and model status monitoring

## Results

| Metric | Value |
|--------|-------|
| Accuracy | 74.8% |
| Precision | 82.8% |
| Recall | 64.0% |
| F1 | 72.2% |

Confusion matrix and threshold sweeps: `outputs/reports/`

## Suitable Job Roles

- Python Developer
- Backend Developer
- AI Application Developer
- Computer Vision Engineer
- Machine Learning Engineer
- Full-Stack Developer (ML-focused)
