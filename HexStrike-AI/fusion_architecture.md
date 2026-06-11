# HexStrike Fusion v2: System Architecture

This document describes the combined architecture of **HexStrike Fusion v2**, showcasing how the offensive capabilities of the Upstream repository are merged with the defensive scanning and explainability features of the Current repository.

---

## 1. System Components & WSGI Mount Layout

Instead of rewriting the large Flask offensive backend in FastAPI, Fusion v2 runs both servers in the same Python process. The Flask application is mounted directly under FastAPI using Starlette's `WSGIMiddleware`.

```mermaid
graph TD
    Client[FastMCP / CLI / HTTP Client] -->|HTTP Request| FastAPI[FastAPI Server :8000]
    FastAPI -->|Defensive Routes| FastAPIRoutes[api/routes: health, agents, security_audit, ai_security]
    FastAPI -->|Path: /flask/*| WSGI[Starlette WSGIMiddleware]
    WSGI -->|WSGI Dispatch| Flask[Flask Server Daemon]
    Flask -->|Offensive Routes| FlaskRoutes[api/tools: nmap, sqlmap, exploit-generate, etc.]
    Flask -->|Logic| IDE[IntelligentDecisionEngine]
    Flask -->|Logic| PE[ParameterOptimizer]
```

---

## 2. Unified 11-Stage AI Pipeline Sequence

The `MultiAgentSecurityPipeline` in [pipeline.py](file:///z:/Projects/HexStrike/HexStrike-AI/hexstrike/agents/pipeline.py) orchestrates the security audit and pentesting flow through 11 sequential, logging-demarcated stages:

```mermaid
flowchart TD
    Stage1[1. Target] --> Stage2[2. Recon]
    Stage2 --> Stage3[3. Discovery]
    Stage3 --> Stage4[4. Tool Orchestration]
    Stage4 --> Stage5[5. Security Analysis]
    Stage5 --> Stage6[6. AI Explanation]
    Stage6 --> Stage7[7. Patch Generation]
    Stage7 --> Stage8[8. Risk Scoring]
    Stage8 --> Stage9[9. SARIF]
    Stage9 --> Stage10[10. HTML Dashboard]
    Stage10 --> Stage11[11. Executive Report]

    style Stage1 fill:#1a1a1a,stroke:#c0392b,stroke-width:2px,color:#fff
    style Stage5 fill:#1a1a1a,stroke:#c0392b,stroke-width:2px,color:#fff
    style Stage7 fill:#1a1a1a,stroke:#c0392b,stroke-width:2px,color:#fff
    style Stage11 fill:#1a1a1a,stroke:#c0392b,stroke-width:2px,color:#fff
```

### Pipeline Description:

1. **Target**: Accept input (file, directory, or remote domain).
2. **Recon**: Invoke `ReconAgent` to map files, directory entrypoints, and endpoints.
3. **Discovery**: Scan for vulnerabilities using rule-based/AST taint analysis and multi-language scanner heuristics.
4. **Tool Orchestration**: Call the `IntelligentDecisionEngine` and `ParameterOptimizer` to configure parameters.
5. **Security Analysis**: Correlate rule-based static findings with AI findings. Filter false positives using Qwen-480B and DeepSeek-R1.
6. **AI Explanation**: Query detailed descriptions, exploitation scenarios, and secure alternatives.
7. **Patch Generation**: Generate secure fixes and unified diff patches, verifying them through the recursive compilation self-scan validation gate.
8. **Risk Scoring**: Compute CVSS metrics, risk vectors, and overall posture risk score.
9. **SARIF**: Export findings to GitHub Code Scanning-compatible SARIF JSON format.
10. **HTML Dashboard**: Render the premium interactive slate-themed HTML dashboard report.
11. **Executive Report**: Save the finalized Markdown report and executive summary.
