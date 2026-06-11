"""Performance benchmark script for HexStrike Fusion v2."""

import time
import os
import sys
import psutil
from pathlib import Path
from fastapi.testclient import TestClient

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

def measure_startup():
    print("[*] Measuring startup times...")
    
    # 1. Upstream import
    t0 = time.perf_counter()
    import hexstrike.hexstrike_server as _server
    upstream_time = (time.perf_counter() - t0) * 1000
    
    # 2. Current import
    t0 = time.perf_counter()
    import hexstrike.api.app as _app
    current_time = (time.perf_counter() - t0) * 1000
    
    # 3. Fusion create_app
    t0 = time.perf_counter()
    app = _app.create_app()
    fusion_time = (time.perf_counter() - t0) * 1000
    
    return {
        "upstream_startup_ms": upstream_time,
        "current_startup_ms": current_time,
        "fusion_startup_ms": fusion_time
    }

def measure_scan_speed():
    print("[*] Measuring scan speed...")
    from hexstrike.workflows.security_audit import SecurityAuditRequest, SecurityAuditWorkflow
    from hexstrike.agents.base import AgentInput, AgentContext
    
    # Intentionally vulnerable app fixture
    vuln_file = Path(__file__).parent.parent / "tests" / "fixtures" / "vulnerable_app.py"
    if not vuln_file.exists():
        vuln_file = Path(__file__).parent.parent / "demo" / "python" / "vulnerable_app.py"
        
    class FakeCodeAgent:
        async def run(self, agent_input, context):
            from hexstrike.agents.base import AgentOutput, AgentResult
            return AgentResult(output=AgentOutput(success=True, result="[]"), duration_ms=1.0)
            
    workflow = SecurityAuditWorkflow(router=None, code_agent=FakeCodeAgent())
    
    # Process memory check before scan
    process = psutil.Process()
    mem_before = process.memory_info().rss / (1024 * 1024)
    
    t0 = time.perf_counter()
    import asyncio
    
    async def run_scan():
        req = SecurityAuditRequest(source_code_file=vuln_file)
        return await workflow.run(req)
        
    result = asyncio.run(run_scan())
    duration_ms = (time.perf_counter() - t0) * 1000
    
    mem_after = process.memory_info().rss / (1024 * 1024)
    mem_used = mem_after - mem_before
    
    return {
        "duration_ms": duration_ms,
        "findings_count": len(result.findings),
        "memory_used_mb": mem_used,
        "analyzed_files": len(result.analyzed_files)
    }

def measure_api_latency():
    print("[*] Measuring API latencies...")
    from hexstrike.api.app import create_app
    
    app = create_app()
    client = TestClient(app)
    
    # 1. FastAPI health endpoint
    latencies_fastapi = []
    for _ in range(10):
        t0 = time.perf_counter()
        res = client.get("/health")
        latencies_fastapi.append((time.perf_counter() - t0) * 1000)
    fastapi_avg = sum(latencies_fastapi) / len(latencies_fastapi)
    
    # 2. Flask mounted health-check endpoint
    latencies_flask = []
    for _ in range(10):
        t0 = time.perf_counter()
        res = client.get("/flask/api/process/health-check")
        latencies_flask.append((time.perf_counter() - t0) * 1000)
    flask_avg = sum(latencies_flask) / len(latencies_flask)
    
    return {
        "fastapi_avg_latency_ms": fastapi_avg,
        "flask_avg_latency_ms": flask_avg
    }

def main():
    print("=========================================")
    print("      HEXSTRIKE FUSION BENCHMARK         ")
    print("=========================================")
    
    startup = measure_startup()
    print(f"Upstream Startup: {startup['upstream_startup_ms']:.2f} ms")
    print(f"Current Startup:  {startup['current_startup_ms']:.2f} ms")
    print(f"Fusion Startup:   {startup['fusion_startup_ms']:.2f} ms")
    print("-----------------------------------------")
    
    scan = measure_scan_speed()
    print(f"Scan Duration:    {scan['duration_ms']:.2f} ms")
    print(f"Findings Found:   {scan['findings_count']}")
    print(f"Memory Diff:      {scan['memory_used_mb']:.2f} MB")
    print("-----------------------------------------")
    
    api = measure_api_latency()
    print(f"FastAPI Latency:  {api['fastapi_avg_latency_ms']:.2f} ms")
    print(f"Flask Latency:    {api['flask_avg_latency_ms']:.2f} ms")
    print("=========================================")
    
    # Save the output to fusion_benchmark.md format or JSON to parse later
    import json
    data = {
        "startup": startup,
        "scan": scan,
        "api": api
    }
    Path("benchmarks/results.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    print("[+] Results saved to benchmarks/results.json")

if __name__ == "__main__":
    main()
