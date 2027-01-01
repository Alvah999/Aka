# AKA OS local infrastructure
Copy .env.example to .env. Set a random owner token, PostgreSQL password and matching AKA_DATABASE_URL (postgresql://aka:PASSWORD@postgres:5432/aka; URL-encode password), and exact approved local model tag. Preload Ollama model volume on an isolated trusted host before launching the internal-network Compose stack. Run docker compose up --build. The API is published only on 127.0.0.1:8000. Run frontend npm ci and npm run dev separately. Exactly one worker only.
PostgreSQL is the Compose default; SQLite remains for legacy local tests. Redis wakes the worker; database polling recovers missed signals. To migrate existing SQLite, stop both workers and API, copy the SQLite file as backup, mount the copy read-only and run python import_sqlite.py /path/to/backup.db against an empty PostgreSQL target. The script prints row counts per table. Missions in progress become blocked and scheduled posts return as drafts, so nothing starts without a new approval. Gmail approvals are not copied because they expire after five minutes. Copy the media folder into /data/media as well. Restart. Do not expose publicly. Live CI has exercised PostgreSQL, Redis, and a smoke local model with synthetic approvals. CI also runs the SQLite import against PostgreSQL and starts the Compose stack. SVG export GET /api/missions/{id}/brief.svg requires owner authorization and a stored strategy draft. This is a formatted document, not a logo.

Python packages are pinned in backend/requirements.txt and backend/constraints.txt. Update both together and run the tests. Tests: `python -m unittest test_app test_personal test_schema_init test_import_sqlite test_upgrade` inside backend.

## Office
The home page `/` is a 3D office with all 33 agents at their desks. Labels show who is working, who has a draft ready and who waits for the owner. Click an employee to read the role and draft, give that agent a task, request changes or approve. "Жагсаалт" shows the same people as a plain list, which also opens by itself when the browser has no WebGL. Everything is drawn from `backend/static`, with no outside requests.

A task given to one agent runs that agent and then Сүлд's check. The owner still approves before anything starts.

`python browser_smoke.py` tests both screen sizes; pass `1340` or `390` to run one.

## GitHub Pages sample
GitHub Pages cannot run the server, so it shows a sample: the same pages with made-up data, no login, no AI and no outside requests. Build it with `python demo/build.py OUTPUT_FOLDER` and publish that folder as the `gh-pages` branch. Nothing typed there is saved after the tab closes.
