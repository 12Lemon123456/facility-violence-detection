# GitHub Upload Checklist

## Pre-Upload Verification

| Item | Status | Notes |
|------|--------|-------|
| README.md complete | ✅ | English, 11 sections, no academic terms |
| PROJECT_INFO.md | ✅ | Recruiter-friendly summary |
| DEMO.md | ✅ | Workflow, API examples, screenshots |
| requirements.txt | ✅ | App + ML dependencies |
| LICENSE (MIT) | ✅ | `LICENSE` at root |
| .gitignore | ✅ | Excludes weights, data, logs, secrets |
| .env.example | ✅ | Placeholders for all sensitive vars |
| Screenshots exist | ✅ | 7 PNG files in `screenshots/` |
| Architecture diagram | ⚠️ | Mermaid in README only — no PNG export yet |
| Sensitive info cleaned | ⚠️ | See table below |
| Ready to upload | ✅ | After placing model weights separately |

## Sensitive Files Review

| File | Finding | Action |
|------|---------|--------|
| `backend/config.py` | Default `SECRET_KEY` fallback | Override via `.env` in production |
| `backend/models_db.py` | Demo password hashes (`admin123`, `test123`) | Intentional for demo; documented in README |
| `frontend/src/views/LoginView.vue` | Demo credentials in UI hint (Chinese) | Acceptable for demo; consider English hint for overseas audience |
| `config/database.json` | MySQL placeholders only | ✅ Sanitized |
| `.env` | Not present | ✅ |

No real API keys, tokens, or production database credentials found.

## Recommended Screenshots to Add

- [ ] **Approvals page** — admin reviewing guard change requests
- [ ] **Audit log view** — compliance / traceability narrative
- [ ] **Stats / analytics** — ECharts detail view
- [ ] **Confusion matrix plot** — from `outputs/figures/confusion_matrix.png` (already in repo; add to README screenshots section)
- [ ] **Demo GIF** — 30–60 s: login → upload → alert → settings

## Recommended Architecture Diagrams

- [ ] Export Mermaid diagram from README to `docs/architecture.png`
- [ ] Sequence diagram: `upload → inference → alert → approval`
- [ ] Optional: model pipeline diagram (`32-frame window → ResNet18 → classifier`)

## Upload Steps

```bash
cd Github_Portfolio
git init
git add .
git status   # verify: no .env, *.pt, *.mp4, node_modules, *.db
git commit -m "Portfolio: facility violence detection platform"
git remote add origin https://github.com/<username>/facility-violence-detection.git
git push -u origin main
```

### Model Weights

`violence_cnnpool_best.pt` (~128 MB) is excluded. Use Git LFS or GitHub Releases:

```bash
git lfs install
git lfs track "*.pt"
git add .gitattributes
```

## Portfolio Build Summary

| Metric | Value |
|--------|-------|
| Total files copied | 134 |
| Total directories | 39 |
| Excluded thesis documents | 5 (.docx) |
| Excluded model weights | 2 (.pt) |
| Excluded database files | 1 (.db) |
| Excluded log files | 2 |
| Excluded video uploads | 14 (.mp4) |
| Excluded numpy arrays | 3 (.npy) |
| Excluded dataset files | not copied (`data/` entire tree) |
| Excluded node_modules | not copied (entire tree) |

**Verdict:** Suitable for public GitHub upload as a portfolio project.
