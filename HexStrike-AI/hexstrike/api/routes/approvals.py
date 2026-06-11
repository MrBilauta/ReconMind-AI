"""Human Approval Workflow endpoints — requests, approve/reject, and history."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from hexstrike.core.database import get_db
from hexstrike.core.models import ApprovalRequest, APPROVAL_STATUSES, AuditLog, Project

logger = logging.getLogger(__name__)
router = APIRouter()


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class ApprovalCreate(BaseModel):
    project_id: str
    requested_by: str
    action_type: str = Field(..., description="active_scan, fuzzing, enumeration, verification, data_export")
    action_description: str | None = None
    target_ref: str | None = None


class ApprovalReview(BaseModel):
    reviewed_by: str
    status: str = Field(..., description="APPROVED or REJECTED")
    review_notes: str | None = None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _log_audit(db: Session, project_id: str | None, action: str, entity_id: str, details: dict | None = None) -> None:
    entry = AuditLog(
        project_id=project_id,
        action=action,
        actor="user",
        entity_type="approval",
        entity_id=entity_id,
        details=json.dumps(details) if details else None,
    )
    db.add(entry)


# ---------------------------------------------------------------------------
# CRUD
# ---------------------------------------------------------------------------


@router.post("/approvals")
def create_approval_request(payload: ApprovalCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Submit a new approval request for a sensitive action."""
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    request = ApprovalRequest(
        project_id=payload.project_id,
        requested_by=payload.requested_by,
        action_type=payload.action_type,
        action_description=payload.action_description,
        target_ref=payload.target_ref,
        status="PENDING",
    )
    db.add(request)
    db.flush()
    _log_audit(db, payload.project_id, "approval.requested", request.id, {
        "action_type": payload.action_type,
        "requested_by": payload.requested_by,
    })
    db.commit()
    db.refresh(request)
    return request.to_dict()


@router.get("/approvals")
def list_approvals(
    project_id: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    """List approval requests with optional filters."""
    query = db.query(ApprovalRequest)
    if project_id:
        query = query.filter(ApprovalRequest.project_id == project_id)
    if status:
        query = query.filter(ApprovalRequest.status == status.upper())
    return [r.to_dict() for r in query.order_by(ApprovalRequest.created_at.desc()).all()]


@router.get("/approvals/{approval_id}")
def get_approval(approval_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Retrieve a single approval request."""
    request = db.query(ApprovalRequest).filter(ApprovalRequest.id == approval_id).first()
    if not request:
        raise HTTPException(status_code=404, detail="Approval request not found")
    return request.to_dict()


@router.post("/approvals/{approval_id}/review")
def review_approval(approval_id: str, payload: ApprovalReview, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Approve or reject an approval request."""
    request = db.query(ApprovalRequest).filter(ApprovalRequest.id == approval_id).first()
    if not request:
        raise HTTPException(status_code=404, detail="Approval request not found")

    if request.status != "PENDING":
        raise HTTPException(status_code=400, detail=f"Request already reviewed (status: {request.status})")

    new_status = payload.status.upper()
    if new_status not in ("APPROVED", "REJECTED"):
        raise HTTPException(status_code=400, detail="Status must be APPROVED or REJECTED")

    request.status = new_status
    request.reviewed_by = payload.reviewed_by
    request.review_notes = payload.review_notes
    request.reviewed_at = datetime.utcnow()

    _log_audit(db, request.project_id, f"approval.{new_status.lower()}", request.id, {
        "reviewed_by": payload.reviewed_by,
        "action_type": request.action_type,
    })
    db.commit()
    db.refresh(request)
    return request.to_dict()


# ---------------------------------------------------------------------------
# History & Stats
# ---------------------------------------------------------------------------


@router.get("/approvals/history/{project_id}")
def get_approval_history(project_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Get approval history and stats for a project."""
    requests = (
        db.query(ApprovalRequest)
        .filter(ApprovalRequest.project_id == project_id)
        .order_by(ApprovalRequest.created_at.desc())
        .all()
    )

    stats = {"total": len(requests), "pending": 0, "approved": 0, "rejected": 0}
    for r in requests:
        if r.status == "PENDING":
            stats["pending"] += 1
        elif r.status == "APPROVED":
            stats["approved"] += 1
        elif r.status == "REJECTED":
            stats["rejected"] += 1

    return {
        "project_id": project_id,
        "stats": stats,
        "requests": [r.to_dict() for r in requests],
    }
