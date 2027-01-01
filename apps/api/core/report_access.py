"""Bind new report IDs to their owner across ephemeral server restarts."""
import hashlib
import re
import uuid

from fastapi import HTTPException
from apps.api.core.config import settings


def _owner_tag(nonce, owner):
    return hashlib.sha256(f"{nonce}:{owner}".encode()).hexdigest()[:32]


def new_report_id(user):
    nonce = uuid.uuid4().hex
    return f"rep_{nonce}_{_owner_tag(nonce, user['id'])}" if user else f"rep_{nonce}"


def check_report_access(report_id, user):
    # Only accept canonical IDs for protected files. Aliases must never bypass
    # owner checks. The tag is an ownership check, not an authentication token.
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,160}", report_id):
        raise HTTPException(status_code=404, detail="Invalid document ID.")
    match = re.fullmatch(r"rep_([a-f0-9]{32})_([a-f0-9]{32})", report_id)
    if match:
        if not user or _owner_tag(match[1], user["id"]) != match[2]:
            raise HTTPException(status_code=403, detail="Unauthorized document access.")
        return

    from apps.api.services.report_file_storage_service import report_file_storage_service
    meta = report_file_storage_service.get_report_metadata(report_id) or {}
    owner = meta.get("user_id") or meta.get("owner_id")
    if owner and (not user or str(user["id"]) != str(owner)):
        raise HTTPException(status_code=403, detail="Unauthorized document access.")
    if not owner and settings.environment not in {"development", "test"}:
        raise HTTPException(status_code=404, detail="No verified owner for this document. Generate a new draft.")

def check_template_access(template_id, user):
    if not user or not template_id or template_id in {
        "00000000-0000-0000-0000-000000000001", "master-college-template", "master", "master_template",
    }:
        return
    from apps.api.services.custom_template_service import custom_template_service
    from apps.api.routers.templates import _TEMPLATES_DB
    from apps.api.core.database import db_manager

    if not re.fullmatch(r"[A-Za-z0-9_-]{1,160}", template_id):
        raise HTTPException(status_code=400, detail="Invalid template ID.")
    record = custom_template_service.get_template(template_id) or _TEMPLATES_DB.get(template_id)
    if not record and db_manager.client:
        try:
            rows = db_manager.client.table("templates").select("*").eq("id", template_id).execute().data
            record = rows[0] if rows else None
        except Exception:
            raise HTTPException(status_code=503, detail="Could not check template ownership.")
    if not record:
        raise HTTPException(status_code=404, detail="Select an available template or upload it again.")
    owner = record.get("owner_id") or record.get("user_id")
    if not record.get("is_institution_preset") and str(owner) != str(user["id"]):
        raise HTTPException(status_code=403, detail="This template belongs to another workspace.")
