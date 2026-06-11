"""Project Intake endpoints — target metadata, scope rules, and rules of engagement."""

from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from hexstrike.core.database import get_db
from hexstrike.core.models import (
    AuditLog,
    Project,
    ProjectIntake,
    RuleOfEngagement,
    ScopeRule,
    TargetMetadata,
)

logger = logging.getLogger(__name__)
router = APIRouter()


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class IntakeCreate(BaseModel):
    project_id: str
    target_url: str | None = None
    target_type: str | None = None  # web_app, api, mobile, network, infrastructure
    program_name: str | None = None
    platform: str | None = None  # hackerone, bugcrowd, intigriti, custom
    notes: str | None = None


class IntakeUpdate(BaseModel):
    target_url: str | None = None
    target_type: str | None = None
    program_name: str | None = None
    platform: str | None = None
    notes: str | None = None


class ScopeRuleCreate(BaseModel):
    rule_type: str = Field(..., description="IN_SCOPE or OUT_OF_SCOPE")
    asset_type: str = Field(..., description="domain, ip, url, api_endpoint, source_code, mobile_app")
    asset_value: str
    description: str | None = None


class RuleOfEngagementCreate(BaseModel):
    category: str = Field(..., description="testing_hours, allowed_methods, prohibited_actions, communication, data_handling")
    rule_text: str


class TargetMetadataCreate(BaseModel):
    key: str
    value: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _log_audit(db: Session, project_id: str | None, action: str, entity_type: str, entity_id: str, details: dict | None = None) -> None:
    """Write an audit log entry."""
    entry = AuditLog(
        project_id=project_id,
        action=action,
        actor="user",
        entity_type=entity_type,
        entity_id=entity_id,
        details=json.dumps(details) if details else None,
    )
    db.add(entry)


# ---------------------------------------------------------------------------
# Intake CRUD
# ---------------------------------------------------------------------------


