````markdown
# Multimodal RAG App (local dev + tests)

This repository is a scaffolded full-stack multimodal RAG application (Flask backend + React frontend) including a dummy hierarchical knowledge base for local testing.

Summary of the current state
- Backend: Flask app + modular services (LLM, vector, ingestion) with safe runtime fallbacks for optional SDKs.
- Frontend: React app (Create React App) with SignIn/SignUp/Profile/Chat pages, streaming-friendly `ChatWindow`, and file upload UI.
- Tests: Backend pytest suite (11 tests) and frontend Jest suite (4 tests). Frontend includes `setupTests.js` that polyfills streaming primitives for Jest.

Important notes about optional dependencies
- The code supports optional runtime integrations (Azure OpenAI SDK, ChromaDB, PDF/DOCX parsers). These are dynamically imported at runtime and have in-memory or stub fallbacks so the app and tests run without the heavy SDKs.

Quick setup (Windows PowerShell)

1) Backend (Python)

```powershell
cd "C:\Users\Kumar Reddy\Desktop\Copilot\multimodal-rag-app\backend"
# Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install Python dependencies
pip install -r requirements.txt

# Copy and edit environment file
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Edit .env to set AZURE_OPENAI_* (optional), MONGO_URI (optional), CHROMA settings (optional)

# Run backend (development)
python run.py

# Run backend tests (pytest)
# pytest -q
```

Notes:
- If you plan to use Azure OpenAI or ChromaDB, set environment variables described in `backend/README.md` or the `.env.example` before running the server. The code will attempt to import the SDKs at runtime and fall back if they're not present.

2) Frontend (Node.js + npm)

```powershell
cd "C:\Users\Kumar Reddy\Desktop\Copilot\multimodal-rag-app\frontend"
npm install

# Run unit tests once (CI mode)
npm test -- --watchAll=false

# Start the dev server
npm start

# Cypress (E2E) — open GUI
npm run cypress:open
# or run headless
npm run cypress:run
```

Testing notes and recent fixes
- Frontend tests require a few polyfills for Node/Jest (these are in `src/setupTests.js`): `web-streams-polyfill` ponyfill and TextEncoder/TextDecoder polyfills. These are installed as dev deps and loaded automatically by CRA's test setup.
- The `ChatWindow` component was updated to support both streaming (via ReadableStream.getReader()) and a non-streaming fallback (`res.text()`); the test suite was adjusted to mock both behaviors.
- A minor runtime/test issue with the `marked` package (markdown renderer) was fixed by importing the named export: `import { marked } from 'marked'` (this prevents a runtime error under the installed version of `marked`).

Environment variables (examples)
- AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_KEY, AZURE_OPENAI_CHAT_DEPLOYMENT, AZURE_OPENAI_EMBED_DEPLOYMENT — optional for Azure integration.
- MONGO_URI — optional MongoDB connection URI (if omitted, an in-memory/mock store is used for tests).
- CHROMA_* — optional ChromaDB config if using Chroma.

Security & production notes
- Current auth in the scaffold supports JWT + httpOnly cookie; for production hardening consider CSRF protection, secure cookie flags, session expiration policies, logging and rate-limiting adjustments.
- Do not enable production credentials or keys in the repo. Use a secrets manager or environment variables.

Commands summary (copyable PowerShell snippets)

```powershell
# Backend
cd backend; python -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt; python run.py

# Frontend
cd frontend; npm install; npm start

# Run tests
cd backend; .\.venv\Scripts\Activate.ps1; pytest -q
cd frontend; npm test -- --watchAll=false

# Cypress (after starting frontend and backend)
cd frontend; npm run cypress:run
```

Files of interest
- `backend/` — Flask app, services, routes, tests
- `frontend/` — React app, components, tests, `src/setupTests.js` polyfill
- `knowledge_base/` — dummy hierarchical knowledge base used for ingestion testing

Status (as of last run)
- Backend: dependencies installed and pytest passed (11 tests).
- Frontend: npm install completed and Jest tests passed (4 tests). Polyfills and test mocks were added to support streaming tests.

