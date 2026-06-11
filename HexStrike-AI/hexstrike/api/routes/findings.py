"""Findings Management endpoints — CRUD with status workflow, tags, and assignment."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from hexstrike.core.database import get_db
from hexstrike.core.models import (
    AuditLog,
    Finding,
    FINDING_SEVERITIES,
    FINDING_STATUS_TRANSITIONS,
    FINDING_STATUSES,
    Workspace,
)

logger = logging.getLogger(__name__)
router = APIRouter()


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class FindingCreate(BaseModel):
    workspace_id: str
    title: str = Field(..., max_length=200)
    description: str | None = None
    severity: str = Field("INFO", description="INFO, LOW, MEDIUM, HIGH, CRITICAL")
    mitigation: str | None = None
    tags: list[str] | None = None
    assigned_to: str | None = None
    cvss_score: float | None = Field(None, ge=0.0, le=10.0)
    reproduction_steps: str | None = None
    impact: str | None = None
    remediation: str | None = None


class FindingUpdate(BaseModel):
    title: str | None = Field(None, max_length=200)
    description: str | None = None
    severity: str | None = None
    mitigation: str | None = None
    tags: list[str] | None = None
    assigned_to: str | None = None
    cvss_score: float | None = Field(None, ge=0.0, le=10.0)
    reproduction_steps: str | None = None
    impact: str | None = None
    remediation: str | None = None


class FindingStatusTransition(BaseModel):
    new_status: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _log_audit(db: Session, project_id: str | None, action: str, entity_id: str, details: dict | None = None) -> None:
    entry = AuditLog(
        project_id=project_id,
        action=action,
        actor="user",
        entity_type="finding",
        entity_id=entity_id,
        details=json.dumps(details) if details else None,
    )
    db.add(entry)


def _get_project_id_for_finding(db: Session, finding: Finding) -> str | None:
    ws = db.query(Workspace).filter(Workspace.id == finding.workspace_id).first()
    return ws.project_id if ws else None


# ---------------------------------------------------------------------------
# CRUD
# ---------------------------------------------------------------------------


@router.post("/findings")
def create_finding(payload: FindingCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Create a new security finding."""
    workspace = db.query(Workspace).filter(Workspace.id == payload.workspace_id).first()
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")

    if payload.severity and payload.severity.upper() not in FINDING_SEVERITIES:
        raise HTTPException(status_code=400, detail=f"Invalid severity. Must be one of: {FINDING_SEVERITIES}")

    finding = Finding(
        workspace_id=payload.workspace_id,
        title=payload.title,
        description=payload.description,
        severity=payload.severity.upper() if payload.severity else "INFO",
        status="DRAFT",
        mitigation=payload.mitigation,
        assigned_to=payload.assigned_to,
        cvss_score=payload.cvss_score,
        reproduction_steps=payload.reproduction_steps,
        impact=payload.impact,
        remediation=payload.remediation,
    )
    if payload.tags:
        finding.set_tags(payload.tags)

    db.add(finding)
    db.flush()
    _log_audit(db, workspace.project_id, "finding.created", finding.id, {"title": payload.title, "severity": finding.severity})
    db.commit()
    db.refresh(finding)
    return finding.to_dict()


