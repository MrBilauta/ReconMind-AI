"""Evidence Management endpoints — CRUD with file attachments, notes, and timeline."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from hexstrike.core.database import get_db
from hexstrike.core.models import AuditLog, Evidence, EVIDENCE_TYPES, Finding, Task

logger = logging.getLogger(__name__)
router = APIRouter()


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class EvidenceCreate(BaseModel):
    finding_id: str | None = None
    task_id: str | None = None
    name: str = Field(..., max_length=200)
    type: str = Field(..., description="log, file, screenshot, http_request, http_response, note, code_snippet, config")
    content: str | None = None
    file_path: str | None = None
    file_size: int | None = None
    mime_type: str | None = None
    notes: str | None = None
    captured_at: str | None = None  # ISO 8601 datetime string


class EvidenceUpdate(BaseModel):
    name: str | None = Field(None, max_length=200)
    notes: str | None = None
    content: str | None = None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _log_audit(db: Session, project_id: str | None, action: str, entity_id: str, details: dict | None = None) -> None:
    entry = AuditLog(
        project_id=project_id,
        action=action,
        actor="user",
        entity_type="evidence",
        entity_id=entity_id,
        details=json.dumps(details) if details else None,
    )
    db.add(entry)


def _resolve_project_id(db: Session, finding_id: str | None, task_id: str | None) -> str | None:
    """Resolve the project_id from a finding or task for audit logging."""
    if finding_id:
        finding = db.query(Finding).filter(Finding.id == finding_id).first()
        if finding and finding.workspace:
            return finding.workspace.project_id
    if task_id:
        task = db.query(Task).filter(Task.id == task_id).first()
        if task and task.workspace:
            return task.workspace.project_id
    return None


# ---------------------------------------------------------------------------
# CRUD
# ---------------------------------------------------------------------------


@router.post("/evidence")
def create_evidence(payload: EvidenceCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Create a new evidence entry linked to a finding or task."""
    if not payload.finding_id and not payload.task_id:
        raise HTTPException(status_code=400, detail="Either finding_id or task_id must be provided")

    if payload.finding_id:
        finding = db.query(Finding).filter(Finding.id == payload.finding_id).first()
        if not finding:
            raise HTTPException(status_code=404, detail="Finding not found")

    if payload.task_id:
        task = db.query(Task).filter(Task.id == payload.task_id).first()
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")

    if payload.type not in EVIDENCE_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid evidence type. Must be one of: {EVIDENCE_TYPES}")

    captured_dt = None
    if payload.captured_at:
        try:
            captured_dt = datetime.fromisoformat(payload.captured_at)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid captured_at format. Use ISO 8601.")

    evidence = Evidence(
        finding_id=payload.finding_id,
        task_id=payload.task_id,
        name=payload.name,
        type=payload.type,
        content=payload.content,
        file_path=payload.file_path,
        file_size=payload.file_size,
        mime_type=payload.mime_type,
        notes=payload.notes,
        captured_at=captured_dt,
    )
    db.add(evidence)
    db.flush()

    project_id = _resolve_project_id(db, payload.finding_id, payload.task_id)
    _log_audit(db, project_id, "evidence.created", evidence.id, {"name": payload.name, "type": payload.type})
    db.commit()
    db.refresh(evidence)
    return evidence.to_dict()


@router.get("/evidence")
def list_evidence(
    finding_id: str | None = None,
    task_id: str | None = None,
    evidence_type: str | None = None,
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    """List evidence entries with optional filters, ordered by timeline."""
    query = db.query(Evidence)
    if finding_id:
        query = query.filter(Evidence.finding_id == finding_id)
    if task_id:
        query = query.filter(Evidence.task_id == task_id)
    if evidence_type:
        query = query.filter(Evidence.type == evidence_type)

    # Order by captured_at first (timeline), then created_at
    entries = query.order_by(
        Evidence.captured_at.desc().nullslast(),
        Evidence.created_at.desc(),
    ).all()
    return [e.to_dict() for e in entries]


@router.get("/evidence/{evidence_id}")
def get_evidence(evidence_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Retrieve a single evidence entry."""
    evidence = db.query(Evidence).filter(Evidence.id == evidence_id).first()
    if not evidence:
        raise HTTPException(status_code=404, detail="Evidence not found")
    return evidence.to_dict()


@router.put("/evidence/{evidence_id}")
def update_evidence(evidence_id: str, payload: EvidenceUpdate, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Update an evidence entry's metadata or notes."""
    evidence = db.query(Evidence).filter(Evidence.id == evidence_id).first()
    if not evidence:
        raise HTTPException(status_code=404, detail="Evidence not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(evidence, field, value)

    project_id = _resolve_project_id(db, evidence.finding_id, evidence.task_id)
    _log_audit(db, project_id, "evidence.updated", evidence.id)
    db.commit()
    db.refresh(evidence)
    return evidence.to_dict()


@router.delete("/evidence/{evidence_id}")
def delete_evidence(evidence_id: str, db: Session = Depends(get_db)) -> dict[str, str]:
    """Delete an evidence entry."""
    evidence = db.query(Evidence).filter(Evidence.id == evidence_id).first()
    if not evidence:
        raise HTTPException(status_code=404, detail="Evidence not found")

    project_id = _resolve_project_id(db, evidence.finding_id, evidence.task_id)
    _log_audit(db, project_id, "evidence.deleted", evidence.id, {"name": evidence.name})
    db.delete(evidence)
    db.commit()
    return {"status": "deleted", "id": evidence_id}


# ---------------------------------------------------------------------------
# Timeline View
# ---------------------------------------------------------------------------


@router.get("/evidence/timeline/{finding_id}")
def get_evidence_timeline(finding_id: str, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """Get a chronological timeline of all evidence for a finding."""
    finding = db.query(Finding).filter(Finding.id == finding_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")

    entries = (
        db.query(Evidence)
        .filter(Evidence.finding_id == finding_id)
        .order_by(Evidence.captured_at.asc().nullslast(), Evidence.created_at.asc())
        .all()
    )

    timeline = []
    for e in entries:
        timeline.append({
            **e.to_dict(),
            "timeline_date": (e.captured_at or e.created_at).isoformat() if (e.captured_at or e.created_at) else None,
        })
    return timeline
