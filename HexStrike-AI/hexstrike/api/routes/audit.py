"""Audit Log endpoints — read-only access to the immutable audit trail."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from hexstrike.core.database import get_db
from hexstrike.core.models import AuditLog

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/audit-logs")
def list_audit_logs(
    project_id: str | None = None,
    entity_type: str | None = None,
    entity_id: str | None = None,
    actor: str | None = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """List audit log entries with pagination and optional filters."""
    query = db.query(AuditLog)
    if project_id:
        query = query.filter(AuditLog.project_id == project_id)
    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type)
    if entity_id:
        query = query.filter(AuditLog.entity_id == entity_id)
    if actor:
        query = query.filter(AuditLog.actor == actor)

    total = query.count()
    entries = query.order_by(AuditLog.timestamp.desc()).offset(offset).limit(limit).all()

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "entries": [e.to_dict() for e in entries],
    }


@router.get("/audit-logs/{log_id}")
def get_audit_log(log_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Retrieve a single audit log entry."""
    entry = db.query(AuditLog).filter(AuditLog.id == log_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Audit log entry not found")
    return entry.to_dict()
