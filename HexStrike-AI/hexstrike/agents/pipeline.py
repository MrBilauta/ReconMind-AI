"""Multi-agent security pipeline coordinates multiple security agents."""

from __future__ import annotations

import json
import time
from pathlib import Path

import structlog

from hexstrike.agents.base import Agent, AgentContext, AgentInput
from hexstrike.agents.registry import AgentRegistry
from hexstrike.providers.base import ChatRequest, Message
from hexstrike.providers.router import ModelRouter
from hexstrike.workflows.security_audit import SecurityAuditFinding, SecurityAuditReport

logger = structlog.get_logger(__name__)

class MultiAgentSecurityPipeline:
    """Orchestrates security scanning, AI review/reasoning, and report generation."""

    def __init__(
        self,
        *,
        router: ModelRouter | None = None,
        reports_dir: str | Path | None = None,
        code_agent: Agent | None = None,
    ) -> None:
        self.router = router
        self.reports_dir = Path(reports_dir or "reports/outputs")

        # Instantiate agents
        self.recon_agent = AgentRegistry.instantiate("recon")
        self.research_agent = AgentRegistry.instantiate("research")
        self.code_agent = code_agent or AgentRegistry.instantiate("code")
        self.report_agent = AgentRegistry.instantiate("report")

    async def run(self, request_input: AgentInput, context: AgentContext) -> SecurityAuditReport:
        start_time = time.perf_counter()

        # 1. Shared context initialization
        shared_context = dict(request_input.context)
        targets = shared_context.get("targets", [])
        output_name = shared_context.get("output_name")

        logger.info("pipeline.unified_stage", stage="Target", detail="Initializing input parameters and scan targets")
        logger.info("pipeline.start", session_id=context.session_id, targets_count=len(targets))

        # --- PHASE 5 Step 1: ReconAgent ---
        logger.info("pipeline.unified_stage", stage="Recon", detail="Invoking ReconAgent to map directory and entrypoints")
        logger.info("pipeline.step", agent="recon")
        recon_input = AgentInput(goal="Map files and entrypoints.", context=shared_context)
        recon_res = await self.recon_agent.run(recon_input, context)

        # --- PHASE 5 Step 2: ResearchAgent (Static Rules) ---
        logger.info("pipeline.unified_stage", stage="Discovery", detail="Running static rule heuristics and AST taint analysis")
        logger.info("pipeline.step", agent="research")
        # Run static analysis (AST and Heuristics)
        import asyncio
        try:
            import psutil
            process = psutil.Process()
            mem_before = process.memory_info().rss / (1024 * 1024)
        except ImportError:
            mem_before = 0.0

        scan_start = time.perf_counter()

        from hexstrike.workflows.security_audit import scan_target_file

        async def scan_single_target(tgt):
            return await asyncio.to_thread(scan_target_file, tgt)

        tasks = [scan_single_target(target) for target in targets]
        results = await asyncio.gather(*tasks)

        static_findings = []
        for r in results:
            static_findings.extend(r)

        scan_duration_ms = (time.perf_counter() - scan_start) * 1000

        try:
            mem_after = process.memory_info().rss / (1024 * 1024)
            peak_memory = getattr(process.memory_info(), "peak_wset", mem_after * 1024 * 1024) / (1024 * 1024)
        except Exception:
            mem_after = 0.0
            peak_memory = 0.0

        shared_context["static_findings"] = static_findings
        shared_context["scan_duration_ms"] = scan_duration_ms
        shared_context["scan_memory_mb"] = mem_after - mem_before
        shared_context["peak_memory_mb"] = peak_memory

        logger.info(
            "pipeline.static_scan_completed",
            findings_count=len(static_findings),
            duration_ms=scan_duration_ms,
            memory_diff_mb=mem_after - mem_before,
            peak_memory_mb=peak_memory
        )

        # --- PHASE 3 & 5 Step 3: CodeAgent (AI Assisted Analysis & Reasoning) ---
        logger.info("pipeline.unified_stage", stage="Tool Orchestration", detail="Orchestrating model configurations and querying LLM agents")
        logger.info("pipeline.step", agent="code")
        ai_findings = []

        is_fake_agent = self.code_agent.__class__.__name__ != "CodeAgent"
        if self.router is not None and not is_fake_agent:
            try:
                # Step 3a: Code Review using Qwen Coder
                logger.info("pipeline.ai_query", model="qwen3-coder-480b-a35b-instruct")
                qwen_prompt = self._build_qwen_prompt(targets, static_findings)
                qwen_req = ChatRequest(
                    model="nvidia:qwen3-coder-480b-a35b-instruct",
                    messages=[
                        Message(role="system", content="You are a senior security researcher. Output a JSON array of security findings."),
                        Message(role="user", content=qwen_prompt),
                    ],
                )
                qwen_resp = await self.router.chat(qwen_req)
                raw_qwen_findings = self._parse_json_findings(qwen_resp.content)

                # Step 3b: Security Reasoning using DeepSeek R1
                logger.info("pipeline.ai_query", model="deepseek-r1")
                deepseek_prompt = self._build_deepseek_prompt(targets, static_findings, raw_qwen_findings)
                deepseek_req = ChatRequest(
                    model="nvidia:deepseek-r1",
                    messages=[
                        Message(role="system", content="You are DeepSeek-R1, a reasoning model. Evaluate security risks and verify confidence/false positives."),
                        Message(role="user", content=deepseek_prompt),
                    ],
                )
                deepseek_resp = await self.router.chat(deepseek_req)
                ai_findings = self._parse_json_findings(deepseek_resp.content)

            except Exception as exc:
                logger.warning("pipeline.ai_query_fallback", reason=str(exc))
                # Fallback to static findings if AI calls fail or lack credentials
                ai_findings = []
        else:
            try:
                lines = [
                    "Perform a security review of the following code targets.",
                    "Return a JSON array of findings with keys: title, severity, description, impact, evidence, remediation.",
                    "",
                    "Targets:",
                ]
                for target in targets:
                    lines.append(f"- {target.path} ({target.language})")
                    lines.append(target.content[:4000])
                    lines.append("")
                if static_findings:
                    lines.append("Static findings already identified:")
                    for finding in static_findings:
                        lines.append(f"- {finding.severity}: {finding.title}")

                code_inp = AgentInput(goal="\n".join(lines), context=shared_context)
                code_res = await self.code_agent.run(code_inp, context)
                notes = str(code_res.output.result or "")

                from hexstrike.workflows.security_audit import SecurityAuditWorkflow
                workflow_dummy = SecurityAuditWorkflow(router=None)
                extracted = workflow_dummy._extract_agent_findings(notes)

                for ef in extracted:
                    ai_findings.append({
                        "title": ef.title,
                        "severity": ef.severity,
                        "description": ef.description,
                        "impact": ef.impact,
                        "evidence": ef.evidence,
                        "remediation": ef.remediation,
                        "cwe": ef.cwe,
                        "owasp": ef.owasp,
                        "reproduction_notes": ef.reproduction_notes,
                        "confidence_score": ef.confidence_score
                    })
            except Exception as e:
                logger.warning("pipeline.code_agent_failed", error=str(e))

        # Combine static rule findings with AI findings and deduplicate
        logger.info("pipeline.unified_stage", stage="Security Analysis", detail="Correlating rule-based static findings with AI reviews and deduplicating results")
        all_findings = self._combine_and_deduplicate(static_findings, ai_findings)

        # Enrich findings with AI explanations, secure code alternative, patch, and CVSS
        from hexstrike.workflows.security_audit import (
            explain_vulnerability,
            generate_fixed_code,
            generate_secure_patch,
            validate_ai_patch,
        )

        total_patches = 0
        valid_patches = 0

        logger.info("pipeline.unified_stage", stage="AI Explanation", detail="Generating detailed vulnerability explanations and CVSS vector estimations")
        logger.info("pipeline.unified_stage", stage="Patch Generation", detail="Generating code fixes and unified diff patches, verifying compilation gates")
        for f in all_findings:
            source_code = ""
            filename = f.source_file or "app.py"
            if f.source_file:
                try:
                    source_code = Path(f.source_file).read_text(encoding="utf-8", errors="ignore")
                except Exception:
                    pass
            if not source_code:
                source_code = f.evidence or ""

            explanation_data = await explain_vulnerability(
                vulnerability_type=f.title,
                source_code=source_code,
                line_number=None,
                evidence=f.evidence,
                router=self.router
            )
            f.ai_analysis = f.ai_analysis or explanation_data.get("explanation")
            f.secure_alternative = f.secure_alternative or explanation_data.get("alternative")
            f.cwe = f.cwe or explanation_data.get("cwe")
            f.owasp = f.owasp or explanation_data.get("owasp")
            if f.cvss_estimate is None and explanation_data.get("cvss_estimate") is not None:
                try:
                    f.cvss_estimate = float(explanation_data.get("cvss_estimate"))
                except ValueError:
                    pass
            f.cvss_vector = f.cvss_vector or explanation_data.get("cvss_vector")

            if explanation_data.get("exploitation") and not f.reproduction_notes:
                f.reproduction_notes = explanation_data.get("exploitation")

            fixed_code = await generate_fixed_code(
                vulnerability_type=f.title,
                source_code=source_code,
                line_number=None,
                evidence=f.evidence,
                router=self.router
            )

            # Detect language of finding
            lang = f.language or "python"
            total_patches += 1

            # Run patch validation
            if validate_ai_patch(lang, fixed_code, f.title):
                f.suggested_fix = fixed_code
                f.generated_patch = generate_secure_patch(source_code, fixed_code, Path(filename).name)
                valid_patches += 1
                f.reproduction_notes = (f.reproduction_notes or "") + "\n\n[Patch Validation Status: PASSED]"
            else:
                f.suggested_fix = None
                f.generated_patch = None
                f.reproduction_notes = (f.reproduction_notes or "") + "\n\n[Patch Validation Status: REJECTED (Unsafe or malformed)]"

        shared_context["total_patches"] = total_patches
        shared_context["valid_patches"] = valid_patches
        shared_context["fix_rate"] = (valid_patches / total_patches * 100.0) if total_patches > 0 else 100.0

        # AI-assisted Executive Summary using Llama 3.3 70B
        ai_summary = None
        if self.router is not None and not is_fake_agent:
            try:
                logger.info("pipeline.ai_query", model="llama-3.3-70b-instruct")
                from hexstrike.providers.base import ChatRequest, Message
                summary_prompt = (
                    "Summarize the security scan results. We found the following findings:\n"
                )
                for f in all_findings:
                    summary_prompt += f"- {f.severity}: {f.title} (CWE: {f.cwe}, CVSS: {f.cvss_estimate})\n"
                summary_prompt += (
                    "\nWrite a concise executive summary for a C-level report. "
                    "Focus on high risk items and structural security advice. Keep it under 150 words."
                )
                req = ChatRequest(
                    model="nvidia:llama-3.3-70b-instruct",
                    messages=[
                        Message(role="system", content="You are a senior security officer. Summarize findings."),
                        Message(role="user", content=summary_prompt),
                    ],
                )
                resp = await self.router.chat(req)
                ai_summary = resp.content.strip()
            except Exception as e:
                logger.warning("pipeline.report_summary_failed", error=str(e))

        if ai_summary:
            shared_context["ai_summary"] = ai_summary

        # --- PHASE 5 Step 4: ReportAgent ---
        logger.info("pipeline.unified_stage", stage="Risk Scoring", detail="Computing overall security posture risk score (0-100)")
        logger.info("pipeline.unified_stage", stage="SARIF", detail="Formatting scan results to standard SARIF v2.1.0 JSON format")
        logger.info("pipeline.unified_stage", stage="HTML Dashboard", detail="Generating interactive responsive slate-dark HTML dashboard")
        logger.info("pipeline.unified_stage", stage="Executive Report", detail="Compiling final markdown security report and executive summary")
        logger.info("pipeline.step", agent="report")
        shared_context["findings"] = all_findings
        shared_context["targets"] = targets
        shared_context["output_name"] = output_name
        shared_context["reports_dir"] = self.reports_dir

        report_input = AgentInput(goal="Generate reports.", context=shared_context)
        report_res = await self.report_agent.run(report_input, context)

        report_data = report_res.output.result

        logger.info("pipeline.completed", duration_ms=(time.perf_counter() - start_time) * 1000)

        return SecurityAuditReport(
            executive_summary=report_data["executive_summary"],
            findings=report_data["findings"],
            risk_score=report_data["risk_score"],
            report_path=report_data["report_path"],
            report_markdown=report_data["report_markdown"],
            analyzed_files=report_data["analyzed_files"],
            languages=report_data["languages"],
            code_agent_notes=str(report_res.output.steps),
        )

    def _build_qwen_prompt(self, targets: list, static_findings: list[SecurityAuditFinding]) -> str:
        lines = [
            "Perform a security code review on the following targets.",
            "Static findings already identified:",
        ]
        for f in static_findings:
            lines.append(f"- {f.severity}: {f.title} at {f.evidence}")

        lines.append("\nCode Targets:")
        for target in targets:
            lines.append(f"File: {target.path}")
            lines.append(target.content[:4000])
            lines.append("")

        lines.append(
            "Return a JSON array of findings with keys: title, severity, description, impact, evidence, remediation."
        )
        return "\n".join(lines)

    def _build_deepseek_prompt(self, targets: list, static_findings: list[SecurityAuditFinding], qwen_findings: list[dict]) -> str:
        lines = [
            "You are evaluating findings from a static rules scanner and a code review model.",
            "Verify exploitability, filter out false positives, estimate confidence scores (0-100), and write reproduction notes.",
            "Static findings:",
        ]
        for f in static_findings:
            lines.append(f"- {f.severity}: {f.title} at {f.evidence}")

        lines.append("\nCode Review findings:")
        for f in qwen_findings:
            lines.append(f"- {f.get('severity', 'High')}: {f.get('title', 'Finding')} at {f.get('evidence', 'unknown')}")

        lines.append("\nReturn a JSON array of consolidated findings. Each consolidated finding must include:")
        lines.append("- title (str)")
        lines.append("- severity (str: Critical/High/Medium/Low/Informational)")
        lines.append("- description (str)")
        lines.append("- impact (str)")
        lines.append("- evidence (str)")
        lines.append("- remediation (str)")
        lines.append("- cwe (str: e.g. CWE-89)")
        lines.append("- owasp (str: e.g. A03:2021-Injection)")
        lines.append("- reproduction_notes (str)")
        lines.append("- confidence_score (int: 0-100)")
        return "\n".join(lines)

    def _parse_json_findings(self, text: str) -> list[dict]:
        if not text:
            return []
        try:
            # Strip markdown code blocks if any
            clean_text = text.strip()
            if clean_text.startswith("```"):
                lines = clean_text.splitlines()
                if lines[0].startswith("```json") or lines[0].startswith("```"):
                    clean_text = "\n".join(lines[1:-1])
            data = json.loads(clean_text)
            if isinstance(data, dict) and "findings" in data:
                data = data["findings"]
            if isinstance(data, list):
                return data
        except Exception:
            pass
        return []

    def _combine_and_deduplicate(self, static_findings: list[SecurityAuditFinding], ai_findings: list[dict]) -> list[SecurityAuditFinding]:
        merged: list[SecurityAuditFinding] = []
        seen: set[tuple[str, str]] = set()

        # Process static findings
        for f in static_findings:
            key = (f.title.lower(), f.evidence.lower())
            if key not in seen:
                seen.add(key)
                merged.append(f)

        # Process AI findings and merge/deduplicate
        for item in ai_findings:
            title = str(item.get("title", "AI Finding")).strip()
            evidence = str(item.get("evidence", "static")).strip()
            key = (title.lower(), evidence.lower())
            if key not in seen:
                seen.add(key)
                # Map fields
                f = SecurityAuditFinding(
                    title=title,
                    severity=str(item.get("severity", "High")),
                    description=str(item.get("description", "AI identified finding.")),
                    impact=str(item.get("impact", "Potential vulnerability.")),
                    evidence=evidence,
                    remediation=str(item.get("remediation", "Fix the insecure pattern.")),
                    cwe=item.get("cwe"),
                    owasp=item.get("owasp"),
                    reproduction_notes=item.get("reproduction_notes"),
                    confidence_score=int(item.get("confidence_score", 80)),
                    origin="ai-analysis"
                )
                merged.append(f)

        return merged
