"""Reporting system that compiles Markdown, HTML, JSON, and PDF reports for projects."""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from jinja2 import Template
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from hexstrike.core.config import get_settings
from hexstrike.core.models import Finding, Project, Report, Workspace

logger = logging.getLogger(__name__)

# Modern reddish hacker theme colors for PDF/HTML
THEME_PRIMARY = "#880000"  # BLOOD RED
THEME_SECONDARY = "#cc0000"  # CRIMSON
THEME_DARK = "#121212"  # CYBER DARK
THEME_LIGHT = "#f5f5f5"


def generate_svg_chart(severity_counts: dict[str, int]) -> str:
    """Generate an SVG bar chart for vulnerabilities by severity."""
    max_val = max(severity_counts.values()) if severity_counts and max(severity_counts.values()) > 0 else 1
    svg_width = 400
    svg_height = 160
    bar_width = 40
    spacing = 30
    x_offset = 50
    y_offset = 120

    colors_map = {
        "CRITICAL": "#880000",  # Dark blood red
        "HIGH": "#ff0000",      # Hacker red
        "MEDIUM": "#ffaa00",    # Orange
        "LOW": "#ffea00",       # Yellow
        "INFO": "#00aaff",      # Cyan
    }

    svg = f'<svg width="{svg_width}" height="{svg_height}" xmlns="http://www.w3.org/2000/svg" style="background:#1e1e1e; border-radius:8px; padding:10px;">\n'
    svg += '  <text x="20" y="25" fill="#ffffff" font-family="monospace" font-size="14" font-weight="bold">Findings by Severity</text>\n'

    # X and Y Axes
    svg += f'  <line x1="{x_offset}" y1="30" x2="{x_offset}" y2="{y_offset}" stroke="#444444" stroke-width="1" />\n'
    svg += f'  <line x1="{x_offset}" y1="{y_offset}" x2="{svg_width - 20}" y2="{y_offset}" stroke="#444444" stroke-width="1" />\n'

    for i, (severity, count) in enumerate(severity_counts.items()):
        col = colors_map.get(severity, "#aaaaaa")
        # Calculate bar height (max height is 80px)
        bar_height = (count / max_val) * 80
        x = x_offset + spacing + i * (bar_width + spacing)
        y = y_offset - bar_height

        # Draw bar
        svg += f'  <rect x="{x}" y="{y}" width="{bar_width}" height="{bar_height}" fill="{col}" rx="4" />\n'
        # Label severity
        svg += f'  <text x="{x + bar_width/2}" y="{y_offset + 20}" fill="#888888" font-family="monospace" font-size="9" text-anchor="middle">{severity}</text>\n'
        # Label count
        svg += f'  <text x="{x + bar_width/2}" y="{y - 5}" fill="#ffffff" font-family="monospace" font-size="10" text-anchor="middle" font-weight="bold">{count}</text>\n'

    svg += "</svg>"
    return svg


