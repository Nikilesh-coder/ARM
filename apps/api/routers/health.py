"""
ReportForge AI - Health Router
Provides detailed subsystem readiness status.
"""

import os
from fastapi import APIRouter
from datetime import datetime, timezone
from apps.api.core.config import settings
from apps.api.core.database import db_manager
from apps.api.services.storage import get_storage_provider
from apps.api.services.ai import get_ai_provider

router = APIRouter(prefix="/health", tags=["Health"])

# Temporary release verification. No HTTP trigger, test inputs or credentials
# are exposed. Only the two isolated live checks run, never the database suite.
_checks = {}


def start_release_checks():
    import subprocess
    import sys
    import threading
    from pathlib import Path

    if (not os.getenv("RENDER_GIT_COMMIT") or settings.environment != "production" or _checks
            or datetime.now(timezone.utc) >= datetime(2027, 1, 2, 18, 30, tzinfo=timezone.utc)):
        return
    _checks.update(stage7="running", stage8="running")

    def verify():
        try:
            run = subprocess.run(
                [sys.executable, "-m", "unittest", "discover", "-v", "-s", "tests", "-p", "test_live_gemini.py"],
                cwd=Path(__file__).resolve().parents[3], capture_output=True, text=True, timeout=155,
                env={"ENVIRONMENT": "test", "PYTHONUTF8": "1", "PATH": os.environ.get("PATH", ""),
                     "ARM_TEST_GEMINI_API_KEY": settings.ai.gemini_api_key or "",
                     "DEFAULT_AI_MODEL": settings.ai.default_model},
            )
            for stage in ("stage7", "stage8"):
                log = run.stderr.partition("test_" + stage + "_")[2].split(" ... ", 1)
                status = log[1].splitlines()[0].split()[0] if len(log) == 2 else ""
                _checks[stage] = status if status in {"ok", "FAIL", "ERROR", "skipped"} else "unavailable"
            _checks["success"] = run.returncode == 0 and run.stderr.rstrip().endswith("OK") and "Ran 2 tests" in run.stderr
        except Exception:
            _checks.update(stage7="unavailable", stage8="unavailable", success=False)

    threading.Thread(target=verify, daemon=True).start()


@router.get("")
def detailed_health_check():
    ai = get_ai_provider()
    storage = get_storage_provider()
    db = db_manager.check_health()

    return {
        "status": "healthy",
        "service": "reportforge-api",
        "revision": os.getenv("RENDER_GIT_COMMIT", "local")[:12],
        "guided_drafts": True,
        "release_checks": _checks,
        "environment": settings.environment,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "subsystems": {
            "database": db,
            "storage": {
                "provider": storage.__class__.__name__,
                "configured": True
            },
            "ai": {
                "provider": ai.__class__.__name__,
                "configured": ai.is_configured() and ai.__class__.__name__ != "MockAIProvider"
            }
        }
    }