@router.post("/intakes")
def create_intake(payload: IntakeCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Create a new project intake record."""
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    intake = ProjectIntake(
        project_id=payload.project_id,
        target_url=payload.target_url,
        target_type=payload.target_type,
        program_name=payload.program_name,
        platform=payload.platform,
        notes=payload.notes,
    )
    db.add(intake)
    db.flush()
    _log_audit(db, payload.project_id, "intake.created", "intake", intake.id, {"target_url": payload.target_url})
    db.commit()
    db.refresh(intake)
    return intake.to_dict()


@router.get("/intakes")
def list_intakes(project_id: str | None = None, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """List all project intakes, optionally filtered by project_id."""
    query = db.query(ProjectIntake)
    if project_id:
        query = query.filter(ProjectIntake.project_id == project_id)
    return [i.to_dict() for i in query.all()]


@router.get("/intakes/{intake_id}")
def get_intake(intake_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Retrieve a single intake with its scope rules, ROE, and metadata."""
    intake = db.query(ProjectIntake).filter(ProjectIntake.id == intake_id).first()
    if not intake:
        raise HTTPException(status_code=404, detail="Intake not found")
    return intake.to_dict()


@router.put("/intakes/{intake_id}")
def update_intake(intake_id: str, payload: IntakeUpdate, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Update an existing intake record."""
    intake = db.query(ProjectIntake).filter(ProjectIntake.id == intake_id).first()
    if not intake:
        raise HTTPException(status_code=404, detail="Intake not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(intake, field, value)
    _log_audit(db, intake.project_id, "intake.updated", "intake", intake.id)
    db.commit()
    db.refresh(intake)
    return intake.to_dict()


@router.delete("/intakes/{intake_id}")
def delete_intake(intake_id: str, db: Session = Depends(get_db)) -> dict[str, str]:
    """Delete an intake and all associated scope rules, ROE, and metadata."""
    intake = db.query(ProjectIntake).filter(ProjectIntake.id == intake_id).first()
    if not intake:
        raise HTTPException(status_code=404, detail="Intake not found")
    _log_audit(db, intake.project_id, "intake.deleted", "intake", intake.id)
    db.delete(intake)
    db.commit()
    return {"status": "deleted", "id": intake_id}


# ---------------------------------------------------------------------------
# Scope Rules
# ---------------------------------------------------------------------------


@router.post("/intakes/{intake_id}/scope-rules")
def add_scope_rule(intake_id: str, payload: ScopeRuleCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Add a scope rule to an intake."""
    intake = db.query(ProjectIntake).filter(ProjectIntake.id == intake_id).first()
    if not intake:
        raise HTTPException(status_code=404, detail="Intake not found")

    if payload.rule_type not in ("IN_SCOPE", "OUT_OF_SCOPE"):
        raise HTTPException(status_code=400, detail="rule_type must be IN_SCOPE or OUT_OF_SCOPE")

    rule = ScopeRule(
        intake_id=intake_id,
        rule_type=payload.rule_type,
        asset_type=payload.asset_type,
        asset_value=payload.asset_value,
        description=payload.description,
    )
    db.add(rule)
    _log_audit(db, intake.project_id, "scope_rule.created", "scope_rule", rule.id,
               {"rule_type": payload.rule_type, "asset_value": payload.asset_value})
    db.commit()
    db.refresh(rule)
    return rule.to_dict()


@router.get("/intakes/{intake_id}/scope-rules")
def list_scope_rules(intake_id: str, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """List all scope rules for an intake."""
    rules = db.query(ScopeRule).filter(ScopeRule.intake_id == intake_id).all()
    return [r.to_dict() for r in rules]


@router.delete("/scope-rules/{rule_id}")
def delete_scope_rule(rule_id: str, db: Session = Depends(get_db)) -> dict[str, str]:
    """Delete a scope rule."""
    rule = db.query(ScopeRule).filter(ScopeRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Scope rule not found")
    _log_audit(db, rule.intake.project_id, "scope_rule.deleted", "scope_rule", rule.id)
    db.delete(rule)
    db.commit()
    return {"status": "deleted", "id": rule_id}


# ---------------------------------------------------------------------------
# Rules of Engagement
# ---------------------------------------------------------------------------


@router.post("/intakes/{intake_id}/roe")
def add_roe(intake_id: str, payload: RuleOfEngagementCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Add a rule of engagement to an intake."""
    intake = db.query(ProjectIntake).filter(ProjectIntake.id == intake_id).first()
    if not intake:
        raise HTTPException(status_code=404, detail="Intake not found")

    roe = RuleOfEngagement(
        intake_id=intake_id,
        category=payload.category,
        rule_text=payload.rule_text,
    )
    db.add(roe)
    _log_audit(db, intake.project_id, "roe.created", "roe", roe.id, {"category": payload.category})
    db.commit()
    db.refresh(roe)
    return roe.to_dict()


@router.get("/intakes/{intake_id}/roe")
def list_roe(intake_id: str, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """List all rules of engagement for an intake."""
    rules = db.query(RuleOfEngagement).filter(RuleOfEngagement.intake_id == intake_id).all()
    return [r.to_dict() for r in rules]


@router.delete("/roe/{roe_id}")
def delete_roe(roe_id: str, db: Session = Depends(get_db)) -> dict[str, str]:
    """Delete a rule of engagement."""
    roe = db.query(RuleOfEngagement).filter(RuleOfEngagement.id == roe_id).first()
    if not roe:
        raise HTTPException(status_code=404, detail="Rule of engagement not found")
    _log_audit(db, roe.intake.project_id, "roe.deleted", "roe", roe.id)
    db.delete(roe)
    db.commit()
    return {"status": "deleted", "id": roe_id}


# ---------------------------------------------------------------------------
# Target Metadata
# ---------------------------------------------------------------------------


@router.post("/intakes/{intake_id}/metadata")
def add_metadata(intake_id: str, payload: TargetMetadataCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Add a key-value metadata entry to an intake."""
    intake = db.query(ProjectIntake).filter(ProjectIntake.id == intake_id).first()
    if not intake:
        raise HTTPException(status_code=404, detail="Intake not found")

    meta = TargetMetadata(intake_id=intake_id, key=payload.key, value=payload.value)
    db.add(meta)
    _log_audit(db, intake.project_id, "target_metadata.created", "target_metadata", meta.id, {"key": payload.key})
    db.commit()
    db.refresh(meta)
    return meta.to_dict()


@router.get("/intakes/{intake_id}/metadata")
def list_metadata(intake_id: str, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """List all metadata entries for an intake."""
    entries = db.query(TargetMetadata).filter(TargetMetadata.intake_id == intake_id).all()
    return [m.to_dict() for m in entries]


@router.delete("/metadata/{meta_id}")
def delete_metadata(meta_id: str, db: Session = Depends(get_db)) -> dict[str, str]:
    """Delete a target metadata entry."""
    meta = db.query(TargetMetadata).filter(TargetMetadata.id == meta_id).first()
    if not meta:
        raise HTTPException(status_code=404, detail="Metadata entry not found")
    _log_audit(db, meta.intake.project_id, "target_metadata.deleted", "target_metadata", meta.id)
    db.delete(meta)
    db.commit()
    return {"status": "deleted", "id": meta_id}
