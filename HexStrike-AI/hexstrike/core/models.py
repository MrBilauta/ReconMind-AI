"""SQLAlchemy models for HexStrike AI database entities."""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from hexstrike.core.database import Base


def generate_uuid() -> str:
    """Generate a string representation of a random UUID."""
    return str(uuid.uuid4())


# ---------------------------------------------------------------------------
# Core Platform Models
# ---------------------------------------------------------------------------


class Project(Base):
    """A high-level project container for security assessment campaigns."""

    __tablename__ = "projects"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(100), nullable=False)
    description = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    workspaces = relationship("Workspace", back_populates="project", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="project", cascade="all, delete-orphan")
    agent_runs = relationship("AgentRun", back_populates="project", cascade="all, delete-orphan")
    intakes = relationship("ProjectIntake", back_populates="project", cascade="all, delete-orphan")
    approval_requests = relationship("ApprovalRequest", back_populates="project", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="project", cascade="all, delete-orphan")

    def to_dict(self) -> dict[str, Any]:
        """Serialize project to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Workspace(Base):
    """An environment/directory workspace associated with a specific project."""

    __tablename__ = "workspaces"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(String(500), nullable=True)
    path = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    project = relationship("Project", back_populates="workspaces")
    tasks = relationship("Task", back_populates="workspace", cascade="all, delete-orphan")
    findings = relationship("Finding", back_populates="workspace", cascade="all, delete-orphan")
    agent_runs = relationship("AgentRun", back_populates="workspace", cascade="all, delete-orphan")

    def to_dict(self) -> dict[str, Any]:
        """Serialize workspace to dictionary."""
        return {
            "id": self.id,
            "project_id": self.project_id,
            "name": self.name,
            "description": self.description,
            "path": self.path,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Task(Base):
    """An individual execution task queued, running, or finished within a workspace."""

    __tablename__ = "tasks"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
    agent_run_id = Column(String(36), ForeignKey("agent_runs.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(50), default="PENDING", nullable=False)  # PENDING, RUNNING, COMPLETED, FAILED, RETRYING
    retry_count = Column(Integer, default=0, nullable=False)
    max_retries = Column(Integer, default=3, nullable=False)
    result = Column(Text, nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    workspace = relationship("Workspace", back_populates="tasks")
    agent_run = relationship("AgentRun", back_populates="tasks")
    evidences = relationship("Evidence", back_populates="task", cascade="all, delete-orphan")

    def to_dict(self) -> dict[str, Any]:
        """Serialize task to dictionary."""
        return {
            "id": self.id,
            "workspace_id": self.workspace_id,
            "agent_run_id": self.agent_run_id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "retry_count": self.retry_count,
            "max_retries": self.max_retries,
            "result": json.loads(self.result) if self.result else None,
            "error": self.error,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ---------------------------------------------------------------------------
# Findings Management — Enhanced with status workflow, tags, assignment, CVSS
# ---------------------------------------------------------------------------

# Valid finding status transitions
FINDING_STATUSES = ["DRAFT", "OPEN", "IN_REVIEW", "CONFIRMED", "RESOLVED", "FALSE_POSITIVE", "WONT_FIX"]
FINDING_STATUS_TRANSITIONS: dict[str, list[str]] = {
    "DRAFT": ["OPEN"],
    "OPEN": ["IN_REVIEW", "RESOLVED", "FALSE_POSITIVE", "WONT_FIX"],
    "IN_REVIEW": ["CONFIRMED", "FALSE_POSITIVE", "WONT_FIX"],
    "CONFIRMED": ["RESOLVED", "WONT_FIX"],
    "RESOLVED": ["OPEN"],  # re-open
    "FALSE_POSITIVE": ["OPEN"],  # re-open
    "WONT_FIX": ["OPEN"],  # re-open
}

FINDING_SEVERITIES = ["INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"]


class Finding(Base):
    """A security finding or vulnerability discovered during testing."""

    __tablename__ = "findings"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    severity = Column(String(50), default="INFO", nullable=False)
    status = Column(String(50), default="DRAFT", nullable=False)
    mitigation = Column(Text, nullable=True)

    # Phase 2 enhancements
    tags = Column(Text, nullable=True)  # JSON array string, e.g. '["xss","injection"]'
    assigned_to = Column(String(100), nullable=True)
    cvss_score = Column(Float, nullable=True)  # 0.0 - 10.0
    reproduction_steps = Column(Text, nullable=True)
    impact = Column(Text, nullable=True)
    remediation = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    workspace = relationship("Workspace", back_populates="findings")
    evidences = relationship("Evidence", back_populates="finding", cascade="all, delete-orphan")

    def get_tags(self) -> list[str]:
        """Parse tags JSON string into a Python list."""
        if self.tags:
            try:
                return json.loads(self.tags)
            except (json.JSONDecodeError, TypeError):
                return []
        return []

    def set_tags(self, tag_list: list[str]) -> None:
        """Serialize a Python list of tags into JSON string."""
        self.tags = json.dumps(tag_list)

    def can_transition_to(self, new_status: str) -> bool:
        """Check if transitioning to new_status is valid from current status."""
        allowed = FINDING_STATUS_TRANSITIONS.get(self.status, [])
        return new_status in allowed

    def to_dict(self) -> dict[str, Any]:
        """Serialize finding to dictionary."""
        return {
            "id": self.id,
            "workspace_id": self.workspace_id,
            "title": self.title,
            "description": self.description,
            "severity": self.severity,
            "status": self.status,
            "mitigation": self.mitigation,
            "tags": self.get_tags(),
            "assigned_to": self.assigned_to,
            "cvss_score": self.cvss_score,
            "reproduction_steps": self.reproduction_steps,
            "impact": self.impact,
            "remediation": self.remediation,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ---------------------------------------------------------------------------
# Evidence Management — Enhanced with file attachments, notes, timeline
# ---------------------------------------------------------------------------

EVIDENCE_TYPES = ["log", "file", "screenshot", "http_request", "http_response", "note", "code_snippet", "config"]


class Evidence(Base):
    """Attached evidence supporting a security finding or task execution."""

    __tablename__ = "evidences"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    finding_id = Column(String(36), ForeignKey("findings.id", ondelete="CASCADE"), nullable=True)
    task_id = Column(String(36), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=True)
    name = Column(String(200), nullable=False)
    type = Column(String(100), nullable=False)  # see EVIDENCE_TYPES
    content = Column(Text, nullable=True)  # inline text content

    # Phase 2 enhancements — file attachments & notes
    file_path = Column(String(500), nullable=True)  # path to stored file on disk
    file_size = Column(Integer, nullable=True)  # bytes
    mime_type = Column(String(100), nullable=True)  # e.g. image/png, application/pdf
    notes = Column(Text, nullable=True)  # analyst notes about this evidence
    captured_at = Column(DateTime, nullable=True)  # when the evidence was originally captured

    created_at = Column(DateTime, default=datetime.utcnow)

    finding = relationship("Finding", back_populates="evidences")
    task = relationship("Task", back_populates="evidences")

    def to_dict(self) -> dict[str, Any]:
        """Serialize evidence to dictionary."""
        return {
            "id": self.id,
            "finding_id": self.finding_id,
            "task_id": self.task_id,
            "name": self.name,
            "type": self.type,
            "content": self.content,
            "file_path": self.file_path,
            "file_size": self.file_size,
            "mime_type": self.mime_type,
            "notes": self.notes,
            "captured_at": self.captured_at.isoformat() if self.captured_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Report(Base):
    """Generated vulnerability or engineering report file reference."""

    __tablename__ = "reports"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(200), nullable=False)
    summary = Column(Text, nullable=True)
    format = Column(String(50), nullable=False)  # MARKDOWN, HTML, JSON, PDF
    template = Column(String(50), nullable=True)  # executive_summary, technical, hackerone, bugcrowd
    path = Column(String(500), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="reports")

    def to_dict(self) -> dict[str, Any]:
        """Serialize report to dictionary."""
        return {
            "id": self.id,
            "project_id": self.project_id,
            "title": self.title,
            "summary": self.summary,
            "format": self.format,
            "template": self.template,
            "path": self.path,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class AgentRun(Base):
    """Trace record of an LLM agent execution invocation."""

    __tablename__ = "agent_runs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=True)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    agent_name = Column(String(100), nullable=False)
    status = Column(String(50), default="RUNNING", nullable=False)  # RUNNING, SUCCESS, FAILED
    input_data = Column(Text, nullable=True)  # JSON string
    output_data = Column(Text, nullable=True)  # JSON string
    duration_ms = Column(Float, default=0.0, nullable=False)
    tokens_used = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="agent_runs")
    workspace = relationship("Workspace", back_populates="agent_runs")
    tasks = relationship("Task", back_populates="agent_run")

    def to_dict(self) -> dict[str, Any]:
        """Serialize agent run to dictionary."""
        return {
            "id": self.id,
            "project_id": self.project_id,
            "workspace_id": self.workspace_id,
            "agent_name": self.agent_name,
            "status": self.status,
            "input_data": json.loads(self.input_data) if self.input_data else None,
            "output_data": json.loads(self.output_data) if self.output_data else None,
            "duration_ms": self.duration_ms,
            "tokens_used": self.tokens_used,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ---------------------------------------------------------------------------
# Project Intake Module — Target metadata, scope, rules of engagement
# ---------------------------------------------------------------------------


class ProjectIntake(Base):
    """Project intake form storing target details, scope, and rules of engagement."""

    __tablename__ = "project_intakes"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    target_url = Column(String(500), nullable=True)
    target_type = Column(String(100), nullable=True)  # web_app, api, mobile, network, infrastructure
    program_name = Column(String(200), nullable=True)
    platform = Column(String(100), nullable=True)  # hackerone, bugcrowd, intigriti, custom
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    project = relationship("Project", back_populates="intakes")
    scope_rules = relationship("ScopeRule", back_populates="intake", cascade="all, delete-orphan")
    rules_of_engagement = relationship("RuleOfEngagement", back_populates="intake", cascade="all, delete-orphan")
    target_metadata = relationship("TargetMetadata", back_populates="intake", cascade="all, delete-orphan")

    def to_dict(self) -> dict[str, Any]:
        """Serialize intake to dictionary."""
        return {
            "id": self.id,
            "project_id": self.project_id,
            "target_url": self.target_url,
            "target_type": self.target_type,
            "program_name": self.program_name,
            "platform": self.platform,
            "notes": self.notes,
            "scope_rules": [r.to_dict() for r in self.scope_rules] if self.scope_rules else [],
            "rules_of_engagement": [r.to_dict() for r in self.rules_of_engagement] if self.rules_of_engagement else [],
            "target_metadata": [m.to_dict() for m in self.target_metadata] if self.target_metadata else [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class TargetMetadata(Base):
    """Key-value metadata entries for a project intake target."""

    __tablename__ = "target_metadata"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    intake_id = Column(String(36), ForeignKey("project_intakes.id", ondelete="CASCADE"), nullable=False)
    key = Column(String(200), nullable=False)
    value = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    intake = relationship("ProjectIntake", back_populates="target_metadata")

    def to_dict(self) -> dict[str, Any]:
        """Serialize target metadata to dictionary."""
        return {
            "id": self.id,
            "intake_id": self.intake_id,
            "key": self.key,
            "value": self.value,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ScopeRule(Base):
    """Defines what assets are in-scope or out-of-scope for an engagement."""

    __tablename__ = "scope_rules"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    intake_id = Column(String(36), ForeignKey("project_intakes.id", ondelete="CASCADE"), nullable=False)
    rule_type = Column(String(50), nullable=False)  # IN_SCOPE, OUT_OF_SCOPE
    asset_type = Column(String(100), nullable=False)  # domain, ip, url, api_endpoint, source_code, mobile_app
    asset_value = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    intake = relationship("ProjectIntake", back_populates="scope_rules")

    def to_dict(self) -> dict[str, Any]:
        """Serialize scope rule to dictionary."""
        return {
            "id": self.id,
            "intake_id": self.intake_id,
            "rule_type": self.rule_type,
            "asset_type": self.asset_type,
            "asset_value": self.asset_value,
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class RuleOfEngagement(Base):
    """Rules of engagement defining allowed and prohibited testing actions."""

    __tablename__ = "rules_of_engagement"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    intake_id = Column(String(36), ForeignKey("project_intakes.id", ondelete="CASCADE"), nullable=False)
    category = Column(String(100), nullable=False)  # testing_hours, allowed_methods, prohibited_actions, communication, data_handling
    rule_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    intake = relationship("ProjectIntake", back_populates="rules_of_engagement")

    def to_dict(self) -> dict[str, Any]:
        """Serialize rule of engagement to dictionary."""
        return {
            "id": self.id,
            "intake_id": self.intake_id,
            "category": self.category,
            "rule_text": self.rule_text,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ---------------------------------------------------------------------------
# Human Approval Workflow
# ---------------------------------------------------------------------------

APPROVAL_STATUSES = ["PENDING", "APPROVED", "REJECTED"]


class ApprovalRequest(Base):
    """Request requiring human approval before proceeding with a sensitive action."""

    __tablename__ = "approval_requests"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    requested_by = Column(String(100), nullable=False)
    action_type = Column(String(100), nullable=False)  # active_scan, fuzzing, enumeration, verification, data_export
    action_description = Column(Text, nullable=True)
    target_ref = Column(String(500), nullable=True)  # reference to what this action targets
    status = Column(String(50), default="PENDING", nullable=False)
    reviewed_by = Column(String(100), nullable=True)
    review_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    reviewed_at = Column(DateTime, nullable=True)

    project = relationship("Project", back_populates="approval_requests")

    def to_dict(self) -> dict[str, Any]:
        """Serialize approval request to dictionary."""
        return {
            "id": self.id,
            "project_id": self.project_id,
            "requested_by": self.requested_by,
            "action_type": self.action_type,
            "action_description": self.action_description,
            "target_ref": self.target_ref,
            "status": self.status,
            "reviewed_by": self.reviewed_by,
            "review_notes": self.review_notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
        }


# ---------------------------------------------------------------------------
# Audit Trail
# ---------------------------------------------------------------------------


class AuditLog(Base):
    """Immutable audit log entry tracking every significant platform action."""

    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=True)
    action = Column(String(200), nullable=False)
    actor = Column(String(100), nullable=False, default="system")
    entity_type = Column(String(100), nullable=True)  # finding, evidence, approval, intake, report
    entity_id = Column(String(36), nullable=True)
    details = Column(Text, nullable=True)  # JSON string with action details
    timestamp = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="audit_logs")

    def to_dict(self) -> dict[str, Any]:
        """Serialize audit log to dictionary."""
        return {
            "id": self.id,
            "project_id": self.project_id,
            "action": self.action,
            "actor": self.actor,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "details": json.loads(self.details) if self.details else None,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }
