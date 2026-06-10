"""Security audit workflow endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Request

from hexstrike.workflows.security_audit import SecurityAuditRequest, SecurityAuditWorkflow

router = APIRouter()


@router.post("/")
async def run_security_audit(payload: SecurityAuditRequest, request: Request) -> dict:
    router = getattr(request.app.state, "router", None)
    workflow = SecurityAuditWorkflow(router=router)
    result = await workflow.run(payload)
    return result.model_dump(mode="json")