class ProjectReporter:
    """Compiles reports from project metadata, workspaces, and findings."""

    def __init__(self, db: Session, project_id: str) -> None:
        self.db = db
        self.project_id = project_id
        self.project = db.query(Project).filter(Project.id == project_id).first()
        if not self.project:
            raise ValueError(f"Project with ID {project_id} not found.")

        # Gather stats
        self.workspaces: list[Workspace] = self.project.workspaces
        self.findings: list[Finding] = []
        for ws in self.workspaces:
            self.findings.extend(ws.findings)

        self.severity_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFO": 0}
        for f in self.findings:
            sev = f.severity.upper()
            if sev in self.severity_counts:
                self.severity_counts[sev] += 1
            else:
                self.severity_counts["INFO"] += 1

    def generate(self, file_format: str) -> str:
        """Generate a report in the specified format (JSON, MARKDOWN, HTML, PDF)."""
        settings = get_settings()
        out_dir = Path(settings.reports_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        filename = f"report_{self.project.name.lower().replace(' ', '_')}_{self.project_id[:8]}_{int(time.time())}.{file_format.lower()}"
        file_path = out_dir / filename

        fmt_upper = file_format.upper()
        if fmt_upper == "JSON":
            self._write_json(file_path)
        elif fmt_upper == "MARKDOWN" or fmt_upper == "MD":
            self._write_markdown(file_path)
        elif fmt_upper == "HTML":
            self._write_html(file_path)
        elif fmt_upper == "PDF":
            self._write_pdf(file_path)
        else:
            raise ValueError(f"Unsupported report format: {file_format}")

        # Register report reference in database
        report = Report(
            project_id=self.project_id,
            title=f"Security Assessment Report - {self.project.name}",
            summary=f"Automated security report compiling {len(self.findings)} findings.",
            format=fmt_upper,
            path=str(file_path),
        )
        self.db.add(report)
        self.db.commit()

        logger.info("Report generated successfully: %s", file_path)
        return str(file_path)

    def _write_json(self, file_path: Path) -> None:
        """Compile report structure to JSON file."""
        report_data = {
            "project": self.project.to_dict(),
            "workspaces": [ws.to_dict() for ws in self.workspaces],
            "severity_counts": self.severity_counts,
            "findings": [
                {
                    **f.to_dict(),
                    "evidence": [e.to_dict() for e in f.evidences],
                }
                for f in self.findings
            ],
            "timestamp": datetime.utcnow().isoformat(),
        }
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(report_data, f, indent=2)

    def _write_markdown(self, file_path: Path) -> None:
        """Compile report structure to Markdown file."""
        chart_svg = generate_svg_chart(self.severity_counts)
        md = f"""# Security Assessment Report: {self.project.name}

Generated on: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}
Project ID: {self.project.id}

## Executive Summary
This report summarizes the security assessment campaigns conducted under the project **{self.project.name}**. 
In total, {len(self.findings)} vulnerability findings were discovered across {len(self.workspaces)} active workspaces.

### Vulnerability Breakdown
- **Critical:** {self.severity_counts['CRITICAL']}
- **High:** {self.severity_counts['HIGH']}
- **Medium:** {self.severity_counts['MEDIUM']}
- **Low:** {self.severity_counts['LOW']}
- **Info:** {self.severity_counts['INFO']}

{chart_svg}

---

## Findings Details
"""
        if not self.findings:
            md += "\n*No findings identified in this campaign.*\n"
        else:
            for f in self.findings:
                md += f"""
### 🚨 [{f.severity}] {f.title}
- **Status:** {f.status}
- **Workspace:** {f.workspace.name}
- **Created:** {f.created_at.strftime('%Y-%m-%d %H:%M') if f.created_at else 'N/A'}

#### Description
{f.description or "No description provided."}

#### Mitigation
{f.mitigation or "No mitigation steps specified."}

"""
                if f.evidences:
                    md += "#### Evidence Attachments\n"
                    for ev in f.evidences:
                        md += f"- **{ev.name}** ({ev.type})\n"
                        if ev.type == "log" or ev.type == "http_request":
                            md += f"```\n{ev.content}\n```\n"

        with open(file_path, "w", encoding="utf-8") as f_out:
            f_out.write(md)

    def _write_html(self, file_path: Path) -> None:
        """Compile report structure to HTML using a premium Jinja2 template."""
        chart_svg = generate_svg_chart(self.severity_counts)
        html_template = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Security Assessment Report - {{ project.name }}</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #0b0c10;
            color: #c5c6c7;
            margin: 0;
            padding: 40px;
        }
        .container {
            max-width: 900px;
            margin: 0 auto;
            background: #1f2833;
            padding: 30px;
            border-radius: 12px;
            border: 1px solid #1f2833;
            box-shadow: 0 4px 20px rgba(0,0,0,0.5);
        }
        h1, h2, h3 {
            color: #ffffff;
        }
        h1 {
            border-bottom: 2px solid #880000;
            padding-bottom: 15px;
            font-size: 2.2em;
        }
        h2 {
            color: #ff0000;
            border-bottom: 1px solid #444;
            padding-bottom: 8px;
            margin-top: 40px;
        }
        .meta {
            font-size: 0.9em;
            color: #666;
            margin-bottom: 30px;
        }
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            gap: 15px;
            margin-bottom: 30px;
        }
        .stat-card {
            background: #0f1115;
            padding: 15px;
            border-radius: 8px;
            text-align: center;
            border-top: 4px solid #444;
        }
        .stat-card.critical { border-top-color: #880000; }
        .stat-card.high { border-top-color: #ff0000; }
        .stat-card.medium { border-top-color: #ffaa00; }
        .stat-card.low { border-top-color: #ffea00; }
        .stat-card.info { border-top-color: #00aaff; }
        
        .stat-num {
            font-size: 1.8em;
            font-weight: bold;
            color: #ffffff;
            margin-top: 5px;
        }
        .finding-card {
            background: #151a21;
            border-left: 5px solid #ff0000;
            padding: 20px;
            border-radius: 6px;
            margin-bottom: 20px;
        }
        .finding-card.critical { border-left-color: #880000; }
        .finding-card.high { border-left-color: #ff0000; }
        .finding-card.medium { border-left-color: #ffaa00; }
        .finding-card.low { border-left-color: #ffea00; }
        .finding-card.info { border-left-color: #00aaff; }
        
        .evidence-box {
            background: #0b0c10;
            padding: 15px;
            border-radius: 4px;
            overflow-x: auto;
            font-family: monospace;
            font-size: 0.85em;
            color: #45f3ff;
            border: 1px solid #333;
        }
        .chart-box {
            display: flex;
            justify-content: center;
            margin: 30px 0;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>Security Assessment Report: {{ project.name }}</h1>
        <div class="meta">
            Generated: {{ date_str }} UTC | Project ID: {{ project.id }}
        </div>
        
        <h2>Executive Summary</h2>
        <p>This report compiles security findings discovered during testing campaigns conducted on the <strong>{{ project.name }}</strong> platform.</p>
        
        <div class="stats-grid">
            <div class="stat-card critical"><div class="stat-label">Critical</div><div class="stat-num">{{ stats.CRITICAL }}</div></div>
            <div class="stat-card high"><div class="stat-label">High</div><div class="stat-num">{{ stats.HIGH }}</div></div>
            <div class="stat-card medium"><div class="stat-label">Medium</div><div class="stat-num">{{ stats.MEDIUM }}</div></div>
            <div class="stat-card low"><div class="stat-label">Low</div><div class="stat-num">{{ stats.LOW }}</div></div>
            <div class="stat-card info"><div class="stat-label">Info</div><div class="stat-num">{{ stats.INFO }}</div></div>
        </div>

        <div class="chart-box">
            {{ chart_svg | safe }}
        </div>

        <h2>Detailed Vulnerability Findings</h2>
        {% if not findings %}
            <p>No vulnerability findings recorded.</p>
        {% else %}
            {% for f in findings %}
                <div class="finding-card {{ f.severity.lower() }}">
                    <h3>[{{ f.severity }}] {{ f.title }}</h3>
                    <p><strong>Status:</strong> {{ f.status }} | <strong>Workspace:</strong> {{ f.workspace.name }}</p>
                    <p><strong>Description:</strong> {{ f.description }}</p>
                    {% if f.mitigation %}
                        <p><strong>Mitigation:</strong> {{ f.mitigation }}</p>
                    {% endif %}
                    
                    {% if f.evidences %}
                        <h4>Evidence Attachments:</h4>
                        {% for ev in f.evidences %}
                            <p><strong>{{ ev.name }}</strong> ({{ ev.type }}):</p>
                            <pre class="evidence-box">{{ ev.content }}</pre>
                        {% endfor %}
                    {% endif %}
                </div>
            {% endfor %}
        {% endif %}
    </div>
</body>
</html>
"""
        template = Template(html_template)
        rendered = template.render(
            project=self.project,
            findings=self.findings,
            stats=self.severity_counts,
            chart_svg=chart_svg,
            date_str=datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
        )
        with open(file_path, "w", encoding="utf-8") as f_out:
            f_out.write(rendered)

    def _write_pdf(self, file_path: Path) -> None:
        """Compile report structure to PDF using ReportLab."""
        doc = SimpleDocTemplate(
            str(file_path),
            pagesize=letter,
            rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40
        )
        styles = getSampleStyleSheet()

        # Custom paragraph styles
        title_style = ParagraphStyle(
            name="TitleStyle",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=22,
            textColor=colors.HexColor(THEME_PRIMARY),
            spaceAfter=20,
        )
        heading_style = ParagraphStyle(
            name="HeadingStyle",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=14,
            textColor=colors.HexColor(THEME_SECONDARY),
            spaceBefore=15,
            spaceAfter=10,
        )
        body_style = ParagraphStyle(
            name="BodyStyle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10.5,
            textColor=colors.HexColor("#333333"),
            spaceAfter=8,
            leading=14,
        )

        story = []
        story.append(Paragraph(f"Security Assessment: {self.project.name}", title_style))
        story.append(Paragraph(f"Generated on: {datetime.utcnow().strftime('%Y-%m-%d %H:%M')} UTC", body_style))
        story.append(Paragraph(f"Project ID: {self.project.id}", body_style))
        story.append(Spacer(1, 15))

        story.append(Paragraph("Executive Summary", heading_style))
        story.append(Paragraph(
            f"This security assessment summary compiles findings across {len(self.workspaces)} workspaces. "
            f"A total of {len(self.findings)} findings were uncovered.",
            body_style,
        ))

        # Severity Table
        table_data = [
            ["Severity", "Findings Count"],
            ["Critical", str(self.severity_counts["CRITICAL"])],
            ["High", str(self.severity_counts["HIGH"])],
            ["Medium", str(self.severity_counts["MEDIUM"])],
            ["Low", str(self.severity_counts["LOW"])],
            ["Info", str(self.severity_counts["INFO"])],
        ]
        t = Table(table_data, colWidths=[200, 150])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (1, 0), colors.HexColor(THEME_PRIMARY)),
            ('TEXTCOLOR', (0, 0), (1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9f9f9")]),
        ]))
        story.append(t)
        story.append(Spacer(1, 20))

        story.append(Paragraph("Detailed Findings", heading_style))
        if not self.findings:
            story.append(Paragraph("No vulnerability findings recorded.", body_style))
        else:
            for f in self.findings:
                story.append(Paragraph(f"[{f.severity}] {f.title}", heading_style))
                story.append(Paragraph(f"<b>Status:</b> {f.status} | <b>Workspace:</b> {f.workspace.name}", body_style))
                story.append(Paragraph(f"<b>Description:</b> {f.description or 'N/A'}", body_style))
                if f.mitigation:
                    story.append(Paragraph(f"<b>Mitigation:</b> {f.mitigation}", body_style))
                story.append(Spacer(1, 10))

        doc.build(story)
