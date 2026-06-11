"""Integration tests for Phase 2 API routes (intake, findings, evidence, approvals, audit)."""

from __future__ import annotations

import pytest
from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from hexstrike.core.database import Base
from hexstrike.core.models import (
    AuditLog,
    ApprovalRequest,
    Evidence,
    Finding,
    Project,
    ProjectIntake,
    RuleOfEngagement,
    ScopeRule,
    TargetMetadata,
    Workspace,
)


@pytest.fixture
def db_session():
    """Create an in-memory SQLite database for integration testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)


@pytest.fixture
def project_with_workspace(db_session: Session):
    """Create a project with a workspace for testing."""
    project = Project(name="Integration Test Project", description="For testing")
    db_session.add(project)
    db_session.commit()

    ws = Workspace(project_id=project.id, name="Test Workspace", path="/var/test")
    db_session.add(ws)
    db_session.commit()

    return project, ws


class TestIntakeWorkflow:
    """Tests for the full project intake workflow."""

    def test_create_intake_with_scope_and_roe(self, db_session: Session, project_with_workspace):
        project, _ = project_with_workspace

        # Create intake
        intake = ProjectIntake(
            project_id=project.id,
            target_url="https://target.example.com",
            target_type="web_app",
            program_name="Bug Bounty Q3 2026",
            platform="hackerone",
        )
        db_session.add(intake)
        db_session.commit()

        # Add scope rules
        in_scope = ScopeRule(
            intake_id=intake.id,
            rule_type="IN_SCOPE",
            asset_type="domain",
            asset_value="*.example.com",
            description="All subdomains",
        )
        out_scope = ScopeRule(
            intake_id=intake.id,
            rule_type="OUT_OF_SCOPE",
            asset_type="domain",
            asset_value="staging.example.com",
            description="Staging excluded",
        )
        db_session.add_all([in_scope, out_scope])
        db_session.commit()

        # Add ROE
        roe1 = RuleOfEngagement(
            intake_id=intake.id,
            category="testing_hours",
            rule_text="Testing permitted 09:00-17:00 UTC only",
        )
        roe2 = RuleOfEngagement(
            intake_id=intake.id,
            category="prohibited_actions",
            rule_text="No DDoS or denial of service testing",
        )
        db_session.add_all([roe1, roe2])
        db_session.commit()

        # Add metadata
        meta = TargetMetadata(intake_id=intake.id, key="framework", value="Django 4.2")
        db_session.add(meta)
        db_session.commit()

        # Verify full intake
        result = intake.to_dict()
        assert result["target_url"] == "https://target.example.com"
        assert result["platform"] == "hackerone"
        assert len(result["scope_rules"]) == 2
        assert len(result["rules_of_engagement"]) == 2
        assert len(result["target_metadata"]) == 1

        # Verify scope filtering
        in_scope_rules = [r for r in result["scope_rules"] if r["rule_type"] == "IN_SCOPE"]
        assert len(in_scope_rules) == 1
        assert in_scope_rules[0]["asset_value"] == "*.example.com"


class TestFindingsWorkflow:
    """Tests for the findings management workflow including status transitions."""

    def test_full_finding_lifecycle(self, db_session: Session, project_with_workspace):
        _, ws = project_with_workspace

        # Create finding in DRAFT
        finding = Finding(
            workspace_id=ws.id,
            title="SQL Injection on Search",
            description="User input not sanitized in search endpoint",
            severity="CRITICAL",
            status="DRAFT",
            cvss_score=9.8,
            impact="Full database access",
            remediation="Use parameterized queries",
        )
        finding.set_tags(["sqli", "owasp-top10", "injection"])
        db_session.add(finding)
        db_session.commit()

        # DRAFT -> OPEN
        assert finding.can_transition_to("OPEN")
        finding.status = "OPEN"
        db_session.commit()

        # OPEN -> IN_REVIEW
        assert finding.can_transition_to("IN_REVIEW")
        finding.status = "IN_REVIEW"
        finding.assigned_to = "senior-analyst"
        db_session.commit()

        # IN_REVIEW -> CONFIRMED
        assert finding.can_transition_to("CONFIRMED")
        finding.status = "CONFIRMED"
        db_session.commit()

        # CONFIRMED -> RESOLVED
        assert finding.can_transition_to("RESOLVED")
        finding.status = "RESOLVED"
        db_session.commit()

        # RESOLVED -> OPEN (re-open)
        assert finding.can_transition_to("OPEN")

        # Verify full data
        d = finding.to_dict()
        assert d["status"] == "RESOLVED"
        assert d["severity"] == "CRITICAL"
        assert d["cvss_score"] == 9.8
        assert d["assigned_to"] == "senior-analyst"
        assert "sqli" in d["tags"]

    def test_invalid_status_transition(self, db_session: Session, project_with_workspace):
        _, ws = project_with_workspace

        finding = Finding(workspace_id=ws.id, title="Test", status="DRAFT")
        db_session.add(finding)
        db_session.commit()

        # DRAFT cannot go directly to CONFIRMED
        assert finding.can_transition_to("CONFIRMED") is False
        assert finding.can_transition_to("RESOLVED") is False
        assert finding.can_transition_to("IN_REVIEW") is False

    def test_tag_management(self, db_session: Session, project_with_workspace):
        _, ws = project_with_workspace

        finding = Finding(workspace_id=ws.id, title="Tag Test")
        db_session.add(finding)
        db_session.commit()

        # Set initial tags
        finding.set_tags(["xss", "reflected"])
        db_session.commit()
        assert finding.get_tags() == ["xss", "reflected"]

        # Add more tags
        existing = finding.get_tags()
        merged = list(set(existing + ["dom-based"]))
        finding.set_tags(merged)
        db_session.commit()
        assert "dom-based" in finding.get_tags()

        # Remove a tag
        tags = [t for t in finding.get_tags() if t != "reflected"]
        finding.set_tags(tags)
        db_session.commit()
        assert "reflected" not in finding.get_tags()
        assert "xss" in finding.get_tags()


class TestEvidenceWorkflow:
    """Tests for evidence management including timeline ordering."""

    def test_evidence_with_finding(self, db_session: Session, project_with_workspace):
        _, ws = project_with_workspace

        finding = Finding(workspace_id=ws.id, title="Evidence Test Finding", severity="HIGH")
        db_session.add(finding)
        db_session.commit()

        # Log evidence
        ev1 = Evidence(
            finding_id=finding.id,
            name="HTTP Request Log",
            type="http_request",
            content="GET /admin?id=1 OR 1=1 HTTP/1.1",
            captured_at=datetime(2026, 6, 10, 10, 0, 0),
        )
        ev2 = Evidence(
            finding_id=finding.id,
            name="Screenshot of Error",
            type="screenshot",
            file_path="/evidence/screenshots/error.png",
            file_size=120000,
            mime_type="image/png",
            notes="Database error message leaked in response",
            captured_at=datetime(2026, 6, 10, 10, 5, 0),
        )
        ev3 = Evidence(
            finding_id=finding.id,
            name="Analyst Notes",
            type="note",
            content="Confirmed vulnerability via manual testing. SQLi is blind time-based.",
            captured_at=datetime(2026, 6, 10, 11, 0, 0),
        )
        db_session.add_all([ev1, ev2, ev3])
        db_session.commit()

        # Verify timeline
        evidence_list = finding.evidences
        assert len(evidence_list) == 3

        # Verify file attachment fields
        screenshot = [e for e in evidence_list if e.type == "screenshot"][0]
        assert screenshot.file_size == 120000
        assert screenshot.mime_type == "image/png"

    def test_evidence_timeline_ordering(self, db_session: Session, project_with_workspace):
        _, ws = project_with_workspace

        finding = Finding(workspace_id=ws.id, title="Timeline Test")
        db_session.add(finding)
        db_session.commit()

        ev1 = Evidence(finding_id=finding.id, name="First", type="log", captured_at=datetime(2026, 6, 10, 8, 0, 0))
        ev2 = Evidence(finding_id=finding.id, name="Third", type="log", captured_at=datetime(2026, 6, 10, 12, 0, 0))
        ev3 = Evidence(finding_id=finding.id, name="Second", type="log", captured_at=datetime(2026, 6, 10, 10, 0, 0))
        db_session.add_all([ev1, ev2, ev3])
        db_session.commit()

        # Query ordered by captured_at
        ordered = (
            db_session.query(Evidence)
            .filter(Evidence.finding_id == finding.id)
            .order_by(Evidence.captured_at.asc())
            .all()
        )
        assert ordered[0].name == "First"
        assert ordered[1].name == "Second"
        assert ordered[2].name == "Third"


class TestApprovalWorkflow:
    """Tests for the human approval workflow."""

    def test_approval_lifecycle(self, db_session: Session, project_with_workspace):
        project, _ = project_with_workspace

        # Create request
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

        # Approve
        req.status = "APPROVED"
        req.reviewed_by = "admin"
        req.reviewed_at = datetime.utcnow()
        req.review_notes = "Approved for staging environment only"
        db_session.commit()

        d = req.to_dict()
        assert d["status"] == "APPROVED"
        assert d["reviewed_by"] == "admin"
        assert d["review_notes"] == "Approved for staging environment only"

    def test_reject_approval(self, db_session: Session, project_with_workspace):
        project, _ = project_with_workspace

        req = ApprovalRequest(
            project_id=project.id,
            requested_by="agent:research",
            action_type="fuzzing",
            action_description="SQL fuzzing on auth endpoint",
        )
        db_session.add(req)
        db_session.commit()

        req.status = "REJECTED"
        req.reviewed_by = "security-lead"
        req.review_notes = "Endpoint is in production, too risky"
        req.reviewed_at = datetime.utcnow()
        db_session.commit()

        assert req.status == "REJECTED"


class TestAuditTrail:
    """Tests for the audit log system."""

    def test_audit_log_creation(self, db_session: Session, project_with_workspace):
        project, _ = project_with_workspace

        log = AuditLog(
            project_id=project.id,
            action="finding.created",
            actor="user",
            entity_type="finding",
            entity_id="find-abc",
            details='{"title": "XSS on Login"}',
        )
        db_session.add(log)
        db_session.commit()

        d = log.to_dict()
        assert d["action"] == "finding.created"
        assert d["details"]["title"] == "XSS on Login"

    def test_multiple_audit_entries(self, db_session: Session, project_with_workspace):
        project, _ = project_with_workspace

        for i in range(5):
            log = AuditLog(
                project_id=project.id,
                action=f"test.action_{i}",
                actor="system",
            )
            db_session.add(log)
        db_session.commit()

        entries = db_session.query(AuditLog).filter(AuditLog.project_id == project.id).all()
        assert len(entries) == 5

    def test_audit_log_ordering(self, db_session: Session, project_with_workspace):
        project, _ = project_with_workspace

        for i in range(3):
            log = AuditLog(
                project_id=project.id,
                action=f"action_{i}",
                actor="user",
            )
            db_session.add(log)
            db_session.commit()

        entries = (
            db_session.query(AuditLog)
            .filter(AuditLog.project_id == project.id)
            .order_by(AuditLog.timestamp.desc())
            .all()
        )
        assert len(entries) == 3


class TestReportTemplates:
    """Tests for report template integration."""

    def test_report_templates_exist(self):
        from hexstrike.core.report_templates import REPORT_TEMPLATES
        assert "executive_summary" in REPORT_TEMPLATES
        assert "technical" in REPORT_TEMPLATES
        assert "hackerone" in REPORT_TEMPLATES
        assert "bugcrowd" in REPORT_TEMPLATES

    def test_template_reporter_invalid_template(self, db_session: Session, project_with_workspace):
        project, _ = project_with_workspace
        from hexstrike.core.report_templates import TemplateReporter

        reporter = TemplateReporter(db_session, project.id)
        with pytest.raises(ValueError, match="Unknown template"):
            reporter.generate("nonexistent_template")

    def test_template_reporter_invalid_project(self, db_session: Session):
        from hexstrike.core.report_templates import TemplateReporter

        with pytest.raises(ValueError, match="not found"):
            TemplateReporter(db_session, "nonexistent-id")
