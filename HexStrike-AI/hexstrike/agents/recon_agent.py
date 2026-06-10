"""A reconnaissance agent: scans directories and git repositories, mapping target files and entrypoints."""

from __future__ import annotations

import time

from hexstrike.agents.base import Agent, AgentContext, AgentInput, AgentOutput, AgentResult
from hexstrike.agents.registry import AgentRegistry


@AgentRegistry.register("recon")
class ReconAgent(Agent):
    name = "recon"
    description = "Scans targets to discover files, languages, and code structure."

    async def run(self, agent_input: AgentInput, context: AgentContext) -> AgentResult:
        start = time.perf_counter()

        targets = agent_input.context.get("targets", [])

        files_mapped = []
        languages = set()
        entrypoints = []

        for target in targets:
            languages.add(target.language)
            files_mapped.append(str(target.path))

            for line_no, line in enumerate(target.content.splitlines(), start=1):
                if line.strip().startswith("def ") or line.strip().startswith("async def "):
                    entrypoints.append({
                        "file": str(target.path),
                        "line": line_no,
                        "declaration": line.strip()
                    })

        result_data = {
            "files": files_mapped,
            "languages": list(languages),
            "entrypoints": entrypoints,
        }

        agent_input.context["recon_results"] = result_data

        steps = [{"action": "recon_scan", "files_found": len(files_mapped)}]
        output = AgentOutput(
            success=True,
            result=result_data,
            steps=steps,
            artifacts={}
        )
        duration_ms = (time.perf_counter() - start) * 1000
        return AgentResult(output=output, duration_ms=duration_ms)
