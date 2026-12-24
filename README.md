# PulmoCare AI — Full-Stack Healthcare Platform

A role-based healthcare web application (**Admin, Doctor, Patient**) built with **React + TypeScript + Tailwind CSS**, **Python FastAPI**, **MySQL / PostgreSQL**, **PyTorch ConvNeXtV2-Tiny & DenseNet121** chest X-ray screening, **Groq AI** health assistant, and a **sandbox-ready payment adapter**.

---

## Project Structure

- `database/schema.sql` — Normalized MySQL 8.0+ schema (15 tables, foreign keys, indexes, constraints).
- `database/seed.sql` — Sample development seed data.
- `backend/` — FastAPI application, `Dockerfile`, SQLAlchemy ORM, RBAC, ConvNeXtV2 & DenseNet121 inference, Groq service, payment adapter, and `pytest` suite.
- `frontend/` — React + TypeScript + Vite + Tailwind CSS responsive UI (`vercel.json` included for SPA routing).
- `render.yaml` — Render free-tier Docker deployment blueprint for the backend.
- `docs/API.md` — REST API reference.
- `.env.example` — Environment variable template (placeholders only).

---

## Local Setup & Run Instructions

### 1. Configure Environment Variables
```powershell
cd d:\Datasets\chest_xray_project\models\healthcare_platform
copy .env.example .env
```
Update `.env` with your MySQL credentials, `JWT_SECRET_KEY`, `XRAY_MODEL_PATH`, `DENSENET_MODEL_PATH`, and `GROQ_API_KEY`.

### 2. Initialize & Seed MySQL
```powershell
cd d:\Datasets\chest_xray_project\models\healthcare_platform\backend
& "C:\Program Files\Python311\python.exe" -m scripts.init_db
& "C:\Program Files\Python311\python.exe" -m scripts.seed_db
```

### 3. Run Backend & Frontend Locally
- **Backend:**
  ```powershell
  cd d:\Datasets\chest_xray_project\models\healthcare_platform
  .\start_backend.ps1
  ```
- **Frontend:**
  ```powershell
  cd d:\Datasets\chest_xray_project\models\healthcare_platform\frontend
  npm install
  npm run dev
  ```
Open `http://localhost:5173` (API docs at `http://127.0.0.1:8000/docs`).

---

## Cloud Deployment Guide (Free-Tier Stack)

Because the trained model weights (`best_convnextv2.pth` ~319 MB and `best_model_densenet` ~29 MB) exceed GitHub's 100 MB file limit, host the weights on **Hugging Face Hub** and deploy the app using:

1. **AI Model Weights (Hugging Face Hub — Free):**
   - Create a Hugging Face model repository (e.g. `<username>/pulmocare-xray-models`).
   - Upload `best_convnextv2.pth` and a zipped/saved `best_model_densenet.pth`.
   - Copy their direct download URLs (`https://huggingface.co/<username>/pulmocare-xray-models/resolve/main/best_convnextv2.pth`) into `XRAY_MODEL_URL` and `DENSENET_MODEL_URL`.
2. **Database (Neon PostgreSQL or Aiven MySQL — Free Tier):**
   - Create a free database and copy the connection string into `DATABASE_URL` (e.g. `postgresql+psycopg2://...` or `mysql+pymysql://...`).
   - Set `AUTO_CREATE_TABLES=true` on first boot, then run `python -m scripts.seed_db` (and `seed_doctors.py` / `seed_bulk_data.py` if desired).
3. **Backend (Render via `render.yaml` or Hugging Face Spaces Docker — Free Tier):**
   - Push this repository to GitHub (`.gitignore` excludes `.env`, `storage/`, and `.pth` files).
   - Connect the repo in Render (`render.yaml` uses `backend/Dockerfile`), set `DATABASE_URL`, `GROQ_API_KEY`, `XRAY_MODEL_URL`, `DENSENET_MODEL_URL`, `FRONTEND_URL`, and `BACKEND_CORS_ORIGINS`.
4. **Frontend (Vercel — Free Tier):**
   - Import `frontend/` in Vercel (`vercel.json` handles React Router rewrites).
   - Set `VITE_API_BASE_URL` to your deployed backend URL (e.g. `https://pulmocare-ai-backend.onrender.com`).

---

## Running Automated Tests
```powershell
cd d:\Datasets\chest_xray_project\models\healthcare_platform\backend
& "C:\Program Files\Python311\python.exe" -m pytest -v
```
