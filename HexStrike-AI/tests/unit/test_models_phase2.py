"""Unit tests for HexStrike database models (Phase 2 expansion)."""

from __future__ import annotations

import json
import pytest
from datetime import datetime
from unittest.mock import patch, MagicMock

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from hexstrike.core.database import Base
from hexstrike.core.models import (
    AuditLog,
    ApprovalRequest,
    APPROVAL_STATUSES,
    Evidence,
    EVIDENCE_TYPES,
    Finding,
    FINDING_SEVERITIES,
    FINDING_STATUS_TRANSITIONS,
    FINDING_STATUSES,
    Project,
    ProjectIntake,
    Report,
    RuleOfEngagement,
    ScopeRule,
    TargetMetadata,
    Task,
    Workspace,
    generate_uuid,
)


@pytest.fixture
def db_session():
    """Create an in-memory SQLite database for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)


class TestGenerateUUID:
    def test_generates_string(self):
        uid = generate_uuid()
        assert isinstance(uid, str)
        assert len(uid) == 36

    def test_generates_unique(self):
        uids = {generate_uuid() for _ in range(100)}
        assert len(uids) == 100


class TestProjectModel:
    def test_create_project(self, db_session: Session):
        project = Project(name="Test Audit", description="A test project")
        db_session.add(project)
        db_session.commit()
        assert project.id is not None
        assert project.name == "Test Audit"
        assert project.created_at is not None

    def test_project_to_dict(self, db_session: Session):
        project = Project(name="Dict Test", description="Testing serialization")
        db_session.add(project)
        db_session.commit()
        d = project.to_dict()
        assert d["name"] == "Dict Test"
        assert "id" in d
        assert "created_at" in d

    def test_project_relationships(self, db_session: Session):
        project = Project(name="Rel Test")
        db_session.add(project)
        db_session.commit()
        # Relationships should be empty lists initially
        assert project.workspaces == []
        assert project.reports == []
        assert project.intakes == []
        assert project.approval_requests == []
        assert project.audit_logs == []


class TestWorkspaceModel:
    def test_create_workspace(self, db_session: Session):
        project = Project(name="WS Project")
        db_session.add(project)
        db_session.commit()

        ws = Workspace(project_id=project.id, name="WS-1", path="/var/test")
        db_session.add(ws)
        db_session.commit()
        assert ws.id is not None
        assert ws.project_id == project.id

    def test_workspace_to_dict(self, db_session: Session):
        project = Project(name="WS Dict")
        db_session.add(project)
        db_session.commit()

        ws = Workspace(project_id=project.id, name="WS-Dict", path="/tmp")
        db_session.add(ws)
        db_session.commit()
        d = ws.to_dict()
        assert d["name"] == "WS-Dict"
        assert d["project_id"] == project.id


class TestFindingModel:
    def test_create_finding(self, db_session: Session):
        project = Project(name="Find Proj")
        db_session.add(project)
        db_session.commit()
        ws = Workspace(project_id=project.id, name="Find WS")
        db_session.add(ws)
        db_session.commit()

        finding = Finding(workspace_id=ws.id, title="XSS on Login", severity="HIGH", status="DRAFT")
        db_session.add(finding)
        db_session.commit()
        assert finding.id is not None
        assert finding.severity == "HIGH"
        assert finding.status == "DRAFT"

    def test_finding_tags(self, db_session: Session):
        project = Project(name="Tag Proj")
        db_session.add(project)
        db_session.commit()
        ws = Workspace(project_id=project.id, name="Tag WS")
        db_session.add(ws)
        db_session.commit()

        finding = Finding(workspace_id=ws.id, title="Tag Test")
        finding.set_tags(["xss", "owasp", "injection"])
        db_session.add(finding)
        db_session.commit()

        tags = finding.get_tags()
        assert "xss" in tags
        assert "owasp" in tags
        assert len(tags) == 3

    def test_finding_empty_tags(self):
        finding = Finding(title="No Tags")
        assert finding.get_tags() == []

    def test_finding_status_transitions(self):
        finding = Finding(title="Transition Test", status="DRAFT")
        assert finding.can_transition_to("OPEN") is True
        assert finding.can_transition_to("RESOLVED") is False

        finding.status = "OPEN"
        assert finding.can_transition_to("IN_REVIEW") is True
        assert finding.can_transition_to("RESOLVED") is True
        assert finding.can_transition_to("DRAFT") is False

        finding.status = "IN_REVIEW"
        assert finding.can_transition_to("CONFIRMED") is True
        assert finding.can_transition_to("OPEN") is False

        finding.status = "CONFIRMED"
        assert finding.can_transition_to("RESOLVED") is True
        assert finding.can_transition_to("WONT_FIX") is True

        finding.status = "RESOLVED"
        assert finding.can_transition_to("OPEN") is True  # re-open

    def test_finding_enhanced_fields(self, db_session: Session):
        project = Project(name="Enhanced Proj")
        db_session.add(project)
        db_session.commit()
        ws = Workspace(project_id=project.id, name="Enhanced WS")
        db_session.add(ws)
        db_session.commit()

        finding = Finding(
            workspace_id=ws.id,
            title="Full Finding",
            severity="CRITICAL",
            cvss_score=9.8,
            assigned_to="analyst-1",
            reproduction_steps="1. Do this\n2. Do that",
            impact="Full compromise",
            remediation="Apply patch",
        )
        db_session.add(finding)
        db_session.commit()

        d = finding.to_dict()
        assert d["cvss_score"] == 9.8
        assert d["assigned_to"] == "analyst-1"
        assert d["reproduction_steps"] == "1. Do this\n2. Do that"
        assert d["impact"] == "Full compromise"
        assert d["remediation"] == "Apply patch"

    def test_finding_severities_constant(self):
        assert "CRITICAL" in FINDING_SEVERITIES
        assert "HIGH" in FINDING_SEVERITIES
        assert "MEDIUM" in FINDING_SEVERITIES
        assert "LOW" in FINDING_SEVERITIES
        assert "INFO" in FINDING_SEVERITIES

    def test_finding_statuses_constant(self):
        assert "DRAFT" in FINDING_STATUSES
        assert "OPEN" in FINDING_STATUSES
        assert "IN_REVIEW" in FINDING_STATUSES
        assert "CONFIRMED" in FINDING_STATUSES
        assert "RESOLVED" in FINDING_STATUSES
        assert "FALSE_POSITIVE" in FINDING_STATUSES
        assert "WONT_FIX" in FINDING_STATUSES


class TestEvidenceModel:
    def test_create_evidence(self, db_session: Session):
        project = Project(name="Ev Proj")
        db_session.add(project)
        db_session.commit()
        ws = Workspace(project_id=project.id, name="Ev WS")
        db_session.add(ws)
        db_session.commit()
        finding = Finding(workspace_id=ws.id, title="Ev Finding")
        db_session.add(finding)
        db_session.commit()

        ev = Evidence(
            finding_id=finding.id,
            name="Request Log",
            type="log",
            content="GET /admin HTTP/1.1",
            notes="Captured during recon",
            mime_type="text/plain",
        )
        db_session.add(ev)
        db_session.commit()

        assert ev.id is not None
        assert ev.notes == "Captured during recon"

    def test_evidence_file_attachment(self, db_session: Session):
        project = Project(name="File Proj")
        db_session.add(project)
        db_session.commit()
        ws = Workspace(project_id=project.id, name="File WS")
        db_session.add(ws)
        db_session.commit()
        finding = Finding(workspace_id=ws.id, title="File Finding")
        db_session.add(finding)
        db_session.commit()

        ev = Evidence(
            finding_id=finding.id,
            name="Screenshot",
            type="screenshot",
            file_path="/evidence/screenshots/xss.png",
            file_size=245000,
            mime_type="image/png",
            captured_at=datetime(2026, 6, 10, 12, 0, 0),
        )
        db_session.add(ev)
        db_session.commit()

        d = ev.to_dict()
        assert d["file_path"] == "/evidence/screenshots/xss.png"
        assert d["file_size"] == 245000
        assert d["mime_type"] == "image/png"
        assert d["captured_at"] is not None

    def test_evidence_types_constant(self):
        assert "log" in EVIDENCE_TYPES
        assert "screenshot" in EVIDENCE_TYPES
        assert "note" in EVIDENCE_TYPES
        assert "code_snippet" in EVIDENCE_TYPES


class TestProjectIntakeModel:
    def test_create_intake(self, db_session: Session):
        project = Project(name="Intake Proj")
        db_session.add(project)
        db_session.commit()

        intake = ProjectIntake(
            project_id=project.id,
            target_url="https://example.com",
            target_type="web_app",
            program_name="Bug Bounty 2026",
            platform="hackerone",
        )
        db_session.add(intake)
        db_session.commit()

        assert intake.id is not None
        d = intake.to_dict()
        assert d["target_url"] == "https://example.com"
        assert d["platform"] == "hackerone"
        assert d["scope_rules"] == []
        assert d["rules_of_engagement"] == []

    def test_intake_with_scope_rules(self, db_session: Session):
        project = Project(name="Scope Proj")
        db_session.add(project)
        db_session.commit()

        intake = ProjectIntake(project_id=project.id, target_url="https://test.com")
        db_session.add(intake)
        db_session.commit()

        rule1 = ScopeRule(intake_id=intake.id, rule_type="IN_SCOPE", asset_type="domain", asset_value="*.test.com")
        rule2 = ScopeRule(intake_id=intake.id, rule_type="OUT_OF_SCOPE", asset_type="domain", asset_value="admin.test.com")
        db_session.add_all([rule1, rule2])
        db_session.commit()

        d = intake.to_dict()
        assert len(d["scope_rules"]) == 2
        assert d["scope_rules"][0]["rule_type"] in ("IN_SCOPE", "OUT_OF_SCOPE")

    def test_intake_with_roe(self, db_session: Session):
        project = Project(name="ROE Proj")
        db_session.add(project)
        db_session.commit()

        intake = ProjectIntake(project_id=project.id)
        db_session.add(intake)
        db_session.commit()

        roe = RuleOfEngagement(
            intake_id=intake.id,
            category="testing_hours",
            rule_text="Testing allowed only between 09:00-17:00 UTC",
        )
        db_session.add(roe)
        db_session.commit()

        d = intake.to_dict()
        assert len(d["rules_of_engagement"]) == 1
        assert d["rules_of_engagement"][0]["category"] == "testing_hours"

    def test_intake_with_metadata(self, db_session: Session):
        project = Project(name="Meta Proj")
        db_session.add(project)
        db_session.commit()

        intake = ProjectIntake(project_id=project.id)
        db_session.add(intake)
        db_session.commit()

        meta = TargetMetadata(intake_id=intake.id, key="tech_stack", value="Django 4.2, PostgreSQL 15")
        db_session.add(meta)
        db_session.commit()

        d = intake.to_dict()
        assert len(d["target_metadata"]) == 1
        assert d["target_metadata"][0]["key"] == "tech_stack"


class TestApprovalRequestModel:
    def test_create_approval(self, db_session: Session):
        project = Project(name="Approval Proj")
        db_session.add(project)
        db_session.commit()

        req = ApprovalRequest(
            project_id=project.id,
            requested_by="agent:recon",
            action_type="active_scan",
            action_description="Port scan on 10.0.0.0/24",
            target_ref="10.0.0.0/24",
        )
        db_session.add(req)
        db_session.commit()

        assert req.status == "PENDING"
        d = req.to_dict()
        assert d["action_type"] == "active_scan"
        assert d["requested_by"] == "agent:recon"
        assert d["reviewed_at"] is None

    def test_approve_request(self, db_session: Session):
        project = Project(name="Approve Proj")
        db_session.add(project)
        db_session.commit()

        req = ApprovalRequest(
            project_id=project.id,
            requested_by="user",
            action_type="fuzzing",
            action_description="SQL fuzzing",
        )
        db_session.add(req)
        db_session.commit()

        req.status = "APPROVED"
        req.reviewed_by = "admin"
        req.reviewed_at = datetime.utcnow()
        req.review_notes = "Approved for staging"
        db_session.commit()

        d = req.to_dict()
        assert d["status"] == "APPROVED"
        assert d["reviewed_by"] == "admin"
        assert d["reviewed_at"] is not None


class TestAuditLogModel:
    def test_create_audit_log(self, db_session: Session):
        project = Project(name="Audit Proj")
        db_session.add(project)
        db_session.commit()

        log = AuditLog(
            project_id=project.id,
            action="finding.created",
            actor="user",
            entity_type="finding",
            entity_id="find-123",
            details=json.dumps({"title": "XSS Bug"}),
        )
        db_session.add(log)
        db_session.commit()

        d = log.to_dict()
        assert d["action"] == "finding.created"
        assert d["details"]["title"] == "XSS Bug"
        assert d["entity_type"] == "finding"

    def test_audit_log_no_details(self, db_session: Session):
        log = AuditLog(action="test.action", actor="system")
        db_session.add(log)
        db_session.commit()

        d = log.to_dict()
        assert d["details"] is None


class TestReportModel:
    def test_report_with_template(self, db_session: Session):
        project = Project(name="Report Proj")
        db_session.add(project)
        db_session.commit()

        report = Report(
            project_id=project.id,
            title="Executive Summary",
            summary="High-level overview",
            format="MARKDOWN",
            template="executive_summary",
            path="/reports/exec.md",
        )
        db_session.add(report)
        db_session.commit()

        d = report.to_dict()
        assert d["template"] == "executive_summary"
        assert d["format"] == "MARKDOWN"


class TestCascadeDeletes:
    def test_delete_project_cascades(self, db_session: Session):
        project = Project(name="Cascade Test")
        db_session.add(project)
        db_session.commit()

        ws = Workspace(project_id=project.id, name="WS")
        db_session.add(ws)
        db_session.commit()

        finding = Finding(workspace_id=ws.id, title="Cascade Finding")
        db_session.add(finding)
        db_session.commit()

        intake = ProjectIntake(project_id=project.id, target_url="https://test.com")
        db_session.add(intake)
        db_session.commit()

        approval = ApprovalRequest(project_id=project.id, requested_by="user", action_type="scan")
        db_session.add(approval)
        db_session.commit()

        db_session.delete(project)
        db_session.commit()

        assert db_session.query(Workspace).count() == 0
        assert db_session.query(Finding).count() == 0
        assert db_session.query(ProjectIntake).count() == 0
        assert db_session.query(ApprovalRequest).count() == 0
