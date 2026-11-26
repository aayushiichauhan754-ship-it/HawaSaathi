# HawaSaathi Deployment Guide

HawaSaathi supports **single-container unified deployment** (recommended) as well as **split frontend + backend deployment**.

---

## Option 1: Single-Service Docker / Render Deployment (Recommended)

The root [Dockerfile](../Dockerfile) builds the React + Vite frontend (`frontend/dist/`) and serves it directly from FastAPI (`backend/app/main.py`) on `$PORT`, eliminating split-origin CORS issues.

### Deploy on Render (One-Click Blueprint)
1. Push this repository to GitHub.
2. In Render Dashboard, select **New → Blueprint** and connect `aayushiichauhan754-ship-it/HawaSaathi`.
3. Render automatically reads [render.yaml](../render.yaml).
4. Set environment variables in Render:
   - `GEMINI_API_KEY`: Your Google Gemini API key (optional; deterministic fallback runs if omitted).
   - `DATA_GOV_IN_API_KEY`: Optional CPCB `data.gov.in` API key.
5. Deploy! Health check verifies `/api/v1/health`.

### Run Locally via Docker
```bash
docker build -t hawasaathi .
docker run -p 8000:8000 -e GEMINI_API_KEY=your_key_here hawasaathi
```
Open `http://localhost:8000`.

---

## Option 2: Split Deployment (Vercel Frontend + Render/Railway Backend)

1. **Backend (Render / Railway / Cloud Run):**
   - Root directory: `backend`
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Environment variables: `GEMINI_API_KEY`, `CORS_ORIGINS=https://your-frontend.vercel.app`
2. **Frontend (Vercel):**
   - Root directory: `frontend`
   - Build command: `npm run build`
   - Output directory: `dist`
   - Environment variable: `VITE_API_BASE_URL=https://your-backend-url`
   - SPA routing is preconfigured via [frontend/vercel.json](../frontend/vercel.json).
