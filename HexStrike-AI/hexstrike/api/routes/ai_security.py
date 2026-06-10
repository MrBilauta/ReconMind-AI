"""AI security routes for vulnerability explanation, secure code generation, and patch generation."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from hexstrike.workflows.security_audit import (
    explain_vulnerability,
    generate_fixed_code,
    generate_secure_patch,
)

router = APIRouter()

class AISecurityRequest(BaseModel):
    vulnerability_type: str
    source_code: str
    line_number: int | None = None
    evidence: str | None = None


@router.post("/explain-vulnerability")
async def explain_vuln(payload: AISecurityRequest, request: Request) -> dict:
    router_instance = getattr(request.app.state, "router", None)
    try:
        explanation = await explain_vulnerability(
            vulnerability_type=payload.vulnerability_type,
            source_code=payload.source_code,
            line_number=payload.line_number,
            evidence=payload.evidence,
            router=router_instance,
        )
        return explanation
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate-fix")
async def generate_fix(payload: AISecurityRequest, request: Request) -> dict:
    router_instance = getattr(request.app.state, "router", None)
    try:
        fixed_code = await generate_fixed_code(
            vulnerability_type=payload.vulnerability_type,
            source_code=payload.source_code,
            line_number=payload.line_number,
            evidence=payload.evidence,
            router=router_instance,
        )
        return {"fixed_code": fixed_code}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate-patch")
async def generate_patch(payload: AISecurityRequest, request: Request) -> dict:
    router_instance = getattr(request.app.state, "router", None)
    try:
        fixed_code = await generate_fixed_code(
            vulnerability_type=payload.vulnerability_type,
            source_code=payload.source_code,
            line_number=payload.line_number,
            evidence=payload.evidence,
            router=router_instance,
        )
        patch = generate_secure_patch(payload.source_code, fixed_code, "app.py")
        return {"patch": patch}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
