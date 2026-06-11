# HexStrike Fusion v2.0 — Release Notes

**Release Date:** June 11, 2026
**Version:** 2.0.0 (Phase 2 — Platform Expansion)

---

## Overview

This release transforms HexStrike from a security audit engine into a full-featured multi-agent security research platform. It adds project intake management, enhanced findings with status workflows, evidence collection with timeline support, report templates for HackerOne and Bugcrowd, a human approval workflow, and an immutable audit trail.

---

## New Features

### Project Intake Module
- **Target Metadata Storage** — Record target URL, type, program name, and platform
- **Scope Management** — Define IN_SCOPE and OUT_OF_SCOPE assets with asset types (domain, IP, URL, API endpoint, source code, mobile app)
- **Rules of Engagement** — Store categorized testing rules (testing hours, allowed methods, prohibited actions, communication, data handling)
- **Target Metadata** — Flexible key-value metadata for tech stack, dependencies, and custom attributes

### Enhanced Findings Management
- **Status Workflow** — DRAFT → OPEN → IN_REVIEW → CONFIRMED → RESOLVED / FALSE_POSITIVE / WONT_FIX with validation
- **CVSS Scoring** — Attach CVSS 3.1 scores (0.0 - 10.0) to findings
- **Tags** — Add, merge, and remove tags for categorization
- **Assignment** — Assign findings to team members
- **Rich Detail Fields** — Reproduction steps, impact assessment, and remediation guidance
- **Full CRUD** — Create, read, update, delete with filtering

### Evidence Management System
- **Evidence Types** — log, file, screenshot, http_request, http_response, note, code_snippet, config
- **File Attachments** — Track file path, size, and MIME type
- **Analyst Notes** — Append contextual notes to each evidence entry
- **Timeline View** — Chronologically ordered evidence per finding using `captured_at` timestamps
- **Full CRUD** — Create, read, update, delete with filtering

### Report Templates
- **Executive Summary** — C-level report with risk rating, severity matrix, key findings, and recommendations
- **Technical Report** — Full details with reproduction steps, evidence, and tables of contents
- **HackerOne Format** — Standard HackerOne submission structure (Summary, Steps to Reproduce, Impact, Supporting Material, Fix)
- **Bugcrowd Format** — Bugcrowd submission with P1-P5 priority ratings
- **Output Formats** — Markdown and HTML with dark cyber-themed styling

### Human Approval Workflow
- **Approval Requests** — Submit requests for active_scan, fuzzing, enumeration, verification, data_export
- **Review Process** — Approve or reject with reviewer identity and notes
- **History & Stats** — Per-project approval history with counts by status
- **Dashboard Integration** — Pending approval count badge, approve/reject buttons, full history view

### Audit Trail
- **Immutable Logging** — Every create, update, delete, and status transition creates an audit entry
- **Queryable** — Filter by project, entity type, entity ID, and actor
- **Pagination** — Offset/limit pagination for large audit trails

### Dashboard Expansion
- **Findings Page** — Create findings, view severity badges, CVSS scores, tags, status workflow transitions
- **Evidence Page** — Timeline view with colored type badges, notes, file attachments
- **Reports Page** — Template selector (Executive/Technical/HackerOne/Bugcrowd), format toggle, compiled report list
- **Approvals Page** — Submit requests, approve/reject with one click, history view with review notes
- **Overview Enhancements** — Pending approvals counter, 5-column stat grid

---

## API Changes

### New Endpoints (25+)
- `/intakes` — Full CRUD + scope rules, ROE, metadata
- `/findings` — Enhanced CRUD + status transitions, tags, assignment
- `/evidence` — CRUD + timeline view
- `/approvals` — CRUD + review + history
- `/audit-logs` — Read-only with pagination
- `/reports/template` — Template-based report generation

### Version Bump
- API version: `0.2.0`
- FastAPI app version updated

---

## Database Changes

### New Tables
- `project_intakes` — Target intake records
- `scope_rules` — In-scope/out-of-scope asset definitions
- `rules_of_engagement` — Testing constraints
- `target_metadata` — Key-value target metadata
- `approval_requests` — Human approval workflow
- `audit_logs` — Immutable action audit trail

### Modified Tables
- `findings` — Added: `tags`, `assigned_to`, `cvss_score`, `reproduction_steps`, `impact`, `remediation`
- `evidences` — Added: `file_path`, `file_size`, `mime_type`, `notes`, `captured_at`
- `reports` — Added: `template` column for template-based reports

---

## Testing

- **41 new tests** across unit and integration suites
- Unit tests covering all Phase 2 models (tags, status transitions, cascade deletes, serialization)
- Integration tests covering full workflows (intake, findings lifecycle, evidence timeline, approvals, audit trail)
- All tests passing: `41 passed in 1.33s`

---

## Documentation

- `docs/architecture.md` — Full system architecture with diagrams
- `docs/workflow.md` — Step-by-step workflow guides
- `docs/api_reference.md` — Complete API endpoint reference
- `docs/deployment_guide.md` — Setup, deployment, and production checklist
- `docs/release_notes.md` — This document
