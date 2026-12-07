# BioResist-AI — Deployment Guide

## 1. Prerequisites

- **Local Development:** Python `>=3.11`, Node.js `>=20` + npm, frozen experiment artifacts under `artifacts/runs/ecoli_tet_aro0000051_20261207/` + `data/processed/tetracycline_feature_matrix.parquet`.
- **Containerized Deployment (optional):** Docker Engine `>=24` with Docker Compose v2.

---

## 2. Environment Variables

### Backend (`backend/.env.example`)
| Variable | Default | Description |
|---|---|---|
| `APP_ENV` | `development` | `development`, `staging`, `production`, or `test` |
| `HOST` | `127.0.0.1` | Bind interface (`0.0.0.0` inside Docker) |
| `PORT` | `8000` | Listening TCP port (`1..65535`) |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated or JSON array of allowed origins |
| `ARTIFACTS_DIR` | `artifacts` | Path to experiment artifacts root |
| `BIORESIST_ARTIFACTS_DIR` | *(optional)* | Backward-compatible override taking precedence over `ARTIFACTS_DIR` |
| `DATA_DIR` | `data` | Path containing `processed/tetracycline_feature_matrix.parquet` |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |

### Frontend (`frontend/.env.example`)
| Variable | Default | Description |
|---|---|---|
| `VITE_API_BASE_URL` | `""` (empty) | Leave empty when using Vite `/api` proxy (dev) or Nginx `/api` proxy (Docker). Set to `https://api.yourdomain.com` when hosting static assets on a separate origin. |

---

## 3. Local Development Setup

```powershell
# 1. Environment templates
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env

# 2. Backend dependencies & server (run from repo root)
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload

# 3. Frontend dependencies & dev server (separate terminal)
cd frontend
npm install
npm run dev
```

*(To install offline ML pipeline + test tools, install root `requirements.txt` instead of `backend/requirements.txt`.)*

---

## 4. Backend Deployment

Run FastAPI behind Uvicorn (or Gunicorn + UvicornWorker on Linux):
```bash
PYTHONPATH=/app uvicorn app.main:app --host 0.0.0.0 --port 8000
```
Or build using `backend/Dockerfile`:
```bash
docker build -t bioresist-backend ./backend
docker run -d -p 8000:8000 \
  -v $(pwd)/artifacts:/app/artifacts:ro \
  -v $(pwd)/data/processed:/app/data/processed:ro \
  -e CORS_ORIGINS=https://your-frontend-domain \
  bioresist-backend
```

---

## 5. Frontend Deployment

### Docker / Nginx (Included)
`frontend/Dockerfile` compiles `npm run build` (`dist/`) and serves it via `frontend/nginx.conf` with:
- SPA client routing fallback (`try_files $uri $uri/ /index.html`).
- Reverse proxy `/api/` -> `http://backend:8000/api/`.

### Full Stack via Docker Compose
```bash
docker compose up --build -d
# Frontend: http://localhost:8080
# Backend health: http://localhost:8000/api/ready
```

### External Static Host (Vercel / Netlify / Cloudflare Pages)
Build with `VITE_API_BASE_URL=https://api.your-domain.com npm run build` inside `frontend/`, publish `frontend/dist/`, configure SPA rewrite `/* -> /index.html`, and add `https://your-static-domain` to backend `CORS_ORIGINS`.

---

## 6. Database Setup

**Not applicable.** BioResist-AI uses read-only frozen Parquet/JSON artifacts loaded directly into memory once per run pointer, with zero database servers or schema migrations required.

---

## 7. Persistent Data & Artifact Storage

Required deployment runtime files (~9.4 MB total, bundled inside `backend/Dockerfile` and tracked via Git LFS):
- `artifacts/latest.json`
- `artifacts/runs/ecoli_tet_aro0000051_20261207/{run_metadata.json,metrics.json,calibration.json,predictions.parquet,shap_values.parquet}`
- `models/{logistic_regression.joblib,random_forest.joblib}`
- `data/processed/tetracycline_feature_matrix.parquet` (provides isolate `feature_value`s for SHAP driver reports)

Binary model and artifact files (`models/*.joblib`, `artifacts/**/*.parquet`) are tracked via **Git LFS** (`.gitattributes`). When deploying from a clean Git clone, ensure `git lfs pull` runs before building `backend/Dockerfile` so real binaries (not LFS pointer files) are present. Large raw/external datasets (`data/raw/*.parquet`, `data/external/**/*.tsv`) stay out of Git and are reproducible via `scripts/`.

### Recommended Cloud Deployment Stack (Verified Configs Included)

- **Backend (`render.yaml`):** Deploy on **Render** (`runtime: docker`, `dockerfilePath: ./backend/Dockerfile`, `dockerContext: .`, `healthCheckPath: /api/ready`). All required artifacts and `.joblib` models (~9.4 MB) are baked into the container image, eliminating mandatory paid persistent disks on free/starter tiers (note free tier cold-starts after inactivity).
- **Frontend (`frontend/vercel.json`):** Deploy on **Vercel** (`Root Directory: frontend`, `Build Command: npm run build`, `Output Directory: dist`, `VITE_API_BASE_URL=https://your-render-api.onrender.com`, SPA fallback rewrites included). Update Render `CORS_ORIGINS` to match the live Vercel URL.

---

## 8. Health & Readiness Checks

- Liveness: `GET /api/health` → `200 OK`
- Readiness: `GET /api/ready` → `200 OK` (`{"ready": true, ...}`) when `latest.json` and all 5 artifact files deserialize cleanly, or `503 Service Unavailable` with diagnostic `checks` flags.

---

## 9. Common Deployment Errors

| Symptom | Root Cause | Fix |
|---|---|---|
| `/api/health` returns `artifacts_ready: false` / `/api/ready` returns `503` | `ARTIFACTS_DIR` volume missing `latest.json` or one of the 5 run files | Mount `./artifacts:/app/artifacts:ro` and verify `latest.json` `latest_run_id` matches `runs/<id>/`. |
| Sample SHAP drivers show `feature_value: null` | Missing `data/processed/tetracycline_feature_matrix.parquet` | Mount `./data/processed:/app/data/processed:ro` and verify `DATA_DIR`. |
| Browser console CORS blocked | Frontend origin missing from `CORS_ORIGINS` | Set `CORS_ORIGINS` to exact frontend scheme + host + port. |
| Uvicorn fails with `No module named 'app'` | Launched from repo root without `--app-dir backend` or `PYTHONPATH` | Add `--app-dir backend` or set `PYTHONPATH=backend`. |

---

## 10. Production Verification Checklist

After starting production services:
1. `curl -f http://localhost:8000/api/ready` returns `"ready": true` and `active_run_id`.
2. `curl -f "http://localhost:8000/api/runs/latest/predictions?search=tet(A)&limit=2"` returns `total_matching: 2261`.
3. Opening the frontend `/` loads `Overview` (`10,092` dataset size, `98.21%` RF Balanced Accuracy) with zero browser console or 4xx/5xx network errors.
