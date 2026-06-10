"""Security audit workflow for source files, directories, and git repositories."""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, model_validator

from hexstrike.agents.base import AgentContext, AgentInput
from hexstrike.agents.code_agent import CodeAgent
from hexstrike.core.config import get_settings
from hexstrike.providers.config import load_config
from hexstrike.providers.router import ModelRouter
from hexstrike.utils.files import ensure_dir


SEVERITY_ORDER = ["Critical", "High", "Medium", "Low", "Informational"]
SEVERITY_WEIGHTS = {
    "Critical": 40,
    "High": 25,
    "Medium": 10,
    "Low": 3,
    "Informational": 0,
}

SOURCE_SUFFIXES = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".go": "go",
    ".rs": "rust",
    ".java": "java",
    ".cs": "csharp",
    ".php": "php",
    ".rb": "ruby",
    ".sh": "shell",
    ".bash": "shell",
    ".ps1": "powershell",
    ".yml": "yaml",
    ".yaml": "yaml",
    ".json": "json",
    ".toml": "toml",
    ".ini": "ini",
    ".cfg": "ini",
    ".md": "markdown",
}

SKIP_DIRECTORIES = {
    ".git",
    ".hg",
    ".svn",
    "__pycache__",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    ".tox",
}


class SecurityAuditRequest(BaseModel):
    """Inputs supported by the security audit workflow."""

    source_code_file: Path | None = None
    directory: Path | None = None
    git_repository: Path | None = None
    output_name: str | None = None

    @model_validator(mode="after")
    def _validate_inputs(self) -> "SecurityAuditRequest":
        if not any((self.source_code_file, self.directory, self.git_repository)):
            raise ValueError("Provide at least one of source_code_file, directory, or git_repository")
        return self


class SecurityAuditFinding(BaseModel):
    """Single finding in the generated audit report."""

    title: str
    severity: str
    description: str
    impact: str
    evidence: str
    remediation: str
    source_file: str | None = None
    language: str | None = None
    origin: str = "static"


class SecurityAuditReport(BaseModel):
    """Workflow result and rendered markdown report."""

    executive_summary: str
    findings: list[SecurityAuditFinding] = Field(default_factory=list)
    risk_score: int = 0
    report_path: Path
    report_markdown: str
    analyzed_files: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    code_agent_notes: str = ""


@dataclass(frozen=True)
class _TargetFile:
    path: Path
    language: str
    source: str
    content: str


@dataclass(frozen=True)
class _Pattern:
    regex: re.Pattern[str]
    severity: str
    title: str
    description: str
    impact: str
    evidence: str
    remediation: str
    languages: set[str] | None = None


def _build_router() -> ModelRouter | None:
    try:
        settings = get_settings()
        return load_config(settings.providers_config_path)
    except Exception:  # noqa: BLE001
        return None


