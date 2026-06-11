# HexStrike Fusion v2 — Architecture

## System Overview

HexStrike Fusion v2 is a multi-agent security engineering platform designed to assist researchers in reviewing authorized bug bounty targets. It combines workflow orchestration, agent-based automation, and a modern web dashboard into a single integrated system.

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (React/TS)                       │
│  Overview │ Projects │ Findings │ Evidence │ Reports │ Approvals │
└───────────────────────────┬─────────────────────────────────────┘
                            │ REST API
┌───────────────────────────▼─────────────────────────────────────┐
│                      FastAPI Application                         │
│  ┌──────────┐ ┌──────────┐ ┌───────────┐ ┌──────────────────┐  │
│  │ Platform │ │ Findings │ │ Evidence  │ │    Approvals     │  │
│  │  Routes  │ │  Routes  │ │  Routes   │ │     Routes       │  │
│  └──────────┘ └──────────┘ └───────────┘ └──────────────────┘  │
│  ┌──────────┐ ┌──────────┐ ┌───────────┐ ┌──────────────────┐  │
│  │  Intake  │ │  Audit   │ │  Agents   │ │   MCP / Tools    │  │
│  │  Routes  │ │  Routes  │ │  Routes   │ │     Routes       │  │
│  └──────────┘ └──────────┘ └───────────┘ └──────────────────┘  │
└───────────────────────────┬─────────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────────┐
│                        Core Services                             │
│  ┌────────────────┐ ┌────────────────┐ ┌──────────────────────┐ │
│  │ Workflow Engine │ │ Report Engine  │ │  Report Templates    │ │
│  │ (ThreadPool +   │ │ (Markdown/HTML/│ │  (HackerOne/Bugcrowd/│ │
│  │  retry logic)   │ │  PDF/JSON)     │ │  Executive/Technical)│ │
│  └────────────────┘ └────────────────┘ └──────────────────────┘ │
│  ┌────────────────┐ ┌────────────────┐ ┌──────────────────────┐ │
│  │ Agent Registry │ │ Shared Memory  │ │  Execution Tracing   │ │
│  └────────────────┘ └────────────────┘ └──────────────────────┘ │
└───────────────────────────┬─────────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────────┐
│                   Database Layer (SQLAlchemy)                     │
│  Project │ Workspace │ Task │ Finding │ Evidence │ Report       │
│  ProjectIntake │ ScopeRule │ ROE │ TargetMetadata               │
│  ApprovalRequest │ AuditLog │ AgentRun                          │
│        PostgreSQL (production) │ SQLite (development/test)       │
└─────────────────────────────────────────────────────────────────┘
```

## Component Details

### Frontend Dashboard
- **Technology:** React 18 + TypeScript + Tailwind CSS + Vite
- **Theme:** Dark cyber-red hacker aesthetic with glassmorphism cards
- **Pages:** Overview, Projects, Workspaces, Tasks, Findings, Evidence, Reports, Approvals, Agent Activity
- **Data Flow:** Polls REST API every 8s; falls back to mock data if backend is unavailable

### FastAPI Backend
- **Framework:** FastAPI with async lifespan management
- **Routing:** Modular route files under `hexstrike/api/routes/`
- **DI:** Database sessions via `Depends(get_db)`

### Database Layer
- **ORM:** SQLAlchemy with `declarative_base()`
- **Migrations:** Alembic
- **Connection:** Thread-safe `scoped_session` for FastAPI and Flask WSGI bridge
- **Fallback:** SQLite when PostgreSQL is unavailable

### Workflow Engine
- **Concurrency:** `ThreadPoolExecutor` with configurable worker count
- **Retry Logic:** Exponential backoff with configurable max retries
- **Persistence:** Task status and agent runs persisted to database

### Agent Framework
- **Registry:** Auto-discovery of agent classes via `AgentRegistry`
- **Shared Memory:** In-memory key-value store for inter-agent context
- **Tracing:** Execution steps logged to database

### Report System
- **Standard Reports:** Markdown, HTML, JSON, PDF via ProjectReporter
- **Template Reports:** Executive Summary, Technical, HackerOne, Bugcrowd via TemplateReporter
- **Charts:** SVG bar charts embedded in outputs

### Human Approval Workflow
- **Request Types:** active_scan, fuzzing, enumeration, verification, data_export
- **Status Flow:** PENDING → APPROVED / REJECTED
- **Audit:** Every action logged to AuditLog

## Data Model

### Entity Relationships
```
Project ──┬── Workspace ──┬── Task ──── Evidence
           │               └── Finding ── Evidence
           ├── ProjectIntake ──┬── ScopeRule
           │                   ├── RuleOfEngagement
           │                   └── TargetMetadata
           ├── ApprovalRequest
           ├── AuditLog
           ├── Report
           └── AgentRun
```

### Finding Status Workflow
```
DRAFT → OPEN → IN_REVIEW → CONFIRMED → RESOLVED
                    │           │
                    ├── FALSE_POSITIVE
                    └── WONT_FIX

RESOLVED / FALSE_POSITIVE / WONT_FIX → OPEN (re-open)
```

## Security Considerations
1. No active scanning/fuzzing/enumeration performed by the platform
2. Human approval required before any sensitive action
3. Immutable audit trail records every platform action
4. Scope validation enforced through ScopeRule model
5. Rules of engagement stored and surfaced in reports
