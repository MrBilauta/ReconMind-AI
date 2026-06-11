"""Helper functions to trace agent executions and store metrics in the database."""

from __future__ import annotations

import json
import logging
import time
from typing import Any

from sqlalchemy.orm import Session

from hexstrike.core.models import AgentRun, Evidence, Task

logger = logging.getLogger(__name__)


def start_agent_run(
    db: Session,
    agent_name: str,
    goal: str,
    context_data: dict[str, Any],
    project_id: str | None = None,
    workspace_id: str | None = None,
) -> AgentRun:
    """Create and persist a new AgentRun entry in the database."""
    run = AgentRun(
        project_id=project_id,
        workspace_id=workspace_id,
        agent_name=agent_name,
        status="RUNNING",
        input_data=json.dumps({"goal": goal, "context": context_data}),
        output_data=None,
        duration_ms=0.0,
        tokens_used=0,
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    logger.info("AgentRun started in DB: %s (ID: %s)", agent_name, run.id)
    return run


def complete_agent_run(
    db: Session,
    agent_run_id: str,
    status: str,
    output_result: Any,
    duration_ms: float,
    tokens_used: int = 0,
) -> None:
    """Complete and update an AgentRun entry with results and performance metrics."""
    run = db.query(AgentRun).filter(AgentRun.id == agent_run_id).first()
    if not run:
        logger.warning("AgentRun ID %s not found in DB.", agent_run_id)
        return

    run.status = status.upper()
    run.output_data = json.dumps({"result": output_result})
    run.duration_ms = duration_ms
    run.tokens_used = tokens_used
    db.commit()
    logger.info("AgentRun completed in DB: %s (Status: %s, Tokens: %d)", run.id, run.status, tokens_used)


def record_step_trace(
    db: Session,
    agent_run_id: str,
    step_name: str,
    input_data: Any,
    output_data: Any,
    task_id: str | None = None,
) -> None:
    """Record an individual agent execution step trace as Evidence in the database."""
    content = json.dumps({
        "step_name": step_name,
        "input": input_data,
        "output": output_data,
        "timestamp": time.time(),
    })

    evidence = Evidence(
        task_id=task_id,
        name=f"trace_step_{step_name}_{int(time.time())}",
        type="execution_trace",
        content=content,
    )
    db.add(evidence)

    # Also append to the related Task result if applicable
    if task_id:
        task = db.query(Task).filter(Task.id == task_id).first()
        if task:
            # Append trace step to task's internal results
            current_result = json.loads(task.result) if task.result else {}
            if not isinstance(current_result, dict):
                current_result = {"raw": current_result}
            traces = current_result.setdefault("traces", [])
            traces.append({
                "step_name": step_name,
                "input": input_data,
                "output": output_data,
            })
            task.result = json.dumps(current_result)

    db.commit()
