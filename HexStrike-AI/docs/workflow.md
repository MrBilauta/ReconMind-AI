# HexStrike Fusion v2 — Workflow Guide

## Overview

This document describes the key workflows implemented in HexStrike Fusion v2, including project intake, findings management, evidence collection, report generation, and human approval processes.

---

## 1. Project Intake Workflow

The intake workflow captures all information needed before beginning security research on a target.

### Steps

1. **Create Project** — `POST /api/v1/projects`
   - Provide project name and description
   - Returns project ID for all subsequent operations

2. **Create Intake** — `POST /api/v1/intakes`
   - Link to project via `project_id`
   - Record target URL, type, program name, platform (HackerOne/Bugcrowd/etc.)

3. **Define Scope** — `POST /api/v1/intakes/{id}/scope-rules`
   - Add IN_SCOPE rules (e.g., `*.example.com`)
   - Add OUT_OF_SCOPE rules (e.g., `staging.example.com`)
   - Specify asset types: domain, ip, url, api_endpoint, source_code, mobile_app

4. **Set Rules of Engagement** — `POST /api/v1/intakes/{id}/roe`
   - Categories: testing_hours, allowed_methods, prohibited_actions, communication, data_handling

5. **Add Target Metadata** — `POST /api/v1/intakes/{id}/metadata`
   - Key-value pairs for tech stack, dependencies, versions, etc.

### Audit Trail
Every intake action (create, update, delete) generates an `AuditLog` entry.

---

## 2. Findings Management Workflow

### Status Lifecycle

```
DRAFT → OPEN → IN_REVIEW → CONFIRMED → RESOLVED
                    │            │
                    ├── FALSE_POSITIVE
                    └── WONT_FIX

RESOLVED / FALSE_POSITIVE / WONT_FIX → OPEN (re-open)
```

### Steps

1. **Create Finding** — `POST /api/v1/findings`
   - Title, description, severity (CRITICAL/HIGH/MEDIUM/LOW/INFO)
   - Optional: CVSS score, tags, assigned_to, impact, reproduction_steps, remediation

2. **Triage** — `POST /api/v1/findings/{id}/transition`
   - Move from DRAFT → OPEN when ready for review

3. **Review** — Transition OPEN → IN_REVIEW
   - Assign to analyst via `POST /api/v1/findings/{id}/assign`

4. **Confirm or Dismiss**
   - IN_REVIEW → CONFIRMED (validated)
   - IN_REVIEW → FALSE_POSITIVE (not a real issue)
   - IN_REVIEW → WONT_FIX (accepted risk)

5. **Resolve** — CONFIRMED → RESOLVED after remediation is verified

6. **Re-open** — RESOLVED/FALSE_POSITIVE/WONT_FIX → OPEN if issue recurs

### Tag Management
- Add tags: `POST /api/v1/findings/{id}/tags`
- Remove tag: `DELETE /api/v1/findings/{id}/tags/{tag}`

---

## 3. Evidence Collection Workflow

Evidence supports findings with proof artifacts.

### Evidence Types
`log`, `file`, `screenshot`, `http_request`, `http_response`, `note`, `code_snippet`, `config`

### Steps

1. **Attach Evidence** — `POST /api/v1/evidence`
   - Link to a finding via `finding_id` or task via `task_id`
   - Include inline content or file attachment metadata
   - Record `captured_at` timestamp for timeline ordering

2. **Add Notes** — `PUT /api/v1/evidence/{id}` to update analyst notes

3. **View Timeline** — `GET /api/v1/evidence/timeline/{finding_id}`
   - Chronologically ordered evidence for a finding

---

## 4. Report Generation Workflow

### Available Templates

| Template | Audience | Description |
|----------|----------|-------------|
| `executive_summary` | C-level / Management | Risk rating, key findings, recommendations |
| `technical` | Engineers / Analysts | Full details, reproduction steps, evidence |
| `hackerone` | HackerOne platform | Standard H1 submission format |
| `bugcrowd` | Bugcrowd platform | P1-P5 priority format |

### Steps

1. **Select Project** — Choose the project to report on
2. **Choose Template** — `POST /api/v1/reports/template`
3. **Choose Format** — MARKDOWN or HTML
4. **Generate** — Report compiled and saved to disk
5. **Download** — Access via report path

---

## 5. Human Approval Workflow

Human approval is required before any sensitive action.

### Actions Requiring Approval
- `active_scan` — Port scanning, service discovery
- `fuzzing` — Input fuzzing, SQL injection testing
- `enumeration` — Directory/subdomain enumeration
- `verification` — Exploit verification
- `data_export` — Exporting sensitive data

### Steps

1. **Submit Request** — `POST /api/v1/approvals`
   - Specify action type, description, and target reference

2. **Review** — `POST /api/v1/approvals/{id}/review`
   - Approve or reject with review notes

3. **View History** — `GET /api/v1/approvals/history/{project_id}`
   - Stats and full request history per project

---

## 6. Task Execution Workflow

### Task Lifecycle
```
PENDING → RUNNING → COMPLETED
                  → FAILED → RETRYING → COMPLETED / FAILED
```

### Retry Logic
- Exponential backoff: 2^retry_count seconds
- Configurable max_retries (default: 3)
- State transitions persisted to database at each step
