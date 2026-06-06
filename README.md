# Autonomous Data Scientist

> An enterprise-grade, AI-powered end-to-end machine learning platform. Upload a CSV and watch 11 specialised LangGraph agents automatically clean data, explore it, engineer features, train and tune multiple models, explain predictions, and generate a professional report — all without writing a single line of ML code.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         User Browser                                 │
│                    Next.js 15 + TailwindCSS                         │
└───────────────────────────────┬─────────────────────────────────────┘
                                │ HTTP / WebSocket
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         Nginx Reverse Proxy                          │
└───────────────────────────────┬─────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     FastAPI Backend (Python 3.12)                    │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │                  LangGraph Pipeline                          │    │
│  │                                                              │    │
│  │  Planner → Cleaning → EDA → Feature Eng → Model Selection   │    │
│  │      → Training → HPO (Optuna) → Evaluation                 │    │
│  │          → Explainability (SHAP/LIME) → Report Gen          │    │
│  └─────────────────────────────────────────────────────────────┘    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐   │
│  │  Gemini API  │  │  Scikit-Learn│  │  XGBoost / LightGBM /    │   │
│  │  (Planner +  │  │  Pipelines   │  │  CatBoost / TF / PyTorch │   │
│  │  RAG Chat)   │  │              │  │                          │   │
│  └──────────────┘  └──────────────┘  └──────────────────────────┘   │
└─────────────────────────────┬───────────────────────────────────────┘
                              │
          ┌───────────────────┼───────────────────┐
          ▼                   ▼                   ▼
┌──────────────────┐ ┌───────────────┐ ┌──────────────────┐
│   PostgreSQL 16  │ │  Qdrant v1.12 │ │     Redis 7      │
│  (Primary store) │ │ (Vector store)│ │  (Cache / Queue) │
└──────────────────┘ └───────────────┘ └──────────────────┘
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend API** | Python 3.12, FastAPI, Uvicorn |
| **Agent Orchestration** | LangGraph, LangChain |
| **LLM** | Google Gemini 1.5 Pro (via `langchain-google-genai`) |
| **ML** | Scikit-Learn, XGBoost, LightGBM, CatBoost, TensorFlow, PyTorch |
| **Optimization** | Optuna |
| **Explainability** | SHAP, LIME |
| **Visualization** | Plotly, Matplotlib |
| **Database** | PostgreSQL 16 (async via SQLAlchemy 2 + asyncpg) |
| **Vector DB** | Qdrant 1.12 |
| **Cache** | Redis 7 |
| **Frontend** | Next.js 15, TypeScript, TailwindCSS |
| **State Management** | Zustand, TanStack Query |
| **Auth** | JWT (python-jose + passlib/bcrypt) |
| **Containerization** | Docker, Docker Compose |
| **CI/CD** | GitHub Actions |
| **Migrations** | Alembic |
| **Testing** | PyTest, pytest-asyncio, pytest-cov |

---

## LangGraph Agents

| # | Agent | Responsibilities |
|---|-------|-----------------|
| 1 | **Planner** | Analyse dataset metadata with Gemini, detect problem type (classification / regression / time series / clustering), identify target column and column types |
| 2 | **Data Cleaning** | Missing value detection & imputation (median/mode), duplicate removal, outlier treatment (1–99th percentile clipping), constant column removal, datetime parsing |
| 3 | **EDA** | Feature statistics, correlation heatmap, distribution histograms, box plots, target analysis, missing value chart, automated insights generation |
| 4 | **Feature Engineering** | OneHotEncoder (low cardinality), LabelEncoder (high cardinality), StandardScaler, datetime feature extraction, TF-IDF for text columns, sklearn `ColumnTransformer` pipeline serialisation |
| 5 | **Model Selection** | Select optimal candidate models based on problem type and dataset size/characteristics |
| 6 | **Training** | Train all candidates with 5-fold cross-validation in parallel, checkpoint models to disk |
| 7 | **HPO** | Optuna-powered hyperparameter search (25 trials) for all trained models |
| 8 | **Evaluation** | Compute test-set metrics (accuracy, F1, precision, recall, ROC-AUC for classification; MAE, RMSE, R² for regression), confusion matrices, model comparison dashboard |
| 9 | **Explainability** | SHAP TreeExplainer / KernelExplainer global importance + waterfall charts; LIME local explanations for 3 instances |
| 10 | **Report Generation** | HTML + Markdown executive reports with dataset overview, model comparison table, feature importance, and recommendations |
| 11 | **Conversational AI** | RAG over project context (Qdrant) + live pipeline state; Gemini-powered Q&A over results, model decisions, and dataset insights |

---

## Quick Start (Docker)