@router.get("/findings")
def list_findings(
    workspace_id: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    assigned_to: str | None = None,
    tag: str | None = None,
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    """List findings with optional filters."""
    query = db.query(Finding)
    if workspace_id:
        query = query.filter(Finding.workspace_id == workspace_id)
    if severity:
        query = query.filter(Finding.severity == severity.upper())
    if status:
        query = query.filter(Finding.status == status.upper())
    if assigned_to:
        query = query.filter(Finding.assigned_to == assigned_to)

    findings = query.order_by(Finding.created_at.desc()).all()

    # Client-side tag filter (tags stored as JSON string)
    if tag:
        findings = [f for f in findings if tag.lower() in [t.lower() for t in f.get_tags()]]

    return [f.to_dict() for f in findings]


@router.get("/findings/{finding_id}")
def get_finding(finding_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Retrieve a single finding."""
    finding = db.query(Finding).filter(Finding.id == finding_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")
    return finding.to_dict()


@router.put("/findings/{finding_id}")
def update_finding(finding_id: str, payload: FindingUpdate, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Update an existing finding's fields."""
    finding = db.query(Finding).filter(Finding.id == finding_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")

    update_data = payload.model_dump(exclude_unset=True)

    if "severity" in update_data and update_data["severity"]:
        if update_data["severity"].upper() not in FINDING_SEVERITIES:
            raise HTTPException(status_code=400, detail=f"Invalid severity. Must be one of: {FINDING_SEVERITIES}")
        update_data["severity"] = update_data["severity"].upper()

    # Handle tags specially
    if "tags" in update_data:
        tags_val = update_data.pop("tags")
        if tags_val is not None:
            finding.set_tags(tags_val)

    for field, value in update_data.items():
        setattr(finding, field, value)

    finding.updated_at = datetime.utcnow()
    _log_audit(db, _get_project_id_for_finding(db, finding), "finding.updated", finding.id, update_data)
    db.commit()
    db.refresh(finding)
    return finding.to_dict()


@router.delete("/findings/{finding_id}")
def delete_finding(finding_id: str, db: Session = Depends(get_db)) -> dict[str, str]:
    """Delete a finding and its associated evidence."""
    finding = db.query(Finding).filter(Finding.id == finding_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")
    _log_audit(db, _get_project_id_for_finding(db, finding), "finding.deleted", finding.id, {"title": finding.title})
    db.delete(finding)
    db.commit()
    return {"status": "deleted", "id": finding_id}


# ---------------------------------------------------------------------------
# Status Workflow
# ---------------------------------------------------------------------------


@router.post("/findings/{finding_id}/transition")
def transition_finding_status(finding_id: str, payload: FindingStatusTransition, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Transition a finding's status through the defined workflow."""
    finding = db.query(Finding).filter(Finding.id == finding_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")

    new_status = payload.new_status.upper()
    if new_status not in FINDING_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {FINDING_STATUSES}")

    if not finding.can_transition_to(new_status):
        allowed = FINDING_STATUS_TRANSITIONS.get(finding.status, [])
        raise HTTPException(
            status_code=400,
            detail=f"Cannot transition from '{finding.status}' to '{new_status}'. Allowed transitions: {allowed}",
        )

    old_status = finding.status
    finding.status = new_status
    finding.updated_at = datetime.utcnow()
    _log_audit(
        db, _get_project_id_for_finding(db, finding), "finding.status_transition", finding.id,
        {"from": old_status, "to": new_status},
    )
    db.commit()
    db.refresh(finding)
    return finding.to_dict()


# ---------------------------------------------------------------------------
# Tag Management
# ---------------------------------------------------------------------------


@router.post("/findings/{finding_id}/tags")
def add_tags(finding_id: str, tags: list[str], db: Session = Depends(get_db)) -> dict[str, Any]:
    """Add tags to a finding (merges with existing)."""
    finding = db.query(Finding).filter(Finding.id == finding_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")

    existing = finding.get_tags()
    merged = list(set(existing + tags))
    finding.set_tags(merged)
    finding.updated_at = datetime.utcnow()
    _log_audit(db, _get_project_id_for_finding(db, finding), "finding.tags_added", finding.id, {"tags": tags})
    db.commit()
    db.refresh(finding)
    return finding.to_dict()


@router.delete("/findings/{finding_id}/tags/{tag}")
def remove_tag(finding_id: str, tag: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Remove a specific tag from a finding."""
    finding = db.query(Finding).filter(Finding.id == finding_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")

    current_tags = finding.get_tags()
    updated = [t for t in current_tags if t.lower() != tag.lower()]
    finding.set_tags(updated)
    finding.updated_at = datetime.utcnow()
    _log_audit(db, _get_project_id_for_finding(db, finding), "finding.tag_removed", finding.id, {"tag": tag})
    db.commit()
    db.refresh(finding)
    return finding.to_dict()


# ---------------------------------------------------------------------------
# Assignment
# ---------------------------------------------------------------------------


@router.post("/findings/{finding_id}/assign")
def assign_finding(finding_id: str, assigned_to: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Assign a finding to a user."""
    finding = db.query(Finding).filter(Finding.id == finding_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")

    finding.assigned_to = assigned_to
    finding.updated_at = datetime.utcnow()
    _log_audit(db, _get_project_id_for_finding(db, finding), "finding.assigned", finding.id, {"assigned_to": assigned_to})
    db.commit()
    db.refresh(finding)
    return finding.to_dict()
