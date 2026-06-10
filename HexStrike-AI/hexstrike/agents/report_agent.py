"""A report writing agent: aggregates findings, computes risk scores/CVSS/stats, and generates reports."""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from pathlib import Path

from hexstrike.agents.base import Agent, AgentContext, AgentInput, AgentOutput, AgentResult
from hexstrike.agents.registry import AgentRegistry
from hexstrike.workflows.security_audit import (
    SEVERITY_ORDER,
    SEVERITY_WEIGHTS,
    SecurityAuditFinding,
)


@AgentRegistry.register("report")
class ReportAgent(Agent):
    name = "report"
    description = "Aggregates security findings and writes Markdown, JSON, and HTML reports."

    async def run(self, agent_input: AgentInput, context: AgentContext) -> AgentResult:
        start = time.perf_counter()

        findings = agent_input.context.get("findings", [])
        targets = agent_input.context.get("targets", [])
        output_name = agent_input.context.get("output_name")
        reports_dir = Path(agent_input.context.get("reports_dir", "reports/outputs"))
        reports_dir.mkdir(parents=True, exist_ok=True)

        counts = dict.fromkeys(SEVERITY_ORDER, 0)
        for finding in findings:
            counts[finding.severity] = counts.get(finding.severity, 0) + 1

        score = sum(SEVERITY_WEIGHTS.get(finding.severity, 0) for finding in findings)
        risk_score = min(score, 100)

        languages = {t.language for t in targets}
        language_text = ", ".join(sorted(languages)) if languages else "unknown"
        summary = agent_input.context.get("ai_summary")
        if not summary:
            summary = (
                f"Scanned {len(targets)} file(s) across {language_text}. "
                f"Identified {counts['Critical']} critical, {counts['High']} high, {counts['Medium']} medium, "
                f"{counts['Low']} low, and {counts['Informational']} informational findings. "
                f"Risk score: {risk_score}/100."
            )

        total_patches = agent_input.context.get("total_patches", 0)
        valid_patches = agent_input.context.get("valid_patches", 0)
        fix_rate = agent_input.context.get("fix_rate", 100.0)

        scan_duration_ms = agent_input.context.get("scan_duration_ms", 0.0)
        scan_memory_mb = agent_input.context.get("scan_memory_mb", 0.0)
        peak_memory_mb = agent_input.context.get("peak_memory_mb", 0.0)

        report_markdown = self._generate_markdown(summary, findings, risk_score, counts)
        report_json = self._generate_json(summary, findings, risk_score, counts, targets)
        report_html = self._generate_html(
            summary, findings, risk_score, counts, targets,
            total_patches=total_patches,
            valid_patches=valid_patches,
            fix_rate=fix_rate,
            scan_duration_ms=scan_duration_ms,
            scan_memory_mb=scan_memory_mb,
            peak_memory_mb=peak_memory_mb
        )
        report_sarif = self._generate_sarif(findings)

        filename = output_name or f"security-audit-{datetime.now(UTC).strftime('%Y%m%d-%H%M%S')}"
        if filename.endswith(".md"):
            filename = filename[:-3]

        md_path = reports_dir / f"{filename}.md"
        json_path = reports_dir / f"{filename}.json"
        html_path = reports_dir / f"{filename}.html"
        sarif_path = reports_dir / f"{filename}.sarif"

        md_path.write_text(report_markdown, encoding="utf-8")
        json_path.write_text(report_json, encoding="utf-8")
        html_path.write_text(report_html, encoding="utf-8")
        sarif_path.write_text(report_sarif, encoding="utf-8")

        result_data = {
            "executive_summary": summary,
            "findings": findings,
            "risk_score": risk_score,
            "report_path": md_path,
            "report_markdown": report_markdown,
            "analyzed_files": [str(t.path) for t in targets],
            "languages": sorted(list(languages)),
            "json_path": json_path,
            "html_path": html_path,
            "sarif_path": sarif_path,
        }

        agent_input.context["report_results"] = result_data

        steps = [{"action": "write_reports", "markdown_path": str(md_path)}]
        output = AgentOutput(
            success=True,
            result=result_data,
            steps=steps,
            artifacts={"markdown": str(md_path), "json": str(json_path), "html": str(html_path), "sarif": str(sarif_path)}
        )
        duration_ms = (time.perf_counter() - start) * 1000
        return AgentResult(output=output, duration_ms=duration_ms)

    def _estimate_cvss(self, severity: str) -> tuple[float, str]:
        if severity == "Critical":
            return 9.8, "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H"
        if severity == "High":
            return 8.8, "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"
        if severity == "Medium":
            return 6.5, "CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:U/C:H/I:N/A:N"
        if severity == "Low":
            return 3.3, "CVSS:3.1/AV:N/AC:H/PR:N/UI:R/S:U/C:L/I:N/A:N"
        return 0.0, "CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:N/I:N/A:N"

    def _generate_markdown(self, summary: str, findings: list[SecurityAuditFinding], risk_score: int, counts: dict) -> str:
        lines = [
            "# Executive Summary",
            summary,
            "",
            "# Findings",
        ]

        for idx, f in enumerate(findings, start=1):
            cvss_score, cvss_vector = self._estimate_cvss(f.severity)
            c_score = f.cvss_estimate if f.cvss_estimate is not None else cvss_score
            c_vector = f.cvss_vector if f.cvss_vector is not None else cvss_vector

            lines.extend([
                "## Finding",
                f"Title: {f.title}",
                f"Severity: {f.severity}",
                f"CWE: {f.cwe or 'N/A'}",
                f"OWASP Mapping: {f.owasp or 'N/A'}",
                f"Confidence Score: {f.confidence_score}/100",
                f"CVSS Estimate: {c_score} ({c_vector})",
                f"Description: {f.description}",
                f"Impact: {f.impact}",
                f"Evidence: {f.evidence}",
                f"Reproduction Notes: {f.reproduction_notes or 'N/A'}",
                f"Remediation: {f.remediation}",
            ])

            if f.ai_analysis:
                lines.append(f"AI Analysis: {f.ai_analysis}")
            if f.secure_alternative:
                lines.append(f"Secure Alternative: {f.secure_alternative}")
            if f.suggested_fix:
                lines.extend([
                    "Suggested Fix / Secure Code Example:",
                    "```python",
                    f.suggested_fix.strip(),
                    "```"
                ])
            if f.generated_patch:
                lines.extend([
                    "Generated Patch:",
                    "```diff",
                    f.generated_patch.strip(),
                    "```"
                ])
            lines.append("")

        lines.extend([
            "# Risk Score",
            str(risk_score),
            "",
        ])
        return "\n".join(lines).rstrip() + "\n"

    def _generate_json(self, summary: str, findings: list[SecurityAuditFinding], risk_score: int, counts: dict, targets: list) -> str:
        findings_json = []
        for f in findings:
            cvss_score, cvss_vector = self._estimate_cvss(f.severity)
            c_score = f.cvss_estimate if f.cvss_estimate is not None else cvss_score
            c_vector = f.cvss_vector if f.cvss_vector is not None else cvss_vector
            f_dict = f.model_dump()
            f_dict["cvss"] = {
                "score": c_score,
                "vector": c_vector
            }
            findings_json.append(f_dict)

        data = {
            "generated_at": datetime.now(UTC).isoformat(),
            "executive_summary": summary,
            "risk_score": risk_score,
            "statistics": counts,
            "files_scanned": [str(t.path) for t in targets],
            "findings": findings_json
        }
        return json.dumps(data, indent=2)

    def _generate_html(
        self,
        summary: str,
        findings: list[SecurityAuditFinding],
        risk_score: int,
        counts: dict,
        targets: list,
        total_patches: int = 0,
        valid_patches: int = 0,
        fix_rate: float = 100.0,
        scan_duration_ms: float = 0.0,
        scan_memory_mb: float = 0.0,
        peak_memory_mb: float = 0.0
    ) -> str:
        cwe_counts = {}
        owasp_counts = {}
        confidence_counts = {"High (90-100)": 0, "Medium (70-89)": 0, "Low (<70)": 0}

        total_findings = len(findings)
        for f in findings:
            if f.cwe:
                cwe_counts[f.cwe] = cwe_counts.get(f.cwe, 0) + 1
            if f.owasp:
                owasp_counts[f.owasp] = owasp_counts.get(f.owasp, 0) + 1

            c_score = f.confidence_score
            if c_score >= 90:
                confidence_counts["High (90-100)"] += 1
            elif c_score >= 70:
                confidence_counts["Medium (70-89)"] += 1
            else:
                confidence_counts["Low (<70)"] += 1

        cwe_markup = ""
        if cwe_counts:
            for cwe_id, count in sorted(cwe_counts.items(), key=lambda x: x[1], reverse=True):
                percentage = (count / total_findings * 100.0) if total_findings > 0 else 0.0
                cwe_markup += f"""
                <div class="distribution-bar-container">
                    <div class="distribution-label">
                        <span>{cwe_id}</span>
                        <span>{count} find(s) ({percentage:.1f}%)</span>
                    </div>
                    <div class="distribution-bar-bg">
                        <div class="distribution-bar-fill" style="width: {percentage}%;"></div>
                    </div>
                </div>
                """
        else:
            cwe_markup = "<p style='color: var(--text-muted); font-size: 0.9rem;'>No CWE mappings detected.</p>"

        owasp_markup = ""
        if owasp_counts:
            for cat, count in sorted(owasp_counts.items(), key=lambda x: x[1], reverse=True):
                percentage = (count / total_findings * 100.0) if total_findings > 0 else 0.0
                owasp_markup += f"""
                <div class="distribution-bar-container">
                    <div class="distribution-label">
                        <span>{cat}</span>
                        <span>{count} find(s) ({percentage:.1f}%)</span>
                    </div>
                    <div class="distribution-bar-bg">
                        <div class="distribution-bar-fill" style="width: {percentage}%;"></div>
                    </div>
                </div>
                """
        else:
            owasp_markup = "<p style='color: var(--text-muted); font-size: 0.9rem;'>No OWASP mappings detected.</p>"

        confidence_markup = ""
        for range_lbl, count in confidence_counts.items():
            percentage = (count / total_findings * 100.0) if total_findings > 0 else 0.0
            confidence_markup += f"""
            <div class="distribution-bar-container">
                <div class="distribution-label">
                    <span>{range_lbl}</span>
                    <span>{count} find(s) ({percentage:.1f}%)</span>
                </div>
                <div class="distribution-bar-bg">
                    <div class="distribution-bar-fill" style="width: {percentage}%;"></div>
                </div>
            </div>
            """

        findings_html = ""
        for idx, f in enumerate(findings, start=1):
            cvss_score, cvss_vector = self._estimate_cvss(f.severity)
            c_score = f.cvss_estimate if f.cvss_estimate is not None else cvss_score
            c_vector = f.cvss_vector if f.cvss_vector is not None else cvss_vector
            severity_class = f.severity.lower()

            patch_html = ""
            if f.generated_patch:
                patch_lines = []
                for line in f.generated_patch.splitlines():
                    escaped_line = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                    if escaped_line.startswith("+") and not escaped_line.startswith("+++"):
                        patch_lines.append(f"<span class='diff-added'>{escaped_line}</span>")
                    elif escaped_line.startswith("-") and not escaped_line.startswith("---"):
                        patch_lines.append(f"<span class='diff-removed'>{escaped_line}</span>")
                    elif escaped_line.startswith("@@"):
                        patch_lines.append(f"<span class='diff-header'>{escaped_line}</span>")
                    else:
                        patch_lines.append(escaped_line)
                patch_html = "\n".join(patch_lines)

            findings_html += f"""
            <div class="finding-card {severity_class}">
                <div class="finding-header">
                    <span class="finding-title">{idx}. {f.title}</span>
                    <span class="badge {severity_class}">{f.severity}</span>
                </div>
                <div class="finding-meta">
                    <div><strong>CWE:</strong> {f.cwe or 'N/A'}</div>
                    <div><strong>OWASP:</strong> {f.owasp or 'N/A'}</div>
                    <div><strong>Confidence:</strong> {f.confidence_score}/100</div>
                    <div><strong>CVSS Score:</strong> {c_score} <span class="vector">({c_vector})</span></div>
                </div>
                <div class="finding-body">
                    <p><strong>Description:</strong> {f.description}</p>
                    <p><strong>Impact:</strong> {f.impact}</p>
                    <div class="evidence-block">
                        <strong>Evidence:</strong>
                        <pre><code>{f.evidence}</code></pre>
                    </div>
                    <p><strong>Reproduction Notes:</strong> {f.reproduction_notes or 'N/A'}</p>
                    <p><strong>Remediation:</strong> {f.remediation}</p>
                    
                    {f"<p><strong>AI Analysis:</strong> {f.ai_analysis}</p>" if f.ai_analysis else ""}
                    {f"<p><strong>Secure Alternative:</strong> {f.secure_alternative}</p>" if f.secure_alternative else ""}
                    
                    {f'''
                    <div class="evidence-block">
                        <strong>Suggested Secure Version:</strong>
                        <pre><code>{f.suggested_fix.strip()}</code></pre>
                    </div>
                    ''' if f.suggested_fix else ""}
                    
                    {f'''
                    <div class="diff-block">
                        <strong>Generated Secure Patch:</strong>
                        <pre><code>{patch_html}</code></pre>
                    </div>
                    ''' if patch_html else ""}
                </div>
            </div>
            """

        html_template = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>HexStrike Security Audit Report</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&family=Plus+Jakarta+Sans:wght@300;400;500;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-dark: #0f172a;
            --bg-card: #1e293b;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --border-color: #334155;
            
            --critical: #f43f5e;
            --high: #f97316;
            --medium: #eab308;
            --low: #3b82f6;
            --info: #10b981;
        }}
        
        body {{
            font-family: 'Plus Jakarta Sans', sans-serif;
            background-color: var(--bg-dark);
            color: var(--text-main);
            margin: 0;
            padding: 40px 20px;
            display: flex;
            justify-content: center;
        }}
        
        .container {{
            max-width: 1100px;
            width: 100%;
        }}
        
        header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 2px solid var(--border-color);
            padding-bottom: 20px;
            margin-bottom: 40px;
        }}
        
        h1 {{
            font-family: 'Outfit', sans-serif;
            font-size: 2.5rem;
            font-weight: 800;
            background: linear-gradient(to right, #a855f7, #6366f1);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin: 0;
        }}
        
        .timestamp {{
            color: var(--text-muted);
            font-size: 0.9rem;
        }}
        
        .grid-dashboard {{
            display: grid;
            grid-template-columns: 2fr 1fr;
            gap: 30px;
            margin-bottom: 40px;
        }}
        
        .summary-card, .stats-card {{
            background-color: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 16px;
            padding: 30px;
            box-shadow: 0 10px 15px -3px rgba(0,0,0,0.3);
        }}
        
        .summary-card h2, .stats-card h2 {{
            font-family: 'Outfit', sans-serif;
            margin-top: 0;
            color: #a855f7;
            font-size: 1.5rem;
        }}
        
        .risk-gauge {{
            display: flex;
            align-items: center;
            gap: 20px;
            margin-top: 20px;
        }}
        
        .risk-number {{
            font-size: 3.5rem;
            font-weight: 800;
            font-family: 'Outfit', sans-serif;
            color: var(--critical);
        }}
        
        .risk-label {{
            font-size: 1.1rem;
            color: var(--text-muted);
        }}
        
        .stats-list {{
            list-style: none;
            padding: 0;
            margin: 20px 0 0 0;
        }}
        
        .stats-item {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 10px 0;
            border-bottom: 1px solid rgba(255,255,255,0.05);
        }}
        
        .stats-item:last-child {{
            border-bottom: none;
        }}
        
        .badge {{
            padding: 6px 12px;
            border-radius: 8px;
            font-weight: 600;
            font-size: 0.8rem;
            text-transform: uppercase;
        }}
        
        .badge.critical {{ background-color: rgba(244,63,94,0.2); color: var(--critical); border: 1px solid var(--critical); }}
        .badge.high {{ background-color: rgba(249,115,22,0.2); color: var(--high); border: 1px solid var(--high); }}
        .badge.medium {{ background-color: rgba(234,179,8,0.2); color: var(--medium); border: 1px solid var(--medium); }}
        .badge.low {{ background-color: rgba(59,130,246,0.2); color: var(--low); border: 1px solid var(--low); }}
        .badge.informational {{ background-color: rgba(16,185,129,0.2); color: var(--info); border: 1px solid var(--info); }}
        
        .finding-card {{
            background-color: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 16px;
            padding: 30px;
            margin-bottom: 30px;
            box-shadow: 0 10px 15px -3px rgba(0,0,0,0.3);
            border-left: 6px solid var(--border-color);
            transition: transform 0.2s ease;
        }}
        
        .finding-card:hover {{
            transform: translateY(-2px);
        }}
        
        .finding-card.critical {{ border-left-color: var(--critical); }}
        .finding-card.high {{ border-left-color: var(--high); }}
        .finding-card.medium {{ border-left-color: var(--medium); }}
        .finding-card.low {{ border-left-color: var(--low); }}
        .finding-card.informational {{ border-left-color: var(--info); }}
        
        .finding-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
        }}
        
        .finding-title {{
            font-family: 'Outfit', sans-serif;
            font-size: 1.4rem;
            font-weight: 700;
        }}
        
        .finding-meta {{
            display: flex;
            gap: 20px;
            font-size: 0.85rem;
            color: var(--text-muted);
            border-bottom: 1px solid rgba(255,255,255,0.05);
            padding-bottom: 15px;
            margin-bottom: 20px;
        }}
        
        .finding-meta div {{
            background: rgba(255,255,255,0.02);
            padding: 4px 10px;
            border-radius: 6px;
            border: 1px solid rgba(255,255,255,0.05);
        }}
        
        .finding-meta strong {{
            color: var(--text-main);
        }}
        
        .finding-meta .vector {{
            color: var(--text-muted);
            font-family: monospace;
        }}
        
        .evidence-block pre {{
            background-color: #0b0f19;
            border: 1px solid var(--border-color);
            border-radius: 8px;
            padding: 15px;
            overflow-x: auto;
            color: #38bdf8;
            font-family: monospace;
            font-size: 0.9rem;
            margin-top: 5px;
        }}
        
        .diff-block pre {{
            background-color: #020617;
            border: 1px solid var(--border-color);
            border-radius: 8px;
            padding: 15px;
            overflow-x: auto;
            color: #f8fafc;
            font-family: monospace;
            font-size: 0.9rem;
            margin-top: 5px;
        }}
        
        .diff-added {{ color: #4ade80; }}
        .diff-removed {{ color: #f87171; }}
        .diff-header {{ color: #818cf8; }}
        
        .finding-body p {{
            line-height: 1.6;
            margin: 10px 0;
        }}

        .metrics-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 30px;
            margin-bottom: 40px;
        }}
        
        .metric-card {{
            background-color: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 16px;
            padding: 25px;
            box-shadow: 0 10px 15px -3px rgba(0,0,0,0.3);
        }}
        
        .metric-card h3 {{
            font-family: 'Outfit', sans-serif;
            margin-top: 0;
            color: #a855f7;
            font-size: 1.25rem;
            border-bottom: 1px solid rgba(255,255,255,0.05);
            padding-bottom: 10px;
            margin-bottom: 15px;
        }}

        .distribution-bar-container {{
            margin-bottom: 12px;
        }}

        .distribution-label {{
            display: flex;
            justify-content: space-between;
            font-size: 0.85rem;
            margin-bottom: 4px;
        }}

        .distribution-bar-bg {{
            background-color: rgba(255,255,255,0.1);
            border-radius: 4px;
            height: 8px;
            width: 100%;
            overflow: hidden;
        }}

        .distribution-bar-fill {{
            height: 100%;
            border-radius: 4px;
            background: linear-gradient(to right, #6366f1, #a855f7);
        }}

        .fix-rate-gauge {{
            text-align: center;
            padding: 10px 0;
        }}

        .fix-rate-value {{
            font-size: 3rem;
            font-weight: 800;
            font-family: 'Outfit', sans-serif;
            background: linear-gradient(to right, #10b981, #3b82f6);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}

        .benchmark-info {{
            font-size: 0.85rem;
            color: var(--text-muted);
            margin-top: 15px;
            line-height: 1.5;
        }}

        .benchmark-info strong {{
            color: var(--text-main);
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <div>
                <h1>HexStrike Security Audit</h1>
                <p class="timestamp">Generated on: {datetime.now(UTC).strftime('%Y-%m-%d %H:%M:%S UTC')}</p>
            </div>
            <div>
                <span class="badge critical">Security Scan Report</span>
            </div>
        </header>
        
        <div class="grid-dashboard">
            <div class="summary-card">
                <h2>Executive Summary</h2>
                <p>{summary}</p>
                <div class="risk-gauge">
                    <div class="risk-number">{risk_score}</div>
                    <div>
                        <div class="risk-label">Overall Risk Score</div>
                        <div style="color: var(--text-muted); font-size: 0.85rem;">Based on finding weights</div>
                    </div>
                </div>
            </div>
            <div class="stats-card">
                <h2>Vulnerability Counts</h2>
                <ul class="stats-list">
                    <li class="stats-item"><span>Critical</span> <span class="badge critical">{counts['Critical']}</span></li>
                    <li class="stats-item"><span>High</span> <span class="badge high">{counts['High']}</span></li>
                    <li class="stats-item"><span>Medium</span> <span class="badge medium">{counts['Medium']}</span></li>
                    <li class="stats-item"><span>Low</span> <span class="badge low">{counts['Low']}</span></li>
                    <li class="stats-item"><span>Informational</span> <span class="badge informational">{counts['Informational']}</span></li>
                </ul>
            </div>
        </div>

        <div class="metrics-grid">
            <div class="metric-card">
                <h3>CWE & OWASP Distributions</h3>
                <h4 style="margin: 10px 0 5px 0; font-size: 0.9rem; color: var(--text-muted);">CWE Distributions</h4>
                {cwe_markup}
                <h4 style="margin: 20px 0 5px 0; font-size: 0.9rem; color: var(--text-muted);">OWASP Distributions</h4>
                {owasp_markup}
            </div>
            <div class="metric-card">
                <h3>Confidence & Performance</h3>
                <h4 style="margin: 10px 0 5px 0; font-size: 0.9rem; color: var(--text-muted);">Confidence Distribution</h4>
                {confidence_markup}
                <h4 style="margin: 20px 0 5px 0; font-size: 0.9rem; color: var(--text-muted);">Performance Benchmark</h4>
                <div class="benchmark-info">
                    <div>Scan Time: <strong>{scan_duration_ms:.2f} ms</strong></div>
                    <div>Memory Growth: <strong>{scan_memory_mb:.2f} MB</strong></div>
                    <div>Peak Memory: <strong>{peak_memory_mb:.2f} MB</strong></div>
                </div>
            </div>
            <div class="metric-card">
                <h3>AI Patch Validation</h3>
                <div class="fix-rate-gauge">
                    <div class="fix-rate-value">{fix_rate:.1f}%</div>
                    <div style="color: var(--text-muted); font-size: 0.9rem; margin-top: 5px;">Patch Success Rate</div>
                </div>
                <div class="benchmark-info" style="margin-top: 20px; border-top: 1px solid rgba(255,255,255,0.05); padding-top: 15px;">
                    <div>Total Patches Generated: <strong>{total_patches}</strong></div>
                    <div>Validated & Accepted: <strong style="color: var(--info);">{valid_patches}</strong></div>
                    <div>Rejected (Unsafe/Invalid): <strong style="color: var(--critical);">{total_patches - valid_patches}</strong></div>
                </div>
            </div>
        </div>
        
        <h2>Findings</h2>
        <div class="findings-list">
            {findings_html if findings_html else '<p>No vulnerability findings recorded.</p>'}
        </div>
    </div>
</body>
</html>
"""
        return html_template

    def _generate_sarif(self, findings: list[SecurityAuditFinding]) -> str:
        rules_map = {}
        results = []

        for f in findings:
            rule_id = f.cwe or "CWE-Unknown"
            if rule_id not in rules_map:
                rules_map[rule_id] = {
                    "id": rule_id,
                    "name": f.title,
                    "shortDescription": {
                        "text": f.title
                    },
                    "fullDescription": {
                        "text": f.description
                    },
                    "defaultConfiguration": {
                        "level": "error" if f.severity in ("Critical", "High") else "warning"
                    }
                }

            line_no = 1
            file_uri = f.source_file or "unknown"
            if f.evidence:
                parts = f.evidence.split(":")
                for i, part in enumerate(parts):
                    if part.strip().isdigit():
                        line_no = int(part.strip())
                        file_uri = ":".join(parts[:i]).strip()
                        break

            try:
                p = Path(file_uri)
                if p.is_absolute():
                    file_uri = p.as_uri()
                else:
                    file_uri = p.as_posix()
            except Exception:
                pass

            result = {
                "ruleId": rule_id,
                "message": {
                    "text": f"{f.title}: {f.description}\nImpact: {f.impact}\nRemediation: {f.remediation}"
                },
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {
                                "uri": file_uri
                            },
                            "region": {
                                "startLine": line_no
                            }
                        }
                    }
                ]
            }
            results.append(result)

        sarif_data = {
            "$schema": "https://schemastore.azurewebsites.net/schemas/json/sarif-2.1.0-rtm.5.json",
            "version": "2.1.0",
            "runs": [
                {
                  "tool": {
                    "driver": {
                      "name": "HexStrike-AI",
                      "semanticVersion": "1.0.0",
                      "rules": list(rules_map.values())
                    }
                  },
                  "results": results
                }
            ]
        }
        return json.dumps(sarif_data, indent=2)
