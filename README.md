# Lender Matching Platform (FastAPI + Postgres + React/TS)

## Quickstart (Docker)
```bash
docker compose up --build
```

Frontend: http://localhost:5173

Backend: http://localhost:8000

API docs: http://localhost:8000/docs

## What this implements

- Normalized data model for applications (Business, Guarantor, BusinessCredit, Equipment, LoanRequest)
- Lender policy versions stored as JSONB (editable), with programs/tiers and rule checks
- Matching engine: eligibility, best program, per-rule explanations, fit score
- Underwriting runs: parallel evaluation across lenders + retry logic
- UI: application form, detail view, results, policy manager + JSON editor

## Local dev (without Docker)

### Backend:
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL="postgresql+psycopg2://postgres:postgres@localhost:5432/lender_match"
uvicorn app.main:app --reload --port 8000
```

### Frontend:
```bash
cd frontend
npm i
npm run dev -- --host 0.0.0.0 --port 5173
```

## API (high-level)

### Applications
- `POST /applications`
- `GET /applications`
- `GET /applications/{id}`
- `PUT /applications/{id}`

### Underwriting
- `POST /applications/{id}/underwrite`
- `GET /underwriting_runs/{run_id}`
- `GET /underwriting_runs/{run_id}/results`

### Lenders / Policies
- `GET /lenders`
- `GET /lenders/{lender_id}/policy_versions`
- `POST /lenders/{lender_id}/policy_versions`
- `PUT /policy_versions/{policy_version_id}`
- `POST /policy_versions/{policy_version_id}/activate`

## GitHub Pages Deployment

The frontend is configured for GitHub Pages deployment.

### Setup

1. **Enable GitHub Pages** in your repository settings:
   - Go to Settings > Pages
   - Source: Deploy from a branch
   - Branch: `gh-pages` (or use GitHub Actions)

2. **Configure Backend API URL** (if deploying backend separately):
   - Go to Settings > Secrets and variables > Actions
   - Add a secret named `VITE_API_BASE` with your backend API URL
   - Or update `frontend/src/api.ts` with your backend URL

3. **Deploy automatically**:
   - Push to `master` or `main` branch
   - GitHub Actions will build and deploy automatically
   - The site will be available at: `https://yourusername.github.io/lender-matching-platform/`

### Manual Build

To build for GitHub Pages locally:
```bash
cd frontend
GITHUB_PAGES=true npm run build
```

The built files will be in `frontend/dist/` and can be deployed to GitHub Pages.

### Note

- The frontend uses HashRouter for GitHub Pages compatibility
- Update `vite.config.ts` base path if your repository name differs
- Backend must be deployed separately (e.g., Heroku, Railway, Render)
