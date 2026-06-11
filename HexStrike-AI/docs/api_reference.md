# HexStrike Fusion v2 — API Reference

Base URL: `http://localhost:8000/api/v1`

---

## Platform

### Projects

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/projects` | Create a new project |
| `GET` | `/projects` | List all projects |

**Create Project:**
```json
{ "name": "string", "description": "string" }
```

### Workspaces

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/workspaces` | Create a new workspace |
| `GET` | `/workspaces` | List workspaces (optional `?project_id=`) |

**Create Workspace:**
```json
{ "project_id": "string", "name": "string", "description": "string", "path": "string" }
```

### Tasks

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/tasks` | Create a task |
| `GET` | `/tasks` | List tasks (optional `?workspace_id=`) |
| `POST` | `/tasks/{id}/submit` | Submit task to workflow engine |
| `POST` | `/tasks/{id}/retry` | Retry a failed task |

---

## Findings

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/findings` | Create a finding |
| `GET` | `/findings` | List findings (filters: `workspace_id`, `severity`, `status`, `assigned_to`, `tag`) |
| `GET` | `/findings/{id}` | Get single finding |
| `PUT` | `/findings/{id}` | Update finding fields |
| `DELETE` | `/findings/{id}` | Delete finding |
| `POST` | `/findings/{id}/transition` | Transition finding status |
| `POST` | `/findings/{id}/tags` | Add tags (body: `["tag1","tag2"]`) |
| `DELETE` | `/findings/{id}/tags/{tag}` | Remove tag |
| `POST` | `/findings/{id}/assign` | Assign to user (query: `assigned_to`) |

**Create Finding:**
```json
{
  "workspace_id": "string",
  "title": "string",
  "description": "string",
  "severity": "CRITICAL|HIGH|MEDIUM|LOW|INFO",
  "tags": ["string"],
  "assigned_to": "string",
  "cvss_score": 0.0,
  "reproduction_steps": "string",
  "impact": "string",
  "remediation": "string"
}
```

**Transition Status:**
```json
{ "new_status": "OPEN|IN_REVIEW|CONFIRMED|RESOLVED|FALSE_POSITIVE|WONT_FIX" }
```

### Valid Status Transitions

| From | To |
|------|----|
| DRAFT | OPEN |
| OPEN | IN_REVIEW, RESOLVED, FALSE_POSITIVE, WONT_FIX |
| IN_REVIEW | CONFIRMED, FALSE_POSITIVE, WONT_FIX |
| CONFIRMED | RESOLVED, WONT_FIX |
| RESOLVED | OPEN |
| FALSE_POSITIVE | OPEN |
| WONT_FIX | OPEN |

---

## Evidence

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/evidence` | Create evidence entry |
| `GET` | `/evidence` | List evidence (filters: `finding_id`, `task_id`, `evidence_type`) |
| `GET` | `/evidence/{id}` | Get single evidence |
| `PUT` | `/evidence/{id}` | Update evidence (name, notes, content) |
| `DELETE` | `/evidence/{id}` | Delete evidence |
| `GET` | `/evidence/timeline/{finding_id}` | Get chronological timeline |

**Create Evidence:**
```json
{
  "finding_id": "string",
  "task_id": "string",
  "name": "string",
  "type": "log|file|screenshot|http_request|http_response|note|code_snippet|config",
  "content": "string",
  "file_path": "string",
  "file_size": 0,
  "mime_type": "string",
  "notes": "string",
  "captured_at": "ISO 8601 datetime"
}
```

---

## Project Intake

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/intakes` | Create intake record |
| `GET` | `/intakes` | List intakes (optional `?project_id=`) |
| `GET` | `/intakes/{id}` | Get intake with scope rules, ROE, metadata |
| `PUT` | `/intakes/{id}` | Update intake |
| `DELETE` | `/intakes/{id}` | Delete intake (cascades) |

### Scope Rules

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/intakes/{id}/scope-rules` | Add scope rule |
| `GET` | `/intakes/{id}/scope-rules` | List scope rules |
| `DELETE` | `/scope-rules/{id}` | Delete scope rule |

### Rules of Engagement

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/intakes/{id}/roe` | Add ROE |
| `GET` | `/intakes/{id}/roe` | List ROE |
| `DELETE` | `/roe/{id}` | Delete ROE |

### Target Metadata

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/intakes/{id}/metadata` | Add key-value metadata |
| `GET` | `/intakes/{id}/metadata` | List metadata |
| `DELETE` | `/metadata/{id}` | Delete metadata |

---

## Approvals

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/approvals` | Submit approval request |
| `GET` | `/approvals` | List requests (filters: `project_id`, `status`) |
| `GET` | `/approvals/{id}` | Get single request |
| `POST` | `/approvals/{id}/review` | Approve or reject |
| `GET` | `/approvals/history/{project_id}` | Get history + stats |

**Submit Request:**
```json
{
  "project_id": "string",
  "requested_by": "string",
  "action_type": "active_scan|fuzzing|enumeration|verification|data_export",
  "action_description": "string",
  "target_ref": "string"
}
```

**Review Request:**
```json
{
  "reviewed_by": "string",
  "status": "APPROVED|REJECTED",
  "review_notes": "string"
}
```

---

## Audit Logs

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/audit-logs` | List logs (filters: `project_id`, `entity_type`, `entity_id`, `actor`; pagination: `limit`, `offset`) |
| `GET` | `/audit-logs/{id}` | Get single log entry |

---

## Reports

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/reports/generate` | Generate standard report |
| `POST` | `/reports/template` | Generate template report (executive_summary, technical, hackerone, bugcrowd) |
| `GET` | `/reports` | List reports (optional `?project_id=`) |

**Template Report:**
```json
{
  "project_id": "string",
  "template": "executive_summary|technical|hackerone|bugcrowd",
  "format": "MARKDOWN|HTML"
}
```

---

## Agents

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/agents` | Get agent registry + recent runs |

---

## Health

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | System health check |
