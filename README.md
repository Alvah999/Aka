# AKA OS
Монгол хэлтэй AI брэнд агентлагийн эхний хөгжүүлэлтийн хувилбар.

## Local development
Backend: cd backend; python -m venv .venv; activate the environment; pip install -r requirements.txt; uvicorn app:app --port 8000
Frontend: cd frontend; npm install; npm run dev
Set OPENAI_API_KEY, AKA_OWNER_TOKEN (random secret), AKA_MODEL in backend environment. Enter owner token in the UI. Start the separate worker with python worker.py.
This initial local prototype uses SQLite, not Supabase. Do not expose it publicly. No production MFA, RLS, external tools, financial enforcement or sandbox yet. Agents produce text artifacts only. No external actions are enabled. Jobs interrupted during execution are marked failed; manual resubmission is required. API calls incur charges. The worker pauses for explicit owner approval before each mission, and runs at most three model calls per mission with capped output. This is not a monetary spending guarantee.

## Safety update
Paid model execution is disabled. The draft worker is retained for development but cannot call the provider. AKA_EXECUTION_MODE=test is reserved for local state tests. See IMPLEMENTATION_PLAN.md. Do not deploy or use client data.
