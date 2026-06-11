# Screenshot Artifacts Instructions

Provide visual evidence of HexStrike's execution and report generation for documentation and portfolios.

## Required Captured Screenshots

### 1. CLI Execution (`cli_security_audit.png`)
* **Context**: Running `hexstrike security-audit --file demo/python/vulnerable_app.py --fail-on High` in a terminal.
* **Focus**: Show the execution commands, the live logs, the final list of finding titles/severities, and the red "Security Gate Failed" failure message.

### 2. Premium HTML Dashboard Overview (`html_dashboard_summary.png`)
* **Context**: Loading `reports/outputs/vuln-scan-report.html` in a web browser.
* **Focus**: Show the top slate-dark header, the interactive gauges/charts for Severity/CWE distribution, and the performance benchmark metrics section.

### 3. Collapsible Vulnerability Cards (`vulnerability_details_card.png`)
* **Context**: Clicking on one of the High/Critical severity cards in the HTML report.
* **Focus**: Show the details displaying "Why vulnerable", the "Exploitation Scenario", "Suggested Fix", and the syntax-highlighted side-by-side unified diff comparison.

### 4. GitHub Actions Security Gate Build Failure (`github_actions_gate.png`)
* **Context**: The GitHub Actions log output in a repository pull request check.
* **Focus**: Show the step executing the security scan exiting with status code 1 and blocking the pull request build.
