# ARM · Academic Report Assistant

ARM helps college students prepare editable Word reports. Students supply the project facts and remain responsible for verification, attribution and academic integrity.

## Two drafting paths

- **Guided Report** starts with a title and a problem statement. Supply the approach, tools, observations and references in the form. The API asks Gemini for narrative sections and inserts the student's results and bibliography directly into the Word file. A missing provider produces a labeled starter outline. The preview uses the same section text as the document.
- **College template** accepts a selected DOCX. ARM maps fields, attempts in-place replacement and reports warnings. Check all figures, names, layout and leftover example text in Word. The bundled historical college sample is project-specific. Use Guided Report for a neutral layout.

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

The GitHub workflow builds the web app and runs the following focused tests without service secrets. For local offline runs, keep development credentials out of the root .env file.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_guided_release.py tests/test_ai_report_agent.py tests/test_report_editing_workflow.py tests/test_health.py tests/test_custom_college_template_upload.py tests/test_docx_package_preservation.py tests/test_docx_four_stages_preservation.py
Set-Location apps/web
npm run build
```

The broader historical tests include database checks, provider integrations, hard-coded template IDs, local files and earlier PDF workflows. They require separate fixtures and are outside the offline checks.

## Code map

- `apps/web` contains the Next.js site, Supabase browser session and authenticated workspace.
- `apps/api/routers/reports.py` serves guided drafting, template generation, editing and downloads.
- `apps/api/services/guided_draft.py` assembles new DOCX drafts. `ai_report_agent.py` handles model requests, field constraints and fallback disclosure.
- `apps/api/services/replacement_engine_service.py` and `packages/replacement_engine` handle template-based replacement.
- `supabase/migrations` holds the historical database definitions. The guided release requires no new tables.
