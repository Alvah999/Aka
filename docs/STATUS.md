# Status
Branch fix/review-hardening, 2027-01-01, based on main 1b09c30 with pull request 7 and the import tests and PostgreSQL CI idea from pull request 3.

Checked on Windows with Python 3.15: unit tests on SQLite, the browser test at desktop and phone width, the demo launcher, and the frontend build. Model replies in these checks are scripted.

Not checked on that computer, because Docker, PostgreSQL and Ollama are not installed there:
- PostgreSQL tests and import, and the Compose stack. CI has jobs for both; they run after a push.
- Real model speed and Mongolian writing quality. Use backend/benchmark.py.
- Real Gmail, YouTube, TikTok and bank accounts.

MFA, row-level security, worker leases, client isolation and production hosting remain incomplete. Do not use with real confidential client data or expose publicly. Single local worker only. Pull request 1 describes an older prototype and must not be merged.
