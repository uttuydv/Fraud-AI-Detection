# 🛡️ FraudGuard AI — Production-Ready Fraud Detection System

An end-to-end, production-style AI platform for real-time fraud detection across
banking, fintech, and UPI transaction monitoring. It combines classical ML
(Random Forest, XGBoost) and deep learning (Keras ANN) with a full-stack
real-time dashboard.

## Highlights

- **Three ML models** trained and benchmarked side-by-side: Random Forest,
  XGBoost, and a Keras Artificial Neural Network.
- **Low-latency REST + WebSocket API** built with FastAPI.
- **Real-time monitoring dashboard** built with React + Recharts.
- **Risk scoring** (LOW / MEDIUM / HIGH / CRITICAL) with AI-generated
  explanations of *why* a transaction was flagged.
- **Behavioural anomaly features**: velocity, distance from home, device
  fingerprint, IP risk score, new-merchant flag, geo-location based risk.
- **Live transaction simulation** to demo the system end-to-end.
- **Secure authentication** via JWT, password hashing with bcrypt.
- **Model performance comparison dashboard** with radar and bar charts.
- **Deployable** to Render / Railway (backend) and Vercel / Netlify (frontend).

## Architecture

```
                    ┌─────────────────────┐
                    │   React Dashboard   │
                    │ (Vercel / Netlify)  │
                    └──────────┬──────────┘
                               │ REST + WebSocket
                               ▼
                    ┌─────────────────────┐
                    │   FastAPI Backend   │
                    │   (Render/Railway)  │
                    │  ┌───────────────┐  │
                    │  │   ML Service  │  │
                    │  │  RF • XGB •ANN│  │
                    │  └───────────────┘  │
                    └──────────┬──────────┘
                               ▼
                       SQLite / Postgres
```

## Tech stack

- **Backend**: Python 3.11, FastAPI, Uvicorn, SQLAlchemy (async), JWT, bcrypt
- **ML**: NumPy, Pandas, scikit-learn, XGBoost, TensorFlow / Keras, joblib
- **Visualisation training**: Matplotlib, Seaborn
- **Frontend**: React 18, Vite, React Router, Axios, Recharts
- **Auth**: OAuth2 password flow with JWT bearer tokens
- **Deployment**: Docker, Render, Railway, Vercel, Netlify

## Quickstart

### 1. Train the models

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd ml && python train.py            # writes models/ and data/transactions.csv
cd ..
```

You'll see per-model accuracy, precision, recall, F1, and ROC-AUC summarised
in the terminal and saved to `models/metrics.json`.

### 2. Run the backend

```bash
python run.py        # http://localhost:8000  (docs at /docs)
```

### 3. Run the frontend

```bash
cd ../frontend
npm install
cp .env.example .env
npm run dev          # http://localhost:5173
```

### 4. Try it out

1. Open the dashboard and **Create an account**.
2. Click **Simulate 10 txns** to populate the live feed.
3. Use the **Predict** page to score a custom transaction and read the AI
   explanation.
4. Open **Model Metrics** to compare RF vs XGBoost vs Neural Network.

## API reference (summary)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/auth/register` | POST | Create user, returns JWT |
| `/api/auth/login` | POST | Authenticate, returns JWT |
| `/api/auth/me` | GET | Current user |
| `/api/predict` | POST | Score a transaction (choose `model`) |
| `/api/predict/metrics` | GET | Saved test-set metrics for each model |
| `/api/transactions` | GET | List transactions, filter by risk/fraud |
| `/api/alerts` | GET | List fraud alerts |
| `/api/alerts/{id}/acknowledge` | POST | Mark alert as resolved |
| `/api/stats` | GET | Aggregate KPIs |
| `/api/analytics/trends?days=14` | GET | Time-series and breakdowns |
| `/api/simulate/{count}` | POST | Generate scored sample transactions |
| `/ws/live` | WS | Live stream of new transactions |

## Deployment

- **Backend → Render**: push to GitHub and create a Web Service from
  `backend/render.yaml`.
- **Backend → Railway**: deploy with `backend/railway.json` (uses Dockerfile).
- **Frontend → Vercel**: import `frontend/`, set `VITE_API_URL` and
  `VITE_WS_URL` env vars; rewrites are in `vercel.json`.
- **Frontend → Netlify**: same env vars; `netlify.toml` handles SPA fallback.
- **Docker (full backend stack)**: `docker compose up --build`.

## Project layout

```
.
├── backend/
│   ├── app/
│   │   ├── main.py              FastAPI entry + WebSocket
│   │   ├── ml_service.py        Model loader & inference + explanations
│   │   ├── security.py          JWT auth
│   │   ├── database.py / models.py / schemas.py
│   │   └── routers/             auth / predictions / transactions
│   ├── ml/
│   │   ├── data_generator.py    Synthetic transaction dataset
│   │   ├── preprocess.py        Feature engineering pipeline
│   │   └── train.py             Trains RF, XGBoost, ANN
│   ├── tests/test_api.py
│   ├── requirements.txt / Dockerfile / render.yaml / railway.json
│   └── run.py
├── frontend/
│   ├── src/
│   │   ├── pages/               Dashboard, Predict, Alerts, Analytics, Models
│   │   ├── components/          Layout, StatCard, RiskBadge
│   │   ├── services/            api, ws, auth context
│   │   └── styles/global.css
│   ├── package.json / vite.config.js / vercel.json / netlify.toml
│   └── index.html
└── docker-compose.yml
```

## Security notes

- Replace the default `SECRET_KEY` in production (set it as an env var).
- Use a managed Postgres in production (swap `DATABASE_URL`).
- The simulator/predictions endpoint require a valid JWT.
- Inputs are validated by Pydantic schemas; SQL access is fully parameterised.

## Roadmap ideas

- SHAP-based explanations (replace heuristic factor ranking)
- Online learning / incremental retraining
- Notifications via Slack / Email / SMS
- Plug into payment-gateway sandbox (Stripe / Razorpay / PayU)
- Multi-tenant org support

---

Built as an industry-level fintech AI project suitable for portfolios,
internship applications, and full-stack/ML interviews.