Next recommended steps
- If you want me to, I can:
  - Run the Cypress E2E tests here (I will start both the frontend dev server and backend server and run the suite).
  - Tidy remaining npm audit issues and propose package upgrades.
  - Add a brief `backend/README.md` or expand it with env var descriptions and example `.env` entries.

If you'd like me to run Cypress E2E here, tell me and I will start the dev servers and run the tests; otherwise run the commands above on your machine.

````# Multimodal RAG App (Scaffold)

This repository contains a scaffold for a full-stack multimodal RAG application using:

- Backend: Flask, LangChain, Azure OpenAI, ChromaDB, MongoDB
- Frontend: React

What's included:

- Basic project structure for frontend and backend
- Dummy hierarchical knowledge base in `knowledge_base/`
- Environment example files and test skeletons

Quick start (Windows PowerShell)

1. Backend

```powershell
cd \"C:\Users\Kumar Reddy\Desktop\Copilot\multimodal-rag-app\backend\";
python -m venv .venv; 
.\.venv\Scripts\Activate.ps1;
pip install -r requirements.txt
copy .env.example .env
# Fill .env with your Azure, MongoDB, and Chroma settings
python run.py
```

2. Frontend

```powershell
cd \"C:\Users\Kumar Reddy\Desktop\Copilot\multimodal-rag-app\frontend\";
npm install
npm start
```

Running tests

- Backend tests use `pytest`. Install backend requirements first (see above). Some tests are placeholders and expect services like MongoDB to be available or mocked.
- Frontend tests use `react-scripts test`.

Notes and next steps

- Current repository is a scaffold: many endpoints and services are stubs used as starting points.
- Next implementation steps: integrate Azure OpenAI via LangChain, wire ChromaDB for vector storage, implement file ingestion (txt, md, docx, pdf, csv, xlsx, images, video), secure authentication (JWT or HTTP-only cookies), streaming response handling, and complete unit/integration tests.
- Guardrails to implement: input validation, file scanning, prompt-injection protection, output filtering, rate-limiting, and logging/monitoring.
If you want, I can now implement the auth flow (signup/signin), or wire a sample Azure OpenAI chat endpoint and an ingestion pipeline for text/pdf/docx files.

Local testing (what I added):

- Backend tests (pytest) — run from `backend` after installing requirements.
- Frontend unit tests — `npm test` from `frontend` (jest + react-scripts). The repo includes `jest-fetch-mock` setup and unit tests for SignIn, SignUp, Profile, and ChatWindow.
- Cypress E2E smoke test — located in `frontend/cypress/e2e/smoke.cy.js`. Run with `npm run cypress:open` or `npm run cypress:run` after installing frontend dependencies and starting dev servers.

Deployment: postponed per owner request. Do not deploy until you instruct me to proceed.

## Completed features (what's implemented)

- Cookie-based auth: `signup` and `signin` set an httpOnly `access_token` cookie; `signout` clears it. Frontend retains a localStorage token fallback for convenience.
- Profile & settings UI: frontend `Profile` page supports updating `display_id`, `first_name`, `last_name`, a `streaming` toggle, and an optional `api_key` field; saved via `PUT /api/auth/me`.
- Upload & ingestion endpoint: file upload UI posts to `/api/ingest/upload` and triggers ingestion (server-side parsing + vector store ingestion; vector store falls back to in-memory if ChromaDB is not installed).
- LLM & vector fallbacks: optional heavy deps (azure sdk, chromadb, pymongo, docx, pdfplumber, pandas) are imported at runtime with safe fallbacks to stubs/in-memory stores so tests run without those packages.
- Timezone-aware datetimes: replaced `datetime.utcnow()` with `datetime.now(timezone.utc)` across JWT utils and models.
- Frontend unit tests: Jest tests for `SignIn`, `SignUp`, `Profile`, and `ChatWindow` with `jest-fetch-mock` setup.
- Cypress E2E scaffold: smoke test in `frontend/cypress/e2e/smoke.cy.js` with fixture for upload; uses `cypress-file-upload` for file attachment.
- CI workflow: GitHub Actions workflow at `.github/workflows/ci.yml` runs backend pytest, frontend unit tests, and Cypress (best-effort).

If you want, I can now run the frontend unit tests and Cypress locally (requires Node). Otherwise you can run them with the commands in "Local testing" above.
