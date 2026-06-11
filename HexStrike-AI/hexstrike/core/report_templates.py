"""Report templates for generating HackerOne, Bugcrowd, Executive Summary, and Technical reports."""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from jinja2 import Template
from sqlalchemy.orm import Session

from hexstrike.core.config import get_settings
from hexstrike.core.models import Finding, Project, ProjectIntake, Report, Workspace

logger = logging.getLogger(__name__)

REPORT_TEMPLATES = ["executive_summary", "technical", "hackerone", "bugcrowd"]


class TemplateReporter:
    """Generates reports using pre-defined templates for different audiences and platforms."""

    def __init__(self, db: Session, project_id: str) -> None:
        self.db = db
        self.project_id = project_id
        self.project = db.query(Project).filter(Project.id == project_id).first()
        if not self.project:
            raise ValueError(f"Project with ID {project_id} not found.")

        self.workspaces: list[Workspace] = self.project.workspaces
        self.findings: list[Finding] = []
        for ws in self.workspaces:
            self.findings.extend(ws.findings)

        # Sort findings by severity (CRITICAL first)
        severity_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}
        self.findings.sort(key=lambda f: severity_order.get(f.severity, 5))

        self.severity_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFO": 0}
        for f in self.findings:
            sev = f.severity.upper()
            if sev in self.severity_counts:
                self.severity_counts[sev] += 1

        # Load intake data if available
        self.intake = db.query(ProjectIntake).filter(ProjectIntake.project_id == project_id).first()

    def generate(self, template_name: str, file_format: str = "MARKDOWN") -> str:
        """Generate a report using the specified template."""
        if template_name not in REPORT_TEMPLATES:
            raise ValueError(f"Unknown template: {template_name}. Available: {REPORT_TEMPLATES}")

        settings = get_settings()
        out_dir = Path(settings.reports_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        ext = "md" if file_format.upper() in ("MARKDOWN", "MD") else file_format.lower()
        filename = f"{template_name}_{self.project.name.lower().replace(' ', '_')}_{self.project_id[:8]}_{int(time.time())}.{ext}"
        file_path = out_dir / filename

        generators = {
            "executive_summary": self._generate_executive_summary,
            "technical": self._generate_technical_report,
            "hackerone": self._generate_hackerone_report,
            "bugcrowd": self._generate_bugcrowd_report,
        }

        content = generators[template_name]()

        if file_format.upper() == "HTML":
            content = self._wrap_html(content, template_name)

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)

        # Register in database
        report = Report(
            project_id=self.project_id,
            title=f"{template_name.replace('_', ' ').title()} - {self.project.name}",
            summary=f"Generated {template_name} report with {len(self.findings)} findings.",
            format=file_format.upper(),
            template=template_name,
            path=str(file_path),
        )
        self.db.add(report)
        self.db.commit()

        logger.info("Template report generated: %s -> %s", template_name, file_path)
        return str(file_path)

    # ------------------------------------------------------------------
    # Executive Summary
    # ------------------------------------------------------------------

    def _generate_executive_summary(self) -> str:
        """Generate an executive summary suitable for C-level stakeholders."""
        total = len(self.findings)
        critical_high = self.severity_counts["CRITICAL"] + self.severity_counts["HIGH"]

        risk_rating = "LOW"
        if self.severity_counts["CRITICAL"] > 0:
            risk_rating = "CRITICAL"
        elif self.severity_counts["HIGH"] > 0:
            risk_rating = "HIGH"
        elif self.severity_counts["MEDIUM"] > 0:
            risk_rating = "MEDIUM"

        md = f"""# Executive Summary
## {self.project.name}

**Report Date:** {datetime.utcnow().strftime('%B %d, %Y')}
**Overall Risk Rating:** {risk_rating}
**Total Findings:** {total}

---

## Scope

"""
        if self.intake:
            md += f"**Target:** {self.intake.target_url or 'N/A'}\n"
            md += f"**Program:** {self.intake.program_name or 'N/A'}\n"
            md += f"**Platform:** {self.intake.platform or 'Custom'}\n\n"
            if self.intake.scope_rules:
                md += "### In-Scope Assets\n"
                for rule in self.intake.scope_rules:
                    icon = "✅" if rule.rule_type == "IN_SCOPE" else "❌"
                    md += f"- {icon} **{rule.asset_type}:** {rule.asset_value}\n"
                md += "\n"
        else:
            md += f"Workspaces assessed: {len(self.workspaces)}\n\n"

        md += f"""---

## Risk Overview

| Severity | Count |
|----------|-------|
| Critical | {self.severity_counts['CRITICAL']} |
| High     | {self.severity_counts['HIGH']} |
| Medium   | {self.severity_counts['MEDIUM']} |
| Low      | {self.severity_counts['LOW']} |
| Info     | {self.severity_counts['INFO']} |

**Critical + High findings requiring immediate attention:** {critical_high}

---

## Key Findings

"""
        for f in self.findings[:5]:  # Top 5 findings only
            md += f"### [{f.severity}] {f.title}\n"
            md += f"**Impact:** {f.impact or f.description or 'See technical report for details.'}\n\n"

        md += """---

## Recommendations

"""
        if critical_high > 0:
            md += "1. **Immediate Action Required** — Address all Critical and High severity findings before production deployment.\n"
        md += "2. **Remediation Tracking** — Track all findings through to resolution using the platform's status workflow.\n"
        md += "3. **Re-assessment** — Schedule follow-up testing after remediation to verify fixes.\n"
        md += "4. **Security Training** — Consider developer security awareness training for recurring vulnerability patterns.\n"

        return md

    # ------------------------------------------------------------------
    # Technical Report
    # ------------------------------------------------------------------

    def _generate_technical_report(self) -> str:
        """Generate a detailed technical report with reproduction steps and evidence."""
        md = f"""# Technical Security Assessment Report
## {self.project.name}

**Generated:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}
**Project ID:** {self.project_id}
**Workspaces Assessed:** {len(self.workspaces)}
**Total Findings:** {len(self.findings)}

---

## Table of Contents

"""
        for i, f in enumerate(self.findings, 1):
            md += f"{i}. [{f.severity}] {f.title}\n"

        md += "\n---\n\n"

        # Scope section
        md += "## Assessment Scope\n\n"
        if self.intake:
            md += f"- **Target URL:** {self.intake.target_url or 'N/A'}\n"
            md += f"- **Target Type:** {self.intake.target_type or 'N/A'}\n"
            md += f"- **Program:** {self.intake.program_name or 'N/A'}\n\n"

            if self.intake.rules_of_engagement:
                md += "### Rules of Engagement\n\n"
                for roe in self.intake.rules_of_engagement:
                    md += f"- **{roe.category}:** {roe.rule_text}\n"
                md += "\n"
        else:
            for ws in self.workspaces:
                md += f"- **{ws.name}** — {ws.description or ws.path or 'No description'}\n"
            md += "\n"

        md += "---\n\n## Detailed Findings\n\n"

        if not self.findings:
            md += "*No findings identified during this assessment.*\n"
        else:
            for i, f in enumerate(self.findings, 1):
                md += f"### {i}. [{f.severity}] {f.title}\n\n"
                md += f"| Field | Value |\n|-------|-------|\n"
                md += f"| **Severity** | {f.severity} |\n"
                md += f"| **CVSS Score** | {f.cvss_score if f.cvss_score is not None else 'N/A'} |\n"
                md += f"| **Status** | {f.status} |\n"
                md += f"| **Assigned To** | {f.assigned_to or 'Unassigned'} |\n"
                tags = f.get_tags()
                md += f"| **Tags** | {', '.join(tags) if tags else 'None'} |\n\n"

                md += f"**Description:**\n{f.description or 'No description provided.'}\n\n"

                if f.reproduction_steps:
                    md += f"**Reproduction Steps:**\n{f.reproduction_steps}\n\n"

                if f.impact:
                    md += f"**Impact:**\n{f.impact}\n\n"

                if f.remediation:
                    md += f"**Remediation:**\n{f.remediation}\n\n"
                elif f.mitigation:
                    md += f"**Mitigation:**\n{f.mitigation}\n\n"

                # Evidence
                if f.evidences:
                    md += "**Evidence:**\n\n"
                    for ev in f.evidences:
                        md += f"- **{ev.name}** ({ev.type})"
                        if ev.notes:
                            md += f" — {ev.notes}"
                        md += "\n"
                        if ev.content and ev.type in ("log", "http_request", "http_response", "code_snippet"):
                            md += f"```\n{ev.content}\n```\n"
                    md += "\n"

                md += "---\n\n"

        return md

    # ------------------------------------------------------------------
    # HackerOne-Style Report
    # ------------------------------------------------------------------

    def _generate_hackerone_report(self) -> str:
        """Generate a report formatted in HackerOne submission style."""
        md = ""
        for f in self.findings:
            cvss = f"CVSS: {f.cvss_score}" if f.cvss_score is not None else ""
            md += f"""# {f.title}

## Summary

**Severity:** {f.severity} {cvss}
**Weakness:** {', '.join(f.get_tags()) if f.get_tags() else 'N/A'}

{f.description or 'No description provided.'}

## Steps To Reproduce

{f.reproduction_steps or '1. Navigate to the target application.\n2. [Steps not yet documented]'}

## Impact

{f.impact or 'An attacker could exploit this vulnerability to compromise the target system.'}

## Supporting Material/References

"""
            if f.evidences:
                for ev in f.evidences:
                    if ev.type == "screenshot":
                        md += f"- [Screenshot: {ev.name}]({ev.file_path or '#'})\n"
                    elif ev.content:
                        md += f"- {ev.name}:\n```\n{ev.content}\n```\n"
                    else:
                        md += f"- {ev.name} ({ev.type})\n"
            else:
                md += "- No supporting evidence attached.\n"

            md += f"""
## Suggested Fix

{f.remediation or f.mitigation or 'No remediation steps specified.'}

---

"""
        return md

    # ------------------------------------------------------------------
    # Bugcrowd-Style Report
    # ------------------------------------------------------------------

    def _generate_bugcrowd_report(self) -> str:
        """Generate a report formatted in Bugcrowd submission style."""
        md = ""
        for f in self.findings:
            # Bugcrowd uses P1-P5 priority ratings
            priority_map = {"CRITICAL": "P1", "HIGH": "P2", "MEDIUM": "P3", "LOW": "P4", "INFO": "P5"}
            priority = priority_map.get(f.severity, "P5")

            md += f"""# {f.title}

**Priority:** {priority} ({f.severity})
**Vulnerability Type:** {', '.join(f.get_tags()) if f.get_tags() else 'General Security Issue'}
**URL / Location:** {self.intake.target_url if self.intake else 'N/A'}

---

## Description

{f.description or 'No description provided.'}

## Proof of Concept

{f.reproduction_steps or 'Steps to reproduce not yet documented.'}

"""
            if f.evidences:
                md += "### Evidence\n\n"
                for ev in f.evidences:
                    if ev.type == "screenshot":
                        md += f"![{ev.name}]({ev.file_path or '#'})\n\n"
                    elif ev.content:
                        md += f"**{ev.name}:**\n```\n{ev.content}\n```\n\n"
                    else:
                        md += f"- {ev.name} ({ev.type})\n"

            md += f"""## Impact

{f.impact or 'Impact assessment not yet documented.'}

## Remediation

{f.remediation or f.mitigation or 'No remediation steps specified.'}

## Additional Information

- **CVSS Score:** {f.cvss_score if f.cvss_score is not None else 'Not assessed'}
- **Status:** {f.status}
- **Assigned To:** {f.assigned_to or 'Unassigned'}

---

"""
        return md

    # ------------------------------------------------------------------
    # HTML wrapper
    # ------------------------------------------------------------------

    def _wrap_html(self, markdown_content: str, template_name: str) -> str:
        """Wrap markdown content in a styled HTML document."""
        # Simple markdown-to-HTML conversion for key elements
        import re

        html_body = markdown_content
        # Headers
        html_body = re.sub(r'^### (.+)$', r'<h3>\1</h3>', html_body, flags=re.MULTILINE)
        html_body = re.sub(r'^## (.+)$', r'<h2>\1</h2>', html_body, flags=re.MULTILINE)
        html_body = re.sub(r'^# (.+)$', r'<h1>\1</h1>', html_body, flags=re.MULTILINE)
        # Bold
        html_body = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html_body)
        # Code blocks
        html_body = re.sub(r'```\n(.*?)\n```', r'<pre><code>\1</code></pre>', html_body, flags=re.DOTALL)
        # Horizontal rules
        html_body = re.sub(r'^---$', r'<hr>', html_body, flags=re.MULTILINE)
        # Line breaks
        html_body = html_body.replace('\n', '<br>\n')
        # Tables (basic)
        html_body = re.sub(r'\|----.*?\|', '', html_body)

        title = f"{template_name.replace('_', ' ').title()} - {self.project.name}"

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #0b0c10;
            color: #c5c6c7;
            margin: 0;
            padding: 40px;
        }}
        .container {{
            max-width: 900px;
            margin: 0 auto;
            background: #1f2833;
            padding: 40px;
            border-radius: 12px;
            border: 1px solid #333;
            box-shadow: 0 4px 20px rgba(0,0,0,0.5);
        }}
        h1 {{ color: #ffffff; border-bottom: 2px solid #880000; padding-bottom: 15px; font-size: 2em; }}
        h2 {{ color: #ff0000; border-bottom: 1px solid #444; padding-bottom: 8px; margin-top: 30px; }}
        h3 {{ color: #ff4444; margin-top: 20px; }}
        hr {{ border: none; border-top: 1px solid #333; margin: 30px 0; }}
        pre {{ background: #0b0c10; padding: 15px; border-radius: 4px; overflow-x: auto; font-family: monospace; font-size: 0.85em; color: #45f3ff; border: 1px solid #333; }}
        code {{ font-family: monospace; }}
        strong {{ color: #ffffff; }}
        table {{ border-collapse: collapse; width: 100%; margin: 10px 0; }}
        th, td {{ border: 1px solid #333; padding: 8px 12px; text-align: left; }}
        th {{ background: #880000; color: white; }}
    </style>
</head>
<body>
    <div class="container">
        {html_body}
    </div>
</body>
</html>"""
