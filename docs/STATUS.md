# Status
Main `adf0b32`, 2027-01-01. Pull request 7 is merged. The Compose API localhost publish and personal schema lock are on main. Pull requests 1, 2 and 3 remain open. Pull request 1 describes an older prototype and must not be merged. Pull request 3 is dirty against current main.

Checked in this workspace on Linux with Python 3.12:
- Backend unit tests on SQLite: 54 ran, 52 passed, 2 skipped without PostgreSQL.
- `python -m compileall` passed.
- Command-center browser test passed at desktop and phone width.
- Web app tests passed at 390 and 820.
- Finance app tests passed at 390 and 820 after isolating the service-worker update check.
- Publisher test passed at 390.
- Demo build passed.
- Frontend `npm run build` passed with 0 known vulnerabilities.

GitHub CI on `adf0b32` passed: backend, frontend, PostgreSQL and Compose. The command-center workflow on that commit failed in `finance/test_finance.py` at width 390, because the new-version check rewrote the shared site while the original finance page was still open. Live integration did not run on `adf0b32`; that workflow watches backend, Compose and its own file. The last live integration on main was `9b96f65` and passed.

Not re-checked here:
- Docker, PostgreSQL and Ollama are not installed in this workspace, so Compose and SQLite import were not run locally. CI on `adf0b32` already ran those jobs.
- Real model speed and Mongolian writing quality. Use backend/benchmark.py.
- Real Gmail, YouTube, TikTok, Buffer and bank accounts.

MFA, row-level security, worker leases, client isolation and production hosting remain incomplete. Do not use with real confidential client data or expose publicly. Single local worker only.
