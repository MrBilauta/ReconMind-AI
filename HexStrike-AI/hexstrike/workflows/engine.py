"""Workflow execution engine with background processing, persistence, and retry logic."""

from __future__ import annotations

import asyncio
import logging
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from sqlalchemy.orm import Session

from hexstrike.agents.base import AgentContext, AgentInput
from hexstrike.agents.memory import SharedMemory
from hexstrike.agents.registry import AgentRegistry
from hexstrike.agents.tracing import complete_agent_run, record_step_trace, start_agent_run
from hexstrike.core.database import db_session
from hexstrike.core.models import AgentRun, Task, Workspace

logger = logging.getLogger(__name__)


class WorkflowEngine:
    """Orchestrates tasks asynchronously, managing execution lifecycle, database states, and retries."""

    def __init__(self, max_workers: int = 4) -> None:
        self.executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="workflow-worker")
        self._running_tasks: set[str] = set()

    def submit_task(self, task_id: str) -> None:
        """Submit a task to be processed asynchronously by the worker pool."""
        if task_id in self._running_tasks:
            logger.warning("Task %s is already running. Skipping duplicate submission.", task_id)
            return

        self._running_tasks.add(task_id)
        self.executor.submit(self._run_task_wrapper, task_id)
        logger.info("Submitted task %s to workflow queue.", task_id)

    def _run_task_wrapper(self, task_id: str) -> None:
        """Wrapper to manage DB session and lifecycle for the worker thread."""
        session: Session = db_session()
        try:
            # Run the task synchronous loop (including retry handling)
            asyncio.run(self._process_task(session, task_id))
        except Exception as e:
            logger.error("Fatal error in task wrapper for task %s: %s", task_id, e)
        finally:
            self._running_tasks.discard(task_id)
            session.close()

    async def _process_task(self, db: Session, task_id: str) -> None:
        """State machine to process a task with automated retries."""
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            logger.error("Task %s not found in database.", task_id)
            return

        logger.info("Starting processing for Task: %s (Status: %s)", task.title, task.status)
        task.status = "RUNNING"
        db.commit()

        # Check workspace and agent name
        workspace: Workspace = task.workspace
        agent_name = "research"  # Default agent to orchestrate the workflow

        # Create AgentRun in DB to trace execution
        shared_memory = SharedMemory()
        run = start_agent_run(
            db=db,
            agent_name=agent_name,
            goal=task.description or task.title,
            context_data={},
            project_id=workspace.project_id,
            workspace_id=workspace.id,
        )

        task.agent_run_id = run.id
        db.commit()

        context = AgentContext(
            agent_id=agent_name,
            session_id=task.id,
            project_id=workspace.project_id,
            workspace_id=workspace.id,
            agent_run_id=run.id,
            db=db,
            memory=shared_memory,
        )

        start_time = time.time()
        success = False
        error_msg = None
        result_data = None
        tokens_used = 0

        # Try execution loop with exponential backoff retry logic
        while task.retry_count <= task.max_retries:
            try:
                # Instantiate and run agent
                agent = AgentRegistry.instantiate(agent_name)
                agent_input = AgentInput(
                    goal=task.description or task.title,
                    context={"workspace_path": workspace.path},
                )

                logger.info("Executing Agent: %s (Attempt %d/%d)", agent_name, task.retry_count + 1, task.max_retries + 1)
                result = await agent.run(agent_input, context)

                tokens_used += result.tokens_used
                if result.output.success:
                    success = True
                    result_data = result.output.result
                    break
                else:
                    error_msg = result.output.error or "Agent completed with success=False"
                    logger.warning("Agent run failed: %s", error_msg)

            except Exception as e:
                error_msg = f"{type(e).__name__}: {e}\n{traceback.format_exc()}"
                logger.error("Exception in agent run: %s", error_msg)

            # Retry logic
            task.retry_count += 1
            if task.retry_count <= task.max_retries:
                backoff_time = 2 ** task.retry_count
                logger.info("Retrying task %s in %d seconds...", task.id, backoff_time)
                task.status = "RETRYING"
                db.commit()
                await asyncio.sleep(backoff_time)
            else:
                break

        duration_ms = (time.time() - start_time) * 1000

        # Persist final states
        if success:
            task.status = "COMPLETED"
            task.result = json.dumps({"result": result_data, "findings": shared_memory.get_findings()})
            task.error = None
            complete_agent_run(db, run.id, "SUCCESS", result_data, duration_ms, tokens_used)
        else:
            task.status = "FAILED"
            task.result = None
            task.error = error_msg
            complete_agent_run(db, run.id, "FAILED", {"error": error_msg}, duration_ms, tokens_used)

        db.commit()
        logger.info("Finished processing for Task: %s (Status: %s)", task.title, task.status)
