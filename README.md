# ARM · Academic Report Assistant

ARM helps college students prepare editable Word reports. Students supply the project facts and remain responsible for verification, attribution and academic integrity.

## Two drafting paths

- **Guided Report** starts with a title and a problem statement. Supply the approach, tools, observations and references in the form. The API asks Gemini for narrative sections and inserts the student's results and bibliography directly into the Word file. A missing provider produces a labeled starter outline. The preview uses the same section text as the document.
- **College template** accepts a selected DOCX. ARM maps fields, attempts in-place replacement and reports warnings. Check all figures, names, layout and leftover example text in Word. When there is no installed master, ARM generates a neutral Word preset from the canonical fields.

The student workspace is free. Departments can request a one-time setup quote on `/pricing`. [Deployment and quote handling](DEPLOYMENT.md) describes how an operator retrieves requests. No charges, paid entitlements or outbound mail are automated.

## Local setup

Run the API from the repository root. Install Python 3.11+ and Node 22. Configure local environment files from the examples, keeping secrets out of Git. Supabase authentication is required for the browser workspace. Use a separate development project for integration tests.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt pytest
.\.venv\Scripts\python.exe -m uvicorn apps.api.main:app --reload --port 8000
```

In a second terminal run the web application with `NEXT_PUBLIC_API_URL=http://127.0.0.1:8000` and the development Supabase public settings.

```powershell
Set-Location apps/web
npm ci
npm run dev
```

Open http://localhost:3000. The API has a liveness check at `/health` and deployment information at `/api/v1/health`.

## Release checks

GitHub Actions builds the web app and runs the complete Python suite. Start an isolated PostgreSQL service to run the same checks locally. Tests create a database on this container, apply all migrations, check row-level policies and drop only that database on exit. Never use a shared database for tests.

```powershell
docker run --rm -d --name arm-tests -p 127.0.0.1:55437:5432 -e POSTGRES_PASSWORD=arm_test_only -e POSTGRES_DB=arm_test postgres:16-alpine
docker exec arm-tests pg_isready -U postgres -d arm_test
.\.venv\Scripts\python.exe -m pytest tests -q -rs --tb=short
docker stop arm-tests
Set-Location apps/web
npm run build
```

Tests use temporary storage, generated college documents and isolated image and authentication providers. The two live Gemini checks require the opt-in variable `ARM_TEST_GEMINI_API_KEY`. Public uploads and downloads are DOCX only. The suite also exercises internal PDF conversion. Desktop rendering for the optional visual audit requires `ARM_RENDER_VISUAL_PDF=true` with Word or LibreOffice installed.

## Real model smoke test

Run `python scripts/verify_live_draft.py` from the repository root with Ollama serving a local `gemma3:4b` model. It submits a synthetic project to the FastAPI application, verifies the model, checks the ten preview sections against the downloaded Word file and saves `scratch_live_draft.docx`. It fails if ARM returns a starter outline. To use local inference for the report agent set `ARM_DRAFT_PROVIDER=ollama` and optionally `ARM_OLLAMA_MODEL` and `AI_TIMEOUT_SECONDS`. Other AI features continue using their configured services.

For the hosted Gemini check, supply a short-lived test account bearer token through `ARM_LIVE_TOKEN` in a private environment. The script will create one synthetic report on ARM's production API and verify the downloaded output. Keep tokens out of logs, chat and version control.

## Code map

- `apps/web` contains the Next.js site, Supabase browser session and authenticated workspace.
- `apps/api/routers/reports.py` serves guided drafting, template generation, editing and downloads.
- `apps/api/services/guided_draft.py` assembles new DOCX drafts. `ai_report_agent.py` handles model requests, field constraints and fallback disclosure.
- `apps/api/services/replacement_engine_service.py` and `packages/replacement_engine` handle template-based replacement.
- `supabase/migrations` holds the historical database definitions. The guided release requires no new tables.
