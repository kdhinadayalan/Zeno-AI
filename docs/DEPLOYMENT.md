# ZENO AI — Deployment Instructions

## 1. Local Development (Zero-Cost / Windows 10 / 8 GB RAM)

### Backend (FastAPI + SQLite Dev Mode)
```powershell
cd e:\zeno\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy ..\.env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
- Uses `sqlite:///./zeno_dev.db` and `AI_PROVIDER=offline` out of the box.
- To enable free-tier Google AI Studio Gemini or Groq: edit `backend/.env` and set `AI_PROVIDER=gemini` + `GEMINI_API_KEY=...` (or `AI_PROVIDER=groq` + `GROQ_API_KEY=...`).

### Web App (React + Vite)
```powershell
cd e:\zeno\web-app
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api` requests to `http://127.0.0.1:8000`.

### Android App (Kotlin + Jetpack Compose)
1. Open `e:\zeno\android-app` in Android Studio, or build from CLI:
   ```powershell
   cd e:\zeno\android-app
   .\gradlew.bat assembleDebug
   ```
2. Install `app/build/outputs/apk/debug/app-debug.apk` on an Android Emulator or physical device.
3. On the Android Emulator, default backend URL `http://10.0.2.2:8000/api` connects directly to your Windows host FastAPI server. On a physical phone on the same Wi-Fi, tap **Configure Backend URL** on the login screen and enter `http://<YOUR_PC_LAN_IP>:8000/api`.

---

## 2. Docker Compose Deployment (PostgreSQL + pgvector)

```powershell
cd e:\zeno
docker compose up --build -d
```
Services started:
- `zeno-postgres`: `pgvector/pgvector:pg16` on port `5432`
- `zeno-backend`: FastAPI on port `8000`
- `zeno-web`: Nginx serving Vite production bundle on port `5173`

To run Alembic migrations against PostgreSQL:
```powershell
docker compose exec backend alembic upgrade head
```

---

## 3. Production Hardening Checklist
1. Set a strong random 32+ character `SECRET_KEY` in environment variables.
2. Terminate TLS (HTTPS) via Nginx, Caddy, or a cloud load balancer (Render/Railway/Fly.io).
3. Restrict `CORS_ORIGINS` to your exact web domain.
4. Keep `AI_PROVIDER` API keys exclusively in backend environment variables — never in frontend `.env` or Android `BuildConfig`.
