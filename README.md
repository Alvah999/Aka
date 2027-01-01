# AKA OS local infrastructure
Copy .env.example to .env. Set a random owner token, PostgreSQL password and matching AKA_DATABASE_URL (postgresql://aka:PASSWORD@postgres:5432/aka; URL-encode password), and exact approved local model tag. Preload Ollama model volume on an isolated trusted host before launching the internal-network Compose stack. Run docker compose up --build. The API is published only on 127.0.0.1:8000. Run frontend npm ci and npm run dev separately. Exactly one worker only.
PostgreSQL is the Compose default; SQLite remains for legacy local tests. Redis wakes the worker; database polling recovers missed signals. To migrate existing SQLite, stop both workers and API, copy the SQLite file as backup, mount the copy read-only and run python import_sqlite.py /path/to/backup.db against an empty PostgreSQL target. The script prints row counts per table. Missions in progress become blocked and scheduled posts return as drafts, so nothing starts without a new approval. Gmail approvals are not copied because they expire after five minutes. Copy the media folder into /data/media as well. Restart. Do not expose publicly. Live CI has exercised PostgreSQL, Redis, and a smoke local model with synthetic approvals. CI also runs the SQLite import against PostgreSQL and starts the Compose stack. SVG export GET /api/missions/{id}/brief.svg requires owner authorization and a stored strategy draft. This is a formatted document, not a logo.

Python packages are pinned in backend/requirements.txt and backend/constraints.txt. Update both together and run the tests. Tests: `python -m unittest test_app test_personal test_schema_init test_import_sqlite test_upgrade` inside backend.

## Free web app (phone and iPad, computer off)
`python web/make.py OUTPUT_FOLDER` builds one page from the same screens, to be published as a private page on claude.ai with the capabilities `db`, `user`, `sample` and `downloads`. There is no server: `web/server.js` keeps missions, drafts, typed money and the content plan in the owner's private storage there, and the agents ask Claude within the limits of the owner's own Claude plan. Typed money is never sent to Claude.

The agents work while the page is open on any device, one step at a time and on one device at a time. When it is closed or the phone locks, the work waits and continues at the next opening. Gmail, direct posting, MP4 creation and bank statements exist only in the computer version. "Нөөц" saves a copy of everything.

`python web/test_web.py 390` tests it with a stand-in for claude.ai, without an account or AI.

## Finance app on its own (Vercel)
`python finance/make.py OUTPUT_FOLDER` builds the finance page as a separate app without Claude or AI. It works offline and installs on the home screen. Savings count as an outcome; the switch above the summary takes them out of every number, chart and row.

Devices stay the same through "Холбох": the first device chooses a passcode (10 or more characters) and the others type it. The book is encrypted in the browser with that passcode and kept in private Vercel Blob storage, so the server cannot read it. Changes made offline are joined later. A forgotten passcode cannot be recovered, but each device keeps its own copy, and "Нөөц" and "Сэргээх" save and load a file.

Setup once, in the linked output folder: `npx vercel blob create-store aka-finance-book --access private --environment production --yes`.

Deploy: `npx vercel deploy OUTPUT_FOLDER --prod`. Test: `python finance/test_finance.py 390`.

## Command to post (Vercel + Buffer)
In the web app the owner types one line. Хүсэл, Уянга, Сүлд and Марал write, check and package one post, and "Нийтлэх" opens it in the publisher (`social/`), which makes the picture or a short silent video and sends it to Buffer now, later or as a draft. Nothing is sent before the owner presses the button there.

Setup: in the Vercel project add the secrets `BUFFER_API_KEY` (Buffer, Settings, API) and `AKA_PASSCODE` (at least 12 characters, your own choice), then redeploy. Never put either in this repository. Deploy the `social` folder with `npx vercel deploy social --prod`. Test with a pretend Buffer: `python social/test_social.py 390`.

## Office
The home page `/` is a 3D office with all 33 agents at their desks. Labels show who is working, who has a draft ready and who waits for the owner. Click an employee to read the role and draft, give that agent a task, request changes or approve. "Жагсаалт" shows the same people as a plain list, which also opens by itself when the browser has no WebGL. Everything is drawn from `backend/static`, with no outside requests.

A task given to one agent runs that agent and then Сүлд's check. The owner still approves before anything starts.

`python browser_smoke.py` tests both screen sizes; pass `1340` or `390` to run one.

## GitHub Pages sample
GitHub Pages cannot run the server, so it shows a sample: the same pages with made-up data, no login, no AI and no outside requests. Build it with `python demo/build.py OUTPUT_FOLDER` and publish that folder as the `gh-pages` branch. Nothing typed there is saved after the tab closes.
