# AKA OS command center

Start the existing local Compose stack with one worker and an approved, preloaded Ollama model as described in README.md. Rebuild both API and worker together. Visit http://127.0.0.1:8000/ and enter AKA_OWNER_TOKEN. The command center runs directly from FastAPI. The separate Vite client remains available for the original workflow.

For a single-machine trial with SQLite and local Ollama, install backend/requirements.txt, set AKA_OWNER_TOKEN to a private random value, AKA_EXECUTION_MODE to local and AKA_LOCAL_MODEL to the exact installed tag. Run uvicorn app:app and python worker.py in separate terminals inside backend with the same settings. Keep the API on loopback.

Choose Шинэ даалгавар. Write a brief in Mongolian or English. Auto selection uses the first matching keyword group in teams.py, defaulting to brand. Select a specific team to override it before submission. Review the team and start work. For a different team, submit another brief and leave the first unapproved.

One local model writes sequential text drafts under 33 possible roles. After Сондор, review the creative direction and approve to continue. Business proposals skip the creative step. Сүлд provides the last draft for your review. Finalization records acceptance. No external publishing, email, image, video or code execution occurs.

The page checks for updates every three seconds while visible. A queued job needs a running worker. Stop pauses the queue and discards in-flight output when it returns. Resume requires fresh approval. Retrying preserves drafts and the 24-attempt ceiling. Each change you request adds four attempts. Legacy missions retain the original brand team. Keep a database backup before upgrading.

Run the unit tests listed in README.md inside backend. Browser tests use Playwright Chromium with a synthetic provider and temporary database. Screenshots contain test data only.

## Windows trial

Extract the archive. Install Python 3.12 with the Windows py launcher. Open Start.cmd and allow pip to install FastAPI and Uvicorn in a local virtual environment. Choose D for a simulated walkthrough, or L for real drafts using an already running Ollama installation with a local model. Paste the temporary owner token printed in the console into the login screen. Keep the console open. Press Ctrl+C to stop. The launcher uses port 8000 and keeps separate demo and real SQLite files in ~/.aka-command. Run only one launcher at a time. The launcher does not use the Compose database.

## Phase 2 — delegated missions

On a new mission, choose **Тэмүүлэн ажлыг хуваарилна** and review the eligible team. Team selection is still manual or keyword-based. After approval, Aka uses the configured local Ollama model to choose one to three specialists and assign each a task. Creative teams always pass through Сондор and the existing human checkpoint. Сүлд reviews last, followed by owner finalization. Fixed workflows are still the default.

The dashboard shows assignments, addressed messages and shared notes. These persist alongside each completed draft. Agents receive their own inbox, earlier notes and draft excerpts for the same mission. Messages are sequential. A note is model-generated context, not a verified fact. There is no cross-mission recall, external communication or tool access. The local model must support structured JSON responses. Invalid assignments or a missing model block work. Retry after fixing the cause. The in-app demo uses scripted replies.

For local model tags ending in :0.5b, the coordinator selects at most two specialists. Compact drafts and notes help the smaller model complete structured responses within its generation limit.

## Quality and speed

**Full or quick.** Full runs every specialist in the team. Quick runs four or five steps: the coordinator, the key specialists and Сүлд. Creative teams keep the Сондор checkpoint in both.

**Request changes.** At the creative checkpoint or final review, open a draft, choose **Засвар хүсэх** and say what to change. That agent writes a new version. At final review Сүлд then checks again. Earlier versions stay available for download. A delegated plan itself cannot be changed; submit a new mission.

**Audit corrections.** In full mode, the first Сүлд audit can send up to two drafts back once, then audits again. This adds up to three model calls. Quick mode skips it.

**Cut-off drafts.** When the model reaches its length limit, Aka asks it to continue once. A draft that is still cut off is marked **Дутуу ноорог**.

**Shorter handoffs.** Agents receive your full brief and a digest of each earlier draft, with prompts kept to about 8,000 characters. Full drafts stay stored. Digests can miss details, so check the final drafts yourself.

**Choosing a model.** Install two or three local models in Ollama, then run `python benchmark.py MODEL MODEL` inside backend. It uses a temporary database and writes benchmark-results.md with times, completeness and every draft. Judge the Mongolian writing yourself. Ollama cloud models are never offered or used.