class SecurityAuditWorkflow:
    """Run static heuristics plus CodeAgent review and emit a markdown report."""

    def __init__(
        self,
        *,
        router: ModelRouter | None = None,
        reports_dir: str | Path | None = None,
        code_agent: CodeAgent | None = None,
    ) -> None:
        self.router = router if router is not None else _build_router()
        self.reports_dir = Path(reports_dir or get_settings().reports_dir)
        ensure_dir(self.reports_dir)
        if code_agent is not None:
            self.code_agent = code_agent
        elif self.router is not None:
            self.code_agent = CodeAgent(router=self.router)
        else:
            self.code_agent = CodeAgent()

    async def run(self, request: SecurityAuditRequest) -> SecurityAuditReport:
        targets = self._collect_targets(request)
        static_findings: list[SecurityAuditFinding] = []
        languages: set[str] = set()

        for target in targets:
            languages.add(target.language)
            static_findings.extend(self._scan_target(target))

        code_agent_notes = await self._run_code_agent(targets, static_findings)
        agent_findings = self._extract_agent_findings(code_agent_notes)
        findings = self._merge_findings(static_findings + agent_findings)

        if not findings:
            findings = [
                SecurityAuditFinding(
                    title="No high-risk findings detected",
                    severity="Informational",
                    description="Static analysis did not identify critical, high, medium, or low risk issues in the reviewed targets.",
                    impact="No immediate security impact identified.",
                    evidence="No matching insecure patterns were found.",
                    remediation="Continue monitoring changes and rerun the audit as code evolves.",
                    origin="summary",
                )
            ]

        findings = self._sort_findings(findings)
        risk_score = self._risk_score(findings)
        summary = self._executive_summary(findings, targets, languages, risk_score)
        report_markdown = self._render_report(summary, findings, risk_score)
        report_path = self._write_report(report_markdown, request.output_name)

        return SecurityAuditReport(
            executive_summary=summary,
            findings=findings,
            risk_score=risk_score,
            report_path=report_path,
            report_markdown=report_markdown,
            analyzed_files=[str(target.path) for target in targets],
            languages=sorted(languages),
            code_agent_notes=code_agent_notes,
        )

    async def _run_code_agent(self, targets: list[_TargetFile], findings: list[SecurityAuditFinding]) -> str:
        if not targets:
            return ""

        lines = [
            "Perform a security review of the following code targets.",
            "Return a JSON array of findings with keys: title, severity, description, impact, evidence, remediation.",
            "Prioritize Critical, High, Medium, Low, and Informational findings.",
            "",
            "Targets:",
        ]
        for target in targets:
            lines.append(f"- {target.path} ({target.language}, source={target.source})")
            lines.append(target.content[:4000])
            lines.append("")
        if findings:
            lines.append("Static findings already identified:")
            for finding in findings:
                lines.append(f"- {finding.severity}: {finding.title} [{finding.source_file or 'unknown'}]")

        request = AgentInput(goal="\n".join(lines), context={"workflow": "security-audit"}, max_steps=3)
        context = AgentContext(agent_id="security-audit", session_id=datetime.now(timezone.utc).isoformat())
        try:
            result = await self.code_agent.run(request, context)
        except Exception:  # noqa: BLE001
            return ""
        return str(result.output.result or "")

    def _collect_targets(self, request: SecurityAuditRequest) -> list[_TargetFile]:
        targets: list[_TargetFile] = []
        seen: set[str] = set()

        def add_path(path: Path, source: str) -> None:
            resolved = path.resolve()
            key = str(resolved)
            if key in seen or not resolved.is_file():
                return
            language = self._detect_language(resolved)
            if language is None:
                return
            try:
                content = resolved.read_text(encoding="utf-8", errors="replace")[:10000]
            except OSError:
                return
            seen.add(key)
            targets.append(_TargetFile(path=resolved, language=language, source=source, content=content))

        if request.source_code_file is not None:
            add_path(Path(request.source_code_file), "source_code_file")

        if request.directory is not None:
            root = Path(request.directory).resolve()
            if not root.exists():
                raise FileNotFoundError(f"Directory not found: {root}")
            for path in root.rglob("*"):
                if any(part in SKIP_DIRECTORIES for part in path.parts):
                    continue
                if path.is_file():
                    add_path(path, "directory")

        if request.git_repository is not None:
            for path in self._git_tracked_files(Path(request.git_repository)):
                add_path(path, "git_repository")

        return targets

    def _git_tracked_files(self, repository: Path) -> list[Path]:
        repo = repository.resolve()
        if not repo.exists():
            raise FileNotFoundError(f"Git repository not found: {repo}")

        try:
            root = self._git_root(repo)
            if root is None:
                return []
            command = ["git", "-C", str(root), "ls-files"]
            result = subprocess.run(command, check=True, capture_output=True, text=True)
        except (OSError, subprocess.CalledProcessError):
            return []

        files: list[Path] = []
        for line in result.stdout.splitlines():
            candidate = (root / line).resolve()
            if candidate.is_file() and self._detect_language(candidate) is not None:
                files.append(candidate)
        return files

    def _git_root(self, repository: Path) -> Path | None:
        try:
            result = subprocess.run(
                ["git", "-C", str(repository), "rev-parse", "--show-toplevel"],
                check=True,
                capture_output=True,
                text=True,
            )
        except (OSError, subprocess.CalledProcessError):
            return None
        return Path(result.stdout.strip())

    def _detect_language(self, path: Path) -> str | None:
        suffix = path.suffix.lower()
        if suffix in SOURCE_SUFFIXES:
            return SOURCE_SUFFIXES[suffix]
        if path.name in {"Dockerfile", "Makefile"}:
            return "shell"
        return None

    def _scan_target(self, target: _TargetFile) -> list[SecurityAuditFinding]:
        findings: list[SecurityAuditFinding] = []
        for pattern in self._patterns_for_language(target.language):
            for line_no, line in enumerate(target.content.splitlines(), start=1):
                if not pattern.regex.search(line):
                    continue
                findings.append(
                    SecurityAuditFinding(
                        title=pattern.title,
                        severity=pattern.severity,
                        description=pattern.description,
                        impact=pattern.impact,
                        evidence=f"{target.path}:{line_no}: {line.strip()}",
                        remediation=pattern.remediation,
                        source_file=str(target.path),
                        language=target.language,
                    )
                )
                break
        return findings

    def _patterns_for_language(self, language: str) -> list[_Pattern]:
        patterns = [
            _Pattern(
                regex=re.compile(r"\beval\s*\("),
                severity="Critical",
                title="Dynamic code execution via eval",
                description="The code evaluates dynamically supplied content.",
                impact="Attackers may execute arbitrary code or bypass application controls.",
                evidence="The file contains an eval() call.",
                remediation="Replace eval() with a safe parser or explicit dispatch table.",
                languages={"python", "javascript", "typescript"},
            ),
            _Pattern(
                regex=re.compile(r"\bexec\s*\("),
                severity="Critical",
                title="Dynamic code execution via exec",
                description="The code executes a dynamic string or object as source code.",
                impact="Arbitrary code execution can compromise the application and host.",
                evidence="The file contains an exec() call.",
                remediation="Remove exec() and use safe, structured control flow.",
                languages={"python"},
            ),
            _Pattern(
                regex=re.compile(r"subprocess\.(run|Popen|call)\([^\n]*shell\s*=\s*True"),
                severity="High",
                title="Shell command execution with shell=True",
                description="A subprocess call is executed through a shell.",
                impact="Unsanitized input can lead to command injection.",
                evidence="The file invokes subprocess with shell=True.",
                remediation="Pass arguments as a list and avoid shell=True unless strictly required.",
                languages={"python"},
            ),
            _Pattern(
                regex=re.compile(r"\bos\.system\s*\("),
                severity="High",
                title="Shell command execution via os.system",
                description="The code shells out through os.system().",
                impact="Command injection becomes easier when user-controlled data reaches the command.",
                evidence="The file contains an os.system() call.",
                remediation="Use subprocess with a list of arguments and strict validation.",
                languages={"python"},
            ),
            _Pattern(
                regex=re.compile(r"\bpickle\.load\s*\("),
                severity="High",
                title="Unsafe deserialization with pickle.load",
                description="Untrusted serialized data is deserialized with pickle.",
                impact="Malformed payloads can execute arbitrary code during deserialization.",
                evidence="The file contains a pickle.load() call.",
                remediation="Use JSON or another safe format for untrusted data.",
                languages={"python"},
            ),
            _Pattern(
                regex=re.compile(r"\byaml\.load\s*\("),
                severity="Medium",
                title="Potentially unsafe YAML loading",
                description="YAML is loaded without explicitly using a safe loader.",
                impact="Constructors or object tags in YAML may be abused in unsafe configurations.",
                evidence="The file contains yaml.load().",
                remediation="Use yaml.safe_load() or an explicit SafeLoader.",
                languages={"python"},
            ),
            _Pattern(
                regex=re.compile(r"verify\s*=\s*False"),
                severity="Medium",
                title="TLS certificate verification disabled",
                description="A network client disables server certificate verification.",
                impact="Man-in-the-middle attacks become easier.",
                evidence="The file sets verify=False.",
                remediation="Remove verify=False and trust the platform certificate store.",
                languages=None,
            ),
            _Pattern(
                regex=re.compile(r"(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*[\"'][^\"']{8,}[\"']"),
                severity="High",
                title="Potential hardcoded secret",
                description="A credential-like value appears to be hardcoded in the source.",
                impact="Secrets committed to source code can be leaked or reused by attackers.",
                evidence="The file contains a credential-looking assignment.",
                remediation="Move secrets to environment variables or a secure secret store.",
                languages=None,
            ),
        ]
        return [pattern for pattern in patterns if pattern.languages is None or language in pattern.languages]

    def _extract_agent_findings(self, text: str) -> list[SecurityAuditFinding]:
        if not text.strip():
            return []

        payload: Any
        try:
            payload = json.loads(text)
        except json.JSONDecodeError:
            return self._extract_markdown_findings(text)

        findings: list[SecurityAuditFinding] = []
        if isinstance(payload, dict) and "findings" in payload:
            payload = payload["findings"]
        if not isinstance(payload, list):
            return []

        for item in payload:
            if not isinstance(item, dict):
                continue
            try:
                findings.append(self._finding_from_mapping(item, origin="code-agent"))
            except ValueError:
                continue
        return findings

    def _extract_markdown_findings(self, text: str) -> list[SecurityAuditFinding]:
        findings: list[SecurityAuditFinding] = []
        chunks = [chunk.strip() for chunk in re.split(r"\n\s*\n", text) if chunk.strip()]
        for chunk in chunks:
            lower = chunk.lower()
            if "severity:" not in lower and not lower.startswith("- "):
                continue
            extracted = self._extract_fields_from_chunk(chunk)
            if extracted is None:
                continue
            findings.append(self._finding_from_mapping(extracted, origin="code-agent"))
        return findings

    def _extract_fields_from_chunk(self, chunk: str) -> dict[str, str] | None:
        fields: dict[str, str] = {}
        for line in chunk.splitlines():
            match = re.match(r"^(title|severity|description|impact|evidence|remediation)\s*:\s*(.+)$", line.strip(), re.I)
            if match:
                fields[match.group(1).lower()] = match.group(2).strip()
        if len(fields) < 3:
            return None
        return fields

    def _finding_from_mapping(self, data: dict[str, Any], *, origin: str) -> SecurityAuditFinding:
        title = str(data.get("title") or data.get("name") or "Untitled finding").strip()
        severity = self._normalize_severity(str(data.get("severity") or "Informational"))
        description = str(data.get("description") or data.get("details") or "No description provided.").strip()
        impact = str(data.get("impact") or "Impact not specified.").strip()
        evidence = str(data.get("evidence") or data.get("location") or "Evidence not specified.").strip()
        remediation = str(data.get("remediation") or data.get("fix") or "Remediation not specified.").strip()
        if not title:
            raise ValueError("Missing title")
        return SecurityAuditFinding(
            title=title,
            severity=severity,
            description=description,
            impact=impact,
            evidence=evidence,
            remediation=remediation,
            source_file=str(data.get("source_file")) if data.get("source_file") else None,
            language=str(data.get("language")) if data.get("language") else None,
            origin=origin,
        )

    def _merge_findings(self, findings: list[SecurityAuditFinding]) -> list[SecurityAuditFinding]:
        merged: list[SecurityAuditFinding] = []
        seen: set[tuple[str, str, str | None]] = set()
        for finding in findings:
            key = (finding.severity, finding.title.lower(), finding.source_file)
            if key in seen:
                continue
            seen.add(key)
            merged.append(finding)
        return merged

    def _sort_findings(self, findings: list[SecurityAuditFinding]) -> list[SecurityAuditFinding]:
        order = {severity: index for index, severity in enumerate(SEVERITY_ORDER)}
        return sorted(findings, key=lambda finding: (order.get(finding.severity, len(order)), finding.title.lower()))

    def _normalize_severity(self, severity: str) -> str:
        candidate = severity.strip().capitalize()
        if candidate.lower() == "informational":
            return "Informational"
        if candidate in SEVERITY_ORDER:
            return candidate
        return "Informational"

    def _risk_score(self, findings: list[SecurityAuditFinding]) -> int:
        score = sum(SEVERITY_WEIGHTS.get(finding.severity, 0) for finding in findings)
        return min(score, 100)

    def _executive_summary(
        self,
        findings: list[SecurityAuditFinding],
        targets: list[_TargetFile],
        languages: set[str],
        risk_score: int,
    ) -> str:
        counts = {severity: 0 for severity in SEVERITY_ORDER}
        for finding in findings:
            counts[finding.severity] = counts.get(finding.severity, 0) + 1
        language_text = ", ".join(sorted(languages)) if languages else "unknown"
        return (
            f"Scanned {len(targets)} file(s) across {language_text}. "
            f"Identified {counts['Critical']} critical, {counts['High']} high, {counts['Medium']} medium, "
            f"{counts['Low']} low, and {counts['Informational']} informational findings. "
            f"Risk score: {risk_score}/100."
        )

    def _render_report(self, summary: str, findings: list[SecurityAuditFinding], risk_score: int) -> str:
        lines = [
            "# Executive Summary",
            summary,
            "",
            "# Findings",
        ]
        for index, finding in enumerate(findings, start=1):
            lines.extend(
                [
                    "## Finding",
                    f"Title: {finding.title}",
                    f"Severity: {finding.severity}",
                    f"Description: {finding.description}",
                    f"Impact: {finding.impact}",
                    f"Evidence: {finding.evidence}",
                    f"Remediation: {finding.remediation}",
                    "",
                ]
            )
        lines.extend(
            [
                "# Risk Score",
                str(risk_score),
                "",
            ]
        )
        return "\n".join(lines).rstrip() + "\n"

    def _write_report(self, markdown: str, output_name: str | None) -> Path:
        filename = output_name or f"security-audit-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}.md"
        if not filename.endswith(".md"):
            filename = f"{filename}.md"
        path = self.reports_dir / Path(filename).name
        ensure_dir(path.parent)
        path.write_text(markdown, encoding="utf-8")
        return path