### Prerequisites
- Docker Desktop ≥ 4.x
- Google AI API key (get one at [aistudio.google.com](https://aistudio.google.com))

### 1. Clone & configure
```bash
git clone <your-repo-url> autonomous-data-scientist
cd autonomous-data-scientist
cp .env.example .env
```

Edit `.env` and set at minimum:
```env
SECRET_KEY=<generate with: python -c "import secrets; print(secrets.token_hex(32))">
POSTGRES_PASSWORD=<strong password>
GOOGLE_API_KEY=<your Gemini API key>
```

### 2. Launch all services
```bash
docker compose up --build -d
```

### 3. Run database migrations
```bash
docker compose run --rm migrate
```

### 4. Open the app
| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| API Docs | http://localhost:8000/api/docs |
| Qdrant UI | http://localhost:6333/dashboard |

---

## Local Development (without Docker)

### Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt

# Copy and configure env
cp ../.env.example .env

# Run migrations
alembic upgrade head

# Start dev server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend
```bash
cd frontend
npm install
cp ../.env.example .env.local
npm run dev
```

---

## Running Tests

```bash
cd backend
# Start PostgreSQL test database first (or use Docker)
pytest --cov=app --cov-report=term-missing -v

# Coverage report
open htmlcov/index.html
```

Minimum coverage target: **80%**.

---

## API Reference

Full OpenAPI documentation is available at `/api/docs` when the server is running.

### Key Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/auth/register` | Register a new user |
| `POST` | `/api/v1/auth/login` | Obtain JWT tokens |
| `GET` | `/api/v1/auth/me` | Current user info |
| `POST` | `/api/v1/projects` | Create a project |
| `GET` | `/api/v1/projects` | List all projects |
| `POST` | `/api/v1/projects/{id}/datasets` | Upload dataset (multipart) |
| `POST` | `/api/v1/projects/{id}/experiments` | Start pipeline |
| `GET` | `WS /api/v1/projects/{id}/experiments/{eid}/ws` | Live log stream |
| `GET` | `/api/v1/projects/{id}/models` | List trained models |
| `GET` | `/api/v1/projects/{id}/reports` | List reports |
| `POST` | `/api/v1/projects/{id}/chat/sessions/{sid}/messages` | Chat with AI |

---

## Project Structure

```
autonomous-data-scientist/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI app + lifespan
│   │   ├── api/
│   │   │   ├── deps.py              # JWT auth dependency
│   │   │   └── routes/              # auth, projects, datasets, experiments, models, reports, chat
│   │   ├── agents/
│   │   │   ├── state.py             # Shared PipelineState TypedDict
│   │   │   ├── workflow.py          # LangGraph StateGraph orchestration
│   │   │   ├── planner/             # Gemini-powered problem detection
│   │   │   ├── data_cleaning/       # Missing values, outliers, duplicates
│   │   │   ├── eda/                 # Stats, correlations, Plotly charts
│   │   │   ├── feature_engineering/ # OHE, scaling, datetime, TF-IDF
│   │   │   ├── model_selection/     # Candidate model selection logic
│   │   │   ├── training/            # Cross-validated multi-model training
│   │   │   ├── hyperparameter/      # Optuna HPO
│   │   │   ├── evaluation/          # Test metrics + comparison charts
│   │   │   ├── explainability/      # SHAP + LIME
│   │   │   ├── report_generation/   # HTML + Markdown reports
│   │   │   └── conversational/      # RAG Q&A agent
│   │   ├── core/                    # Config, security, logging
│   │   ├── db/                      # SQLAlchemy session + base
│   │   ├── models/                  # ORM models (User, Project, Dataset, Experiment, MLModel, Report, Chat)
│   │   └── schemas/                 # Pydantic schemas
│   ├── alembic/                     # DB migrations
│   ├── tests/                       # Unit + integration tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── (auth)/login/        # Login page
│   │   │   └── (dashboard)/         # Protected dashboard pages
│   │   │       ├── dashboard/       # Projects overview
│   │   │       ├── upload/          # Dataset upload + project creation
│   │   │       ├── eda/[id]/        # EDA results
│   │   │       ├── training/[id]/   # Live pipeline monitor + WebSocket logs
│   │   │       ├── models/[id]/     # Model comparison cards
│   │   │       ├── explainability/[id]/ # SHAP + LIME visualizations
│   │   │       ├── reports/[id]/    # Report viewer + download
│   │   │       └── chat/[id]/       # RAG conversational AI
│   │   ├── components/layout/       # Sidebar, Header
│   │   ├── lib/api.ts               # Axios API client
│   │   ├── store/authStore.ts       # Zustand auth state
│   │   └── types/index.ts           # TypeScript interfaces
│   ├── Dockerfile
│   └── package.json
├── nginx/nginx.conf                  # Reverse proxy config
├── docker-compose.yml
├── .env.example
└── .github/workflows/
    ├── ci.yml                        # Lint + test on all PRs
    └── deploy.yml                    # Build, push, deploy on main
```

---

## Environment Variables

See [.env.example](.env.example) for a complete list of all configuration options.

### Required
| Variable | Description |
|----------|-------------|
| `SECRET_KEY` | JWT signing secret (min 32 chars) |
| `POSTGRES_PASSWORD` | PostgreSQL password |
| `GOOGLE_API_KEY` | Google Gemini API key |

---

## Deployment (AWS)

The GitHub Actions [deploy workflow](.github/workflows/deploy.yml) builds Docker images, pushes them to GHCR, and updates AWS ECS services. Configure these repository secrets:

| Secret | Description |
|--------|-------------|
| `AWS_ACCESS_KEY_ID` | AWS IAM access key |
| `AWS_SECRET_ACCESS_KEY` | AWS IAM secret |
| `AWS_REGION` | e.g., `us-east-1` |
| `ECS_CLUSTER` | ECS cluster name |
| `ECS_BACKEND_SERVICE` | Backend ECS service name |
| `ECS_FRONTEND_SERVICE` | Frontend ECS service name |

---

## Contributing

1. Fork the repo
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Make changes and add tests
4. Ensure `pytest` passes with ≥80% coverage
5. Submit a pull request

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

Built with LangGraph · FastAPI · Next.js · Google Gemini · Optuna · SHAP
