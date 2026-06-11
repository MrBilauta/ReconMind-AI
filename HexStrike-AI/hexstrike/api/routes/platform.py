"""Platform operations endpoints including projects, workspaces, tasks, and reports."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from hexstrike.agents.registry import AgentRegistry
from hexstrike.core.database import get_db
from hexstrike.core.models import AgentRun, Finding, Project, Report, Task, Workspace
from hexstrike.core.reporter import ProjectReporter
from hexstrike.workflows.engine import WorkflowEngine

logger = logging.getLogger(__name__)

router = APIRouter()

# Instantiate background workflow engine
engine = WorkflowEngine()


# Pydantic Schemas
class ProjectCreate(BaseModel):
    name: str = Field(..., max_length=100)
    description: str | None = Field(None, max_length=500)


class WorkspaceCreate(BaseModel):
    project_id: str
    name: str = Field(..., max_length=100)
    description: str | None = Field(None, max_length=500)
    path: str | None = Field(None, max_length=500)


class TaskCreate(BaseModel):
    workspace_id: str
    title: str = Field(..., max_length=200)
    description: str | None = None


class ReportCreate(BaseModel):
    project_id: str
    format: str = Field("MARKDOWN", description="MARKDOWN, HTML, JSON, or PDF")


# Projects
@router.post("/projects")
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Create a new project container."""
    project = Project(name=payload.name, description=payload.description)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project.to_dict()


@router.get("/projects")
def list_projects(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """List all projects."""
    projects = db.query(Project).all()
    return [p.to_dict() for p in projects]


@router.get("/projects/{project_id}")
def get_project(project_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Retrieve details for a single project."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project.to_dict()


# Workspaces
@router.post("/workspaces")
def create_workspace(payload: WorkspaceCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Create a new workspace within a project."""
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Parent Project not found")

    workspace = Workspace(
        project_id=payload.project_id,
        name=payload.name,
        description=payload.description,
        path=payload.path,
    )
    db.add(workspace)
    db.commit()
    db.refresh(workspace)
    return workspace.to_dict()


@router.get("/workspaces")
def list_workspaces(project_id: str | None = None, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """List all workspaces, optionally filtered by project_id."""
    query = db.query(Workspace)
    if project_id:
        query = query.filter(Workspace.project_id == project_id)
    workspaces = query.all()
    return [w.to_dict() for w in workspaces]


# Tasks
@router.post("/tasks")
def create_task(payload: TaskCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Create a new task and queue it for execution."""
    workspace = db.query(Workspace).filter(Workspace.id == payload.workspace_id).first()
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")

    task = Task(
        workspace_id=payload.workspace_id,
        title=payload.title,
        description=payload.description,
        status="PENDING",
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    # Submit task to workflow background executor engine
    engine.submit_task(task.id)

    return task.to_dict()


@router.get("/tasks")
def list_tasks(workspace_id: str | None = None, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """List all tasks, optionally filtered by workspace_id."""
    query = db.query(Task)
    if workspace_id:
        query = query.filter(Task.workspace_id == workspace_id)
    tasks = query.all()
    return [t.to_dict() for t in tasks]


@router.post("/tasks/{task_id}/retry")
def retry_task(task_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Retry a failed or stalled task."""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    task.status = "PENDING"
    task.retry_count = 0
    db.commit()

    # Re-submit to engine
    engine.submit_task(task.id)

    return task.to_dict()


# Reports
@router.post("/reports/generate")
def generate_report(payload: ReportCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Generate a report file for a project and return its details."""
    try:
        reporter = ProjectReporter(db, payload.project_id)
        file_path = reporter.generate(payload.format)
        # Find registered report reference
        report = db.query(Report).filter(Report.path == file_path).first()
        if not report:
            raise HTTPException(status_code=500, detail="Failed to retrieve saved report metadata")
        return report.to_dict()
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error("Failed to generate report: %s", e)
        raise HTTPException(status_code=500, detail=f"Generation failed: {e}")


class TemplateReportCreate(BaseModel):
    project_id: str
    template: str = Field("executive_summary", description="executive_summary, technical, hackerone, bugcrowd")
    format: str = Field("MARKDOWN", description="MARKDOWN or HTML")


@router.post("/reports/template")
def generate_template_report(payload: TemplateReportCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Generate a report using a predefined template (HackerOne, Bugcrowd, Executive Summary, Technical)."""
    from hexstrike.core.report_templates import TemplateReporter
    try:
        reporter = TemplateReporter(db, payload.project_id)
        file_path = reporter.generate(payload.template, payload.format)
        report = db.query(Report).filter(Report.path == file_path).first()
        if not report:
            raise HTTPException(status_code=500, detail="Failed to retrieve saved report metadata")
        return report.to_dict()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Failed to generate template report: %s", e)
        raise HTTPException(status_code=500, detail=f"Generation failed: {e}")


@router.get("/reports")
def list_reports(project_id: str | None = None, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """List all compiled reports."""
    query = db.query(Report)
    if project_id:
        query = query.filter(Report.project_id == project_id)
    reports = query.all()
    return [r.to_dict() for r in reports]


# Agents
@router.get("/agents")
def get_agents(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Get metadata of registered agents and historical agent runs."""
    agents_meta = []
    for name, agent_cls in AgentRegistry.all().items():
        desc = getattr(agent_cls, "description", "")
        agents_meta.append({"name": name, "description": desc})

    runs = db.query(AgentRun).order_by(AgentRun.created_at.desc()).limit(50).all()

    return {
        "registered_agents": agents_meta,
        "recent_runs": [run.to_dict() for run in runs],
    }

