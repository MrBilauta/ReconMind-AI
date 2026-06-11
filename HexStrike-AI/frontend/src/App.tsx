import React, { useState, useEffect } from "react";
import {
  Terminal, Shield, Folder, Briefcase, FileText, Activity,
  RefreshCw, Plus, Play, Download, Eye, CheckCircle, XCircle,
  Clock, Tag, AlertTriangle, ChevronRight
} from "lucide-react";

// API Base URL fallback configuration
const API_BASE = "http://localhost:8000/api/v1";

interface Project {
  id: string;
  name: string;
  description: string;
  created_at: string;
}

interface Workspace {
  id: string;
  project_id: string;
  name: string;
  description: string;
  path: string;
}

interface Task {
  id: string;
  workspace_id: string;
  agent_run_id: string | null;
  title: string;
  description: string;
  status: string;
  retry_count: number;
  max_retries: number;
  result: any;
  error: string | null;
  created_at: string;
}

interface Finding {
  id: string;
  workspace_id: string;
  title: string;
  description: string;
  severity: string;
  status: string;
  mitigation: string;
  tags: string[];
  assigned_to: string | null;
  cvss_score: number | null;
  reproduction_steps: string | null;
  impact: string | null;
  remediation: string | null;
  created_at: string;
}

interface Evidence {
  id: string;
  finding_id: string | null;
  task_id: string | null;
  name: string;
  type: string;
  content: string | null;
  file_path: string | null;
  file_size: number | null;
  mime_type: string | null;
  notes: string | null;
  captured_at: string | null;
  created_at: string;
}

interface Report {
  id: string;
  project_id: string;
  title: string;
  summary: string;
  format: string;
  template: string | null;
  path: string;
  created_at: string;
}

interface Agent {
  name: string;
  description: string;
}

interface AgentRun {
  id: string;
  agent_name: string;
  status: string;
  duration_ms: number;
  tokens_used: number;
  created_at: string;
  input_data: any;
  output_data: any;
}

interface ApprovalRequest {
  id: string;
  project_id: string;
  requested_by: string;
  action_type: string;
  action_description: string | null;
  target_ref: string | null;
  status: string;
  reviewed_by: string | null;
  review_notes: string | null;
  created_at: string;
  reviewed_at: string | null;
}

export default function App() {
  const [activeTab, setActiveTab] = useState<string>("overview");

  // State variables
  const [projects, setProjects] = useState<Project[]>([]);
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [findings, setFindings] = useState<Finding[]>([]);
  const [evidence, setEvidence] = useState<Evidence[]>([]);
  const [reports, setReports] = useState<Report[]>([]);
  const [agents, setAgents] = useState<Agent[]>([]);
  const [agentRuns, setAgentRuns] = useState<AgentRun[]>([]);
  const [approvals, setApprovals] = useState<ApprovalRequest[]>([]);

  // Selection and creation states
  const [selectedProject, setSelectedProject] = useState<string>("");
  const [selectedWorkspace, setSelectedWorkspace] = useState<string>("");
  const [newProjectName, setNewProjectName] = useState<string>("");
  const [newProjectDesc, setNewProjectDesc] = useState<string>("");
  const [newWorkspaceName, setNewWorkspaceName] = useState<string>("");
  const [newWorkspaceDesc, setNewWorkspaceDesc] = useState<string>("");
  const [newWorkspacePath, setNewWorkspacePath] = useState<string>("");

  // Findings creation
  const [newFindingTitle, setNewFindingTitle] = useState<string>("");
  const [newFindingDesc, setNewFindingDesc] = useState<string>("");
  const [newFindingSeverity, setNewFindingSeverity] = useState<string>("MEDIUM");
  const [newFindingTags, setNewFindingTags] = useState<string>("");
  const [newFindingImpact, setNewFindingImpact] = useState<string>("");
  const [newFindingRemediation, setNewFindingRemediation] = useState<string>("");

  // Reporting states
  const [reportFormat, setReportFormat] = useState<string>("MARKDOWN");
  const [reportTemplate, setReportTemplate] = useState<string>("executive_summary");

  // Approval states
  const [newApprovalType, setNewApprovalType] = useState<string>("active_scan");
  const [newApprovalDesc, setNewApprovalDesc] = useState<string>("");

  // Status and logs
  const [, setLoading] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Fetch initial data
  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 8000);
    return () => clearInterval(interval);
  }, []);

  const fetchData = async () => {
    try {
      const [resProj, resWork, resTask, resFindings, resEvidence, resReports, resAgents, resApprovals] = await Promise.allSettled([
        fetch(`${API_BASE}/projects`),
        fetch(`${API_BASE}/workspaces`),
        fetch(`${API_BASE}/tasks`),
        fetch(`${API_BASE}/findings`),
        fetch(`${API_BASE}/evidence`),
        fetch(`${API_BASE}/reports`),
        fetch(`${API_BASE}/agents`),
        fetch(`${API_BASE}/approvals`),
      ]);

      if (resProj.status === "fulfilled" && resProj.value.ok) setProjects(await resProj.value.json());
      if (resWork.status === "fulfilled" && resWork.value.ok) setWorkspaces(await resWork.value.json());
      if (resTask.status === "fulfilled" && resTask.value.ok) setTasks(await resTask.value.json());
      if (resFindings.status === "fulfilled" && resFindings.value.ok) setFindings(await resFindings.value.json());
      if (resEvidence.status === "fulfilled" && resEvidence.value.ok) setEvidence(await resEvidence.value.json());
      if (resReports.status === "fulfilled" && resReports.value.ok) setReports(await resReports.value.json());
      if (resApprovals.status === "fulfilled" && resApprovals.value.ok) setApprovals(await resApprovals.value.json());
      if (resAgents.status === "fulfilled" && resAgents.value.ok) {
        const data = await resAgents.value.json();
        setAgents(data.registered_agents || []);
        setAgentRuns(data.recent_runs || []);
      }
    } catch {
      loadMockData();
    }
  };

  const loadMockData = () => {
    if (projects.length === 0) {
      setProjects([
        { id: "proj-1", name: "Corporate Network Penetration Test", description: "Audit of primary internal routers and Active Directory", created_at: new Date().toISOString() },
        { id: "proj-2", name: "API Gateways Security Review", description: "External REST endpoint analysis and OWASP top-10 audit", created_at: new Date().toISOString() }
      ]);
      setWorkspaces([
        { id: "work-1", project_id: "proj-1", name: "Core Active Directory Domain Controller", description: "Targeting domain replication controllers", path: "/var/security/active_directory" },
        { id: "work-2", project_id: "proj-2", name: "Customer API Gateways", description: "Auth header analysis", path: "/var/security/customer_api" }
      ]);
      setTasks([
        { id: "task-1", workspace_id: "work-1", agent_run_id: "run-1", title: "AD Domain Controller Port Reconnaissance", description: "Running automated Nmap scripts on ports 389, 445, 88", status: "COMPLETED", retry_count: 0, max_retries: 3, result: { traces: [{ step_name: "nmap", input: "port scan", output: "Port 445/TCP open: SMB v3" }] }, error: null, created_at: new Date().toISOString() },
        { id: "task-2", workspace_id: "work-2", agent_run_id: "run-2", title: "Endpoint SQL Injection Analysis", description: "Analyzing search param for injection patterns", status: "FAILED", retry_count: 3, max_retries: 3, result: null, error: "Connection Timeout", created_at: new Date().toISOString() }
      ]);
      setFindings([
        { id: "find-1", workspace_id: "work-1", title: "Domain Controller SMB signing disabled", description: "Man-in-the-middle attacks can relay credentials directly to the domain controller.", severity: "HIGH", status: "OPEN", mitigation: "Enable SMB Signing via GPO.", tags: ["smb", "ntlm"], assigned_to: "analyst-1", cvss_score: 7.5, reproduction_steps: "1. Run Responder\n2. Capture NTLMv2 hash", impact: "Full domain compromise via credential relay", remediation: "Enable SMB Signing via Group Policy", created_at: new Date().toISOString() },
        { id: "find-2", workspace_id: "work-2", title: "SQL Injection on Auth Endpoint", description: "Injection vulnerability in user profile search.", severity: "CRITICAL", status: "CONFIRMED", mitigation: "Use parameterized queries.", tags: ["sqli", "owasp"], assigned_to: null, cvss_score: 9.8, reproduction_steps: "1. Navigate to /api/search\n2. Insert payload: ' OR 1=1--", impact: "Complete database exfiltration", remediation: "Implement parameterized SQL and input validation", created_at: new Date().toISOString() }
      ]);
      setEvidence([
        { id: "ev-1", finding_id: "find-1", task_id: null, name: "SMB Capture Log", type: "log", content: "NTLMv2 hash captured: admin::CORP:1122...", file_path: null, file_size: null, mime_type: null, notes: "Captured during initial reconnaissance phase", captured_at: new Date().toISOString(), created_at: new Date().toISOString() },
        { id: "ev-2", finding_id: "find-2", task_id: null, name: "SQLi Response Screenshot", type: "screenshot", content: null, file_path: "/evidence/screenshots/sqli_auth.png", file_size: 245000, mime_type: "image/png", notes: "Shows database error returned in response body", captured_at: new Date().toISOString(), created_at: new Date().toISOString() }
      ]);
      setReports([
        { id: "rep-1", project_id: "proj-1", title: "Executive Summary - Corporate Network", summary: "High-level overview of AD findings", format: "PDF", template: "executive_summary", path: "reports/outputs/exec_summary.pdf", created_at: new Date().toISOString() }
      ]);
      setAgents([
        { name: "recon", description: "Performs passive/active host discovery and port auditing" },
        { name: "research", description: "Analyze inputs and execute deep tool chaining workflows" },
        { name: "report", description: "Generates vulnerability templates and executive summaries" }
      ]);
      setAgentRuns([
        { id: "run-1", agent_name: "recon", status: "SUCCESS", duration_ms: 1240, tokens_used: 1205, created_at: new Date().toISOString(), input_data: { goal: "scan active directories" }, output_data: { result: "Success" } },
        { id: "run-2", agent_name: "research", status: "FAILED", duration_ms: 5420, tokens_used: 4890, created_at: new Date().toISOString(), input_data: { goal: "analyze endpoint" }, output_data: { result: "Connection lost" } }
      ]);
      setApprovals([
        { id: "appr-1", project_id: "proj-1", requested_by: "agent:recon", action_type: "active_scan", action_description: "Port scan on 10.0.0.0/24 range", target_ref: "10.0.0.0/24", status: "PENDING", reviewed_by: null, review_notes: null, created_at: new Date().toISOString(), reviewed_at: null },
        { id: "appr-2", project_id: "proj-2", requested_by: "agent:research", action_type: "fuzzing", action_description: "SQL injection fuzzing on /api/search", target_ref: "/api/search", status: "APPROVED", reviewed_by: "analyst-1", review_notes: "Approved for staging only", created_at: new Date().toISOString(), reviewed_at: new Date().toISOString() }
      ]);
    }
  };

  // API Helpers
  const handleCreateProject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newProjectName) return;
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/projects`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: newProjectName, description: newProjectDesc }) });
      if (res.ok) { showSuccess("Project created."); setNewProjectName(""); setNewProjectDesc(""); fetchData(); }
      else showError("Failed to create project.");
    } catch {
      setProjects([...projects, { id: `proj-${Date.now()}`, name: newProjectName, description: newProjectDesc, created_at: new Date().toISOString() }]);
      showSuccess("Mock project created."); setNewProjectName(""); setNewProjectDesc("");
    } finally { setLoading(false); }
  };

  const handleCreateWorkspace = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newWorkspaceName || !selectedProject) return;
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/workspaces`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ project_id: selectedProject, name: newWorkspaceName, description: newWorkspaceDesc, path: newWorkspacePath }) });
      if (res.ok) { showSuccess("Workspace created."); setNewWorkspaceName(""); setNewWorkspaceDesc(""); setNewWorkspacePath(""); fetchData(); }
      else showError("Failed to create workspace.");
    } catch {
      setWorkspaces([...workspaces, { id: `work-${Date.now()}`, project_id: selectedProject, name: newWorkspaceName, description: newWorkspaceDesc, path: newWorkspacePath }]);
      showSuccess("Mock workspace created."); setNewWorkspaceName(""); setNewWorkspaceDesc(""); setNewWorkspacePath("");
    } finally { setLoading(false); }
  };

  const handleCreateFinding = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newFindingTitle || !selectedWorkspace) return;
    setLoading(true);
    const payload = { workspace_id: selectedWorkspace, title: newFindingTitle, description: newFindingDesc, severity: newFindingSeverity, tags: newFindingTags ? newFindingTags.split(",").map(t => t.trim()) : [], impact: newFindingImpact || undefined, remediation: newFindingRemediation || undefined };
    try {
      const res = await fetch(`${API_BASE}/findings`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
      if (res.ok) { showSuccess("Finding created."); setNewFindingTitle(""); setNewFindingDesc(""); setNewFindingTags(""); setNewFindingImpact(""); setNewFindingRemediation(""); fetchData(); }
      else showError("Failed to create finding.");
    } catch {
      const mock: Finding = { id: `find-${Date.now()}`, workspace_id: selectedWorkspace, title: newFindingTitle, description: newFindingDesc, severity: newFindingSeverity, status: "DRAFT", mitigation: "", tags: newFindingTags ? newFindingTags.split(",").map(t => t.trim()) : [], assigned_to: null, cvss_score: null, reproduction_steps: null, impact: newFindingImpact || null, remediation: newFindingRemediation || null, created_at: new Date().toISOString() };
      setFindings([mock, ...findings]);
      showSuccess("Mock finding created."); setNewFindingTitle(""); setNewFindingDesc(""); setNewFindingTags(""); setNewFindingImpact(""); setNewFindingRemediation("");
    } finally { setLoading(false); }
  };

  const handleTransitionFinding = async (findingId: string, newStatus: string) => {
    try {
      const res = await fetch(`${API_BASE}/findings/${findingId}/transition`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ new_status: newStatus }) });
      if (res.ok) { showSuccess(`Finding transitioned to ${newStatus}.`); fetchData(); }
      else { const err = await res.json(); showError(err.detail || "Transition failed."); }
    } catch {
      setFindings(prev => prev.map(f => f.id === findingId ? { ...f, status: newStatus } : f));
      showSuccess(`Mock transition to ${newStatus}.`);
    }
  };

  const handleRetryTask = async (taskId: string) => {
    try {
      const res = await fetch(`${API_BASE}/tasks/${taskId}/retry`, { method: "POST" });
      if (res.ok) { showSuccess("Task retry requested."); fetchData(); }
      else showError("Failed to retry task.");
    } catch {
      setTasks(prev => prev.map(t => t.id === taskId ? { ...t, status: "PENDING", retry_count: 0 } : t));
      showSuccess("Mock retry initiated.");
    }
  };

  const handleGenerateReport = async (projectId: string) => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/reports/template`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ project_id: projectId, template: reportTemplate, format: reportFormat }) });
      if (res.ok) { showSuccess("Report generated."); fetchData(); }
      else showError("Failed to generate report.");
    } catch {
      setReports([{ id: `rep-${Date.now()}`, project_id: projectId, title: `${reportTemplate.replace("_", " ")} - ${projects.find(p => p.id === projectId)?.name || "Project"}`, summary: `Generated ${reportTemplate} report`, format: reportFormat, template: reportTemplate, path: `reports/outputs/${reportTemplate}_${projectId}.md`, created_at: new Date().toISOString() }, ...reports]);
      showSuccess("Mock report generated.");
    } finally { setLoading(false); }
  };

  const handleReviewApproval = async (approvalId: string, status: string) => {
    try {
      const res = await fetch(`${API_BASE}/approvals/${approvalId}/review`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ reviewed_by: "analyst", status, review_notes: `${status} via dashboard` }) });
      if (res.ok) { showSuccess(`Approval ${status.toLowerCase()}.`); fetchData(); }
      else showError("Failed to review approval.");
    } catch {
      setApprovals(prev => prev.map(a => a.id === approvalId ? { ...a, status, reviewed_by: "analyst", reviewed_at: new Date().toISOString() } : a));
      showSuccess(`Mock approval ${status.toLowerCase()}.`);
    }
  };

  const handleCreateApproval = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedProject || !newApprovalDesc) return;
    try {
      const res = await fetch(`${API_BASE}/approvals`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ project_id: selectedProject, requested_by: "user", action_type: newApprovalType, action_description: newApprovalDesc }) });
      if (res.ok) { showSuccess("Approval request submitted."); setNewApprovalDesc(""); fetchData(); }
      else showError("Failed to submit approval.");
    } catch {
      setApprovals([{ id: `appr-${Date.now()}`, project_id: selectedProject, requested_by: "user", action_type: newApprovalType, action_description: newApprovalDesc, target_ref: null, status: "PENDING", reviewed_by: null, review_notes: null, created_at: new Date().toISOString(), reviewed_at: null }, ...approvals]);
      showSuccess("Mock approval submitted."); setNewApprovalDesc("");
    }
  };

  const showSuccess = (msg: string) => { setSuccessMsg(msg); setTimeout(() => setSuccessMsg(null), 4000); };
  const showError = (msg: string) => { setErrorMsg(msg); setTimeout(() => setErrorMsg(null), 4000); };

  const getSeverityBadge = (severity: string) => {
    const s = severity.toUpperCase();
    if (s === "CRITICAL") return "bg-red-950 text-red-200 border-red-800 border glow-border";
    if (s === "HIGH") return "bg-red-900/60 text-red-200 border-red-700/60 border";
    if (s === "MEDIUM") return "bg-orange-950 text-orange-200 border-orange-800 border";
    if (s === "LOW") return "bg-yellow-950 text-yellow-200 border-yellow-800 border";
    return "bg-cyan-950 text-cyan-200 border-cyan-800 border";
  };

  const getStatusBadge = (status: string) => {
    const s = status.toUpperCase();
    if (s === "COMPLETED" || s === "SUCCESS" || s === "APPROVED" || s === "RESOLVED") return "bg-green-950 text-green-200 border border-green-800";
    if (s === "FAILED" || s === "REJECTED") return "bg-red-950 text-red-200 border border-red-900";
    if (s === "RUNNING" || s === "IN_REVIEW") return "bg-blue-950 text-blue-200 border border-blue-800 animate-pulse";
    if (s === "PENDING" || s === "DRAFT") return "bg-neutral-900 text-neutral-400 border border-neutral-700";
    if (s === "CONFIRMED") return "bg-purple-950 text-purple-200 border border-purple-800";
    if (s === "FALSE_POSITIVE" || s === "WONT_FIX") return "bg-gray-900 text-gray-400 border border-gray-700";
    return "bg-neutral-900 text-neutral-400 border border-neutral-700";
  };

  const statusTransitions: Record<string, string[]> = {
    "DRAFT": ["OPEN"],
    "OPEN": ["IN_REVIEW", "RESOLVED", "FALSE_POSITIVE", "WONT_FIX"],
    "IN_REVIEW": ["CONFIRMED", "FALSE_POSITIVE", "WONT_FIX"],
    "CONFIRMED": ["RESOLVED", "WONT_FIX"],
    "RESOLVED": ["OPEN"],
    "FALSE_POSITIVE": ["OPEN"],
    "WONT_FIX": ["OPEN"],
  };

  const navItems = [
    { id: "overview", label: "Overview", icon: Terminal },
    { id: "projects", label: "Projects", icon: Briefcase },
    { id: "workspaces", label: "Workspaces", icon: Folder },
    { id: "tasks", label: "Tasks", icon: Play },
    { id: "findings", label: "Findings", icon: AlertTriangle },
    { id: "evidence", label: "Evidence", icon: Eye },
    { id: "reports", label: "Reports", icon: FileText },
    { id: "approvals", label: "Approvals", icon: CheckCircle },
    { id: "agents", label: "Agent Activity", icon: Activity },
  ];

  return (
    <div className="flex h-screen bg-cyber-black text-cyber-gray font-mono overflow-hidden">
      {/* Sidebar */}
      <div className="w-64 bg-slate-950/40 border-r border-cyber-red/30 flex flex-col justify-between">
        <div>
          <div className="p-6 border-b border-cyber-red/30 flex items-center space-x-3">
            <Shield className="w-8 h-8 text-cyber-neon glow-text" />
            <div>
              <h1 className="font-extrabold text-white text-lg tracking-wider glow-text">HEXSTRIKE</h1>
              <span className="text-xs text-cyber-red font-semibold">FUSION v2 CORE</span>
            </div>
          </div>
          <nav className="p-4 space-y-1">
            {navItems.map((tab) => {
              const Icon = tab.icon;
              const isActive = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`w-full flex items-center space-x-3 px-4 py-3 rounded-md transition-all ${isActive ? "bg-cyber-red text-white glow-border" : "hover:bg-cyber-red/10 text-cyber-gray hover:text-white"}`}
                >
                  <Icon className="w-4 h-4" />
                  <span className="text-sm font-semibold">{tab.label}</span>
                  {tab.id === "approvals" && approvals.filter(a => a.status === "PENDING").length > 0 && (
                    <span className="ml-auto bg-red-600 text-white text-2xs px-1.5 py-0.5 rounded-full font-bold">{approvals.filter(a => a.status === "PENDING").length}</span>
                  )}
                </button>
              );
            })}
          </nav>
        </div>
        <div className="p-4 border-t border-cyber-red/20 text-xs text-center text-cyber-red/60">
          SYSTEM HEALTH: <span className="text-green-400 font-bold">ACTIVE</span>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Top Bar */}
        <div className="h-16 border-b border-cyber-red/20 bg-slate-950/30 flex items-center justify-between px-8">
          <div className="flex items-center space-x-2">
            <Activity className="w-4 h-4 text-cyber-neon animate-pulse" />
            <span className="text-sm text-white font-bold">OPERATIONS CONTROL CENTER</span>
          </div>
          <div className="flex items-center space-x-4">
            {successMsg && <div className="text-xs bg-green-950 border border-green-800 text-green-300 px-3 py-1 rounded">{successMsg}</div>}
            {errorMsg && <div className="text-xs bg-red-950 border border-red-800 text-red-300 px-3 py-1 rounded">{errorMsg}</div>}
            <button onClick={fetchData} className="p-2 bg-cyber-dark/40 hover:bg-cyber-red/20 border border-cyber-red/20 rounded text-cyber-gray hover:text-white transition-all">
              <RefreshCw className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Pages */}
        <div className="flex-1 overflow-y-auto p-8 bg-cyber-black">

          {/* ===================== OVERVIEW ===================== */}
          {activeTab === "overview" && (
            <div className="space-y-6">
              <div className="grid grid-cols-5 gap-4">
                {[
                  { label: "Projects", value: projects.length, icon: Briefcase, color: "text-red-400" },
                  { label: "Workspaces", value: workspaces.length, icon: Folder, color: "text-orange-400" },
                  { label: "Running Tasks", value: tasks.filter(t => t.status === "RUNNING").length, icon: Play, color: "text-blue-400" },
                  { label: "Findings", value: findings.length, icon: AlertTriangle, color: "text-red-600 glow-text" },
                  { label: "Pending Approvals", value: approvals.filter(a => a.status === "PENDING").length, icon: Clock, color: "text-yellow-400" }
                ].map((stat, i) => (
                  <div key={i} className="bg-cyber-dark/40 border border-cyber-red/20 p-5 rounded-lg glow-border">
                    <div className="flex justify-between items-center">
                      <div>
                        <p className="text-2xs text-neutral-400 font-bold uppercase tracking-wider">{stat.label}</p>
                        <p className="text-2xl font-extrabold text-white mt-1">{stat.value}</p>
                      </div>
                      <stat.icon className={`w-7 h-7 ${stat.color}`} />
                    </div>
                  </div>
                ))}
              </div>
              <div className="grid grid-cols-3 gap-6">
                <div className="col-span-2 bg-cyber-dark/40 border border-cyber-red/20 p-6 rounded-lg">
                  <h2 className="text-lg font-bold text-white mb-4 border-b border-cyber-red/20 pb-2">🚨 VULNERABILITY STREAM</h2>
                  <div className="space-y-3">
                    {findings.length === 0 ? <p className="text-sm text-neutral-500">No vulnerabilities logged.</p> : findings.slice(0, 5).map((find) => (
                      <div key={find.id} className="bg-cyber-black/60 p-4 border border-neutral-800 rounded flex justify-between items-center hover:border-cyber-red/40 transition-all">
                        <div>
                          <span className={`px-2 py-0.5 text-2xs rounded-full font-bold uppercase ${getSeverityBadge(find.severity)}`}>{find.severity}</span>
                          <h3 className="text-sm font-bold text-white mt-1.5">{find.title}</h3>
                          <p className="text-xs text-neutral-400 mt-1">{find.description}</p>
                        </div>
                        <span className={`px-2 py-0.5 text-2xs rounded font-bold ${getStatusBadge(find.status)}`}>{find.status}</span>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="bg-cyber-dark/40 border border-cyber-red/20 p-6 rounded-lg">
                  <h2 className="text-lg font-bold text-white mb-4 border-b border-cyber-red/20 pb-2">📈 ENGINE FEEDS</h2>
                  <div className="space-y-4 max-h-[300px] overflow-y-auto pr-2">
                    {tasks.map((task) => (
                      <div key={task.id} className="text-xs border-b border-neutral-800 pb-2">
                        <div className="flex justify-between">
                          <span className="text-white font-bold truncate max-w-[150px]">{task.title}</span>
                          <span className={`px-1.5 rounded text-3xs font-semibold ${getStatusBadge(task.status)}`}>{task.status}</span>
                        </div>
                        <p className="text-neutral-500 mt-1">{new Date(task.created_at).toLocaleString()}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* ===================== PROJECTS ===================== */}
          {activeTab === "projects" && (
            <div className="space-y-6">
              <div className="bg-cyber-dark/40 border border-cyber-red/20 p-6 rounded-lg">
                <h2 className="text-lg font-bold text-white mb-4 border-b border-cyber-red/20 pb-2">🚀 INITIALIZE NEW CAMPAIGN</h2>
                <form onSubmit={handleCreateProject} className="grid grid-cols-3 gap-6 items-end">
                  <div>
                    <label className="block text-xs text-neutral-400 mb-2 font-bold uppercase">Project Name</label>
                    <input type="text" value={newProjectName} onChange={(e) => setNewProjectName(e.target.value)} placeholder="e.g. Acme External Audit" className="w-full bg-cyber-black border border-cyber-red/30 focus:border-cyber-neon text-white rounded px-4 py-2.5 outline-none text-sm transition-all" />
                  </div>
                  <div>
                    <label className="block text-xs text-neutral-400 mb-2 font-bold uppercase">Campaign Description</label>
                    <input type="text" value={newProjectDesc} onChange={(e) => setNewProjectDesc(e.target.value)} placeholder="Scope, targets, constraints..." className="w-full bg-cyber-black border border-cyber-red/30 focus:border-cyber-neon text-white rounded px-4 py-2.5 outline-none text-sm transition-all" />
                  </div>
                  <button type="submit" className="bg-cyber-red hover:bg-cyber-neon border border-cyber-accent text-white px-6 py-2.5 rounded font-bold transition-all text-sm flex items-center justify-center space-x-2">
                    <Plus className="w-4 h-4" /><span>CREATE PROJECT</span>
                  </button>
                </form>
              </div>
              <div className="grid grid-cols-2 gap-6">
                {projects.map((proj) => (
                  <div key={proj.id} className="bg-cyber-dark/40 border border-cyber-red/20 p-6 rounded-lg hover:border-cyber-red/60 transition-all glow-border">
                    <div className="flex justify-between items-start">
                      <div>
                        <h3 className="text-md font-bold text-white">{proj.name}</h3>
                        <p className="text-xs text-neutral-400 mt-2">{proj.description}</p>
                        <p className="text-3xs text-neutral-500 mt-4">ID: {proj.id} | CREATED: {new Date(proj.created_at).toLocaleString()}</p>
                      </div>
                      <button onClick={() => handleGenerateReport(proj.id)} className="bg-cyber-red/20 hover:bg-cyber-red border border-cyber-red/40 hover:border-cyber-neon text-white px-3 py-1.5 rounded text-xs transition-all font-semibold flex items-center space-x-1">
                        <FileText className="w-3.5 h-3.5" /><span>REPORT</span>
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* ===================== WORKSPACES ===================== */}
          {activeTab === "workspaces" && (
            <div className="space-y-6">
              <div className="grid grid-cols-3 gap-6">
                <div className="col-span-1 bg-cyber-dark/40 border border-cyber-red/20 p-6 rounded-lg">
                  <h2 className="text-lg font-bold text-white mb-4 border-b border-cyber-red/20 pb-2">📂 SETUP WORKSPACE</h2>
                  <form onSubmit={handleCreateWorkspace} className="space-y-4">
                    <div>
                      <label className="block text-xs text-neutral-400 mb-2 font-bold uppercase">Parent Project</label>
                      <select value={selectedProject} onChange={(e) => setSelectedProject(e.target.value)} className="w-full bg-cyber-black border border-cyber-red/30 text-white rounded px-4 py-2.5 outline-none text-sm">
                        <option value="">-- Choose Project --</option>
                        {projects.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
                      </select>
                    </div>
                    <div>
                      <label className="block text-xs text-neutral-400 mb-2 font-bold uppercase">Workspace Name</label>
                      <input type="text" value={newWorkspaceName} onChange={(e) => setNewWorkspaceName(e.target.value)} placeholder="Core server scan..." className="w-full bg-cyber-black border border-cyber-red/30 text-white rounded px-4 py-2.5 outline-none text-sm" />
                    </div>
                    <div>
                      <label className="block text-xs text-neutral-400 mb-2 font-bold uppercase">Root Path</label>
                      <input type="text" value={newWorkspacePath} onChange={(e) => setNewWorkspacePath(e.target.value)} placeholder="/data/targets/..." className="w-full bg-cyber-black border border-cyber-red/30 text-white rounded px-4 py-2.5 outline-none text-sm" />
                    </div>
                    <div>
                      <label className="block text-xs text-neutral-400 mb-2 font-bold uppercase">Description</label>
                      <textarea value={newWorkspaceDesc} onChange={(e) => setNewWorkspaceDesc(e.target.value)} placeholder="Scopes or keys..." className="w-full bg-cyber-black border border-cyber-red/30 text-white rounded px-4 py-2.5 outline-none text-sm h-20" />
                    </div>
                    <button type="submit" className="w-full bg-cyber-red hover:bg-cyber-neon border border-cyber-accent text-white px-6 py-2.5 rounded font-bold transition-all text-sm">INITIALIZE WORKSPACE</button>
                  </form>
                </div>
                <div className="col-span-2 space-y-6">
                  <div className="bg-cyber-dark/40 border border-cyber-red/20 p-6 rounded-lg">
                    <h2 className="text-lg font-bold text-white mb-4 border-b border-cyber-red/20 pb-2">Active Workspaces</h2>
                    <div className="grid grid-cols-2 gap-4">
                      {workspaces.map((ws) => (
                        <div key={ws.id} onClick={() => setSelectedWorkspace(ws.id)} className={`p-4 border rounded cursor-pointer transition-all ${selectedWorkspace === ws.id ? "bg-cyber-red/15 border-cyber-neon glow-border" : "bg-cyber-black/40 border-neutral-800 hover:border-cyber-red/40"}`}>
                          <h3 className="font-bold text-white">{ws.name}</h3>
                          <p className="text-xs text-neutral-400 mt-1">{ws.path}</p>
                          <p className="text-3xs text-neutral-500 mt-2">Project: {projects.find(p => p.id === ws.project_id)?.name || "Unknown"}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* ===================== TASKS ===================== */}
          {activeTab === "tasks" && (
            <div className="space-y-6">
              <div className="bg-cyber-dark/40 border border-cyber-red/20 p-6 rounded-lg">
                <h2 className="text-lg font-bold text-white mb-4 border-b border-cyber-red/20 pb-2">⚙️ ORCHESTRATION PIPELINES</h2>
                <div className="space-y-4">
                  {tasks.length === 0 ? <p className="text-sm text-neutral-500">No tasks running.</p> : tasks.map((task) => (
                    <div key={task.id} className="bg-cyber-black/40 border border-neutral-800 p-6 rounded-lg hover:border-cyber-red/20 transition-all">
                      <div className="flex justify-between items-start">
                        <div>
                          <div className="flex items-center space-x-3">
                            <h3 className="font-extrabold text-white">{task.title}</h3>
                            <span className={`px-2 py-0.5 rounded text-2xs font-bold ${getStatusBadge(task.status)}`}>{task.status}</span>
                          </div>
                          <p className="text-xs text-neutral-400 mt-2">{task.description}</p>
                          <p className="text-3xs text-neutral-500 mt-3">ATTEMPTS: {task.retry_count}/{task.max_retries}</p>
                        </div>
                        {task.status === "FAILED" && (
                          <button onClick={() => handleRetryTask(task.id)} className="bg-cyber-red/20 hover:bg-cyber-red border border-cyber-red/40 text-white px-3 py-1.5 rounded text-xs font-semibold flex items-center space-x-1">
                            <RefreshCw className="w-3.5 h-3.5" /><span>RETRY</span>
                          </button>
                        )}
                      </div>
                      {task.result && task.result.traces && (
                        <div className="mt-4 pt-4 border-t border-neutral-900">
                          <span className="text-3xs text-cyber-neon font-bold uppercase tracking-wider block mb-2">Execution trace:</span>
                          <div className="bg-cyber-black p-4 rounded text-2xs text-cyan-400 border border-neutral-900 overflow-x-auto max-h-[150px]">
                            {task.result.traces.map((tr: any, idx: number) => (
                              <div key={idx} className="mb-2 last:mb-0">
                                <span className="text-cyber-red">[{tr.step_name}]</span> {tr.input} {'→'} {tr.output}
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                      {task.error && (
                        <div className="mt-4 pt-4 border-t border-neutral-900">
                          <pre className="bg-red-950/20 p-4 rounded text-2xs text-red-300 border border-red-950 overflow-x-auto">{task.error}</pre>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* ===================== FINDINGS ===================== */}
          {activeTab === "findings" && (
            <div className="space-y-6">
              {/* Create Finding */}
              <div className="bg-cyber-dark/40 border border-cyber-red/20 p-6 rounded-lg">
                <h2 className="text-lg font-bold text-white mb-4 border-b border-cyber-red/20 pb-2">🔍 LOG NEW FINDING</h2>
                <form onSubmit={handleCreateFinding} className="space-y-4">
                  <div className="grid grid-cols-4 gap-4">
                    <div>
                      <label className="block text-xs text-neutral-400 mb-2 font-bold uppercase">Workspace</label>
                      <select value={selectedWorkspace} onChange={(e) => setSelectedWorkspace(e.target.value)} className="w-full bg-cyber-black border border-cyber-red/30 text-white rounded px-4 py-2.5 outline-none text-sm">
                        <option value="">-- Select --</option>
                        {workspaces.map(w => <option key={w.id} value={w.id}>{w.name}</option>)}
                      </select>
                    </div>
                    <div className="col-span-2">
                      <label className="block text-xs text-neutral-400 mb-2 font-bold uppercase">Title</label>
                      <input type="text" value={newFindingTitle} onChange={(e) => setNewFindingTitle(e.target.value)} placeholder="e.g. SQL Injection on Login" className="w-full bg-cyber-black border border-cyber-red/30 focus:border-cyber-neon text-white rounded px-4 py-2.5 outline-none text-sm" />
                    </div>
                    <div>
                      <label className="block text-xs text-neutral-400 mb-2 font-bold uppercase">Severity</label>
                      <select value={newFindingSeverity} onChange={(e) => setNewFindingSeverity(e.target.value)} className="w-full bg-cyber-black border border-cyber-red/30 text-white rounded px-4 py-2.5 outline-none text-sm">
                        {["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"].map(s => <option key={s} value={s}>{s}</option>)}
                      </select>
                    </div>
                  </div>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="block text-xs text-neutral-400 mb-2 font-bold uppercase">Description</label>
                      <textarea value={newFindingDesc} onChange={(e) => setNewFindingDesc(e.target.value)} placeholder="Detailed description..." className="w-full bg-cyber-black border border-cyber-red/30 text-white rounded px-4 py-2.5 outline-none text-sm h-20" />
                    </div>
                    <div>
                      <label className="block text-xs text-neutral-400 mb-2 font-bold uppercase">Impact</label>
                      <textarea value={newFindingImpact} onChange={(e) => setNewFindingImpact(e.target.value)} placeholder="Business/security impact..." className="w-full bg-cyber-black border border-cyber-red/30 text-white rounded px-4 py-2.5 outline-none text-sm h-20" />
                    </div>
                  </div>
                  <div className="grid grid-cols-3 gap-4 items-end">
                    <div>
                      <label className="block text-xs text-neutral-400 mb-2 font-bold uppercase">Tags (comma-separated)</label>
                      <input type="text" value={newFindingTags} onChange={(e) => setNewFindingTags(e.target.value)} placeholder="xss, injection, owasp" className="w-full bg-cyber-black border border-cyber-red/30 text-white rounded px-4 py-2.5 outline-none text-sm" />
                    </div>
                    <div>
                      <label className="block text-xs text-neutral-400 mb-2 font-bold uppercase">Remediation</label>
                      <input type="text" value={newFindingRemediation} onChange={(e) => setNewFindingRemediation(e.target.value)} placeholder="Fix recommendation..." className="w-full bg-cyber-black border border-cyber-red/30 text-white rounded px-4 py-2.5 outline-none text-sm" />
                    </div>
                    <button type="submit" className="bg-cyber-red hover:bg-cyber-neon border border-cyber-accent text-white px-6 py-2.5 rounded font-bold transition-all text-sm flex items-center justify-center space-x-2">
                      <Plus className="w-4 h-4" /><span>LOG FINDING</span>
                    </button>
                  </div>
                </form>
              </div>

              {/* Findings List */}
              <div className="space-y-4">
                {findings.length === 0 ? <p className="text-sm text-neutral-500">No findings logged.</p> : findings.map((find) => (
                  <div key={find.id} className="bg-cyber-dark/40 border border-cyber-red/20 p-6 rounded-lg hover:border-cyber-red/40 transition-all">
                    <div className="flex justify-between items-start">
                      <div className="flex-1">
                        <div className="flex items-center space-x-3 flex-wrap gap-y-2">
                          <span className={`px-2 py-0.5 text-2xs rounded-full font-bold uppercase ${getSeverityBadge(find.severity)}`}>{find.severity}</span>
                          <h3 className="font-extrabold text-white">{find.title}</h3>
                          <span className={`px-2 py-0.5 text-2xs rounded font-bold ${getStatusBadge(find.status)}`}>{find.status}</span>
                          {find.cvss_score != null && <span className="text-2xs bg-neutral-900 text-neutral-300 px-2 py-0.5 rounded border border-neutral-700">CVSS: {find.cvss_score}</span>}
                        </div>
                        <p className="text-xs text-neutral-400 mt-2">{find.description}</p>
                        <div className="flex items-center space-x-4 mt-3 flex-wrap gap-y-1">
                          {find.tags && find.tags.length > 0 && (
                            <div className="flex items-center space-x-1">
                              <Tag className="w-3 h-3 text-neutral-500" />
                              {find.tags.map((tag, idx) => (
                                <span key={idx} className="text-3xs bg-cyber-red/10 text-cyber-red border border-cyber-red/30 px-1.5 py-0.5 rounded">{tag}</span>
                              ))}
                            </div>
                          )}
                          {find.assigned_to && <span className="text-3xs text-neutral-500">Assigned: <span className="text-white">{find.assigned_to}</span></span>}
                        </div>
                        {find.impact && <p className="text-xs text-neutral-300 mt-2"><strong className="text-cyber-neon">Impact:</strong> {find.impact}</p>}
                        {find.remediation && <p className="text-xs text-neutral-300 mt-1"><strong className="text-green-400">Remediation:</strong> {find.remediation}</p>}
                      </div>
                      <div className="flex flex-col space-y-1 ml-4">
                        {(statusTransitions[find.status] || []).map((next) => (
                          <button key={next} onClick={() => handleTransitionFinding(find.id, next)} className="text-2xs bg-cyber-dark border border-neutral-700 hover:border-cyber-neon text-neutral-300 hover:text-white px-2 py-1 rounded transition-all flex items-center space-x-1">
                            <ChevronRight className="w-3 h-3" /><span>{next.replace("_", " ")}</span>
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* ===================== EVIDENCE ===================== */}
          {activeTab === "evidence" && (
            <div className="space-y-6">
              <div className="bg-cyber-dark/40 border border-cyber-red/20 p-6 rounded-lg">
                <h2 className="text-lg font-bold text-white mb-4 border-b border-cyber-red/20 pb-2">🗂️ EVIDENCE TIMELINE</h2>
                <div className="space-y-4">
                  {evidence.length === 0 ? <p className="text-sm text-neutral-500">No evidence collected.</p> : evidence.map((ev) => {
                    const finding = findings.find(f => f.id === ev.finding_id);
                    return (
                      <div key={ev.id} className="bg-cyber-black/40 border border-neutral-800 p-5 rounded-lg hover:border-cyber-red/20 transition-all relative">
                        <div className="absolute left-0 top-0 bottom-0 w-1 bg-cyber-red/40 rounded-l-lg" />
                        <div className="pl-4">
                          <div className="flex justify-between items-start">
                            <div>
                              <div className="flex items-center space-x-3">
                                <span className="text-2xs bg-cyan-950 text-cyan-300 border border-cyan-800 px-2 py-0.5 rounded font-bold uppercase">{ev.type}</span>
                                <h3 className="font-bold text-white text-sm">{ev.name}</h3>
                              </div>
                              {finding && <p className="text-3xs text-neutral-500 mt-1">Finding: <span className="text-white">{finding.title}</span></p>}
                            </div>
                            <div className="text-right text-3xs text-neutral-500">
                              {ev.captured_at && <p>Captured: {new Date(ev.captured_at).toLocaleString()}</p>}
                              <p>Added: {new Date(ev.created_at).toLocaleString()}</p>
                            </div>
                          </div>
                          {ev.notes && <p className="text-xs text-neutral-300 mt-3 italic border-l-2 border-cyber-red/30 pl-3">{ev.notes}</p>}
                          {ev.content && (
                            <pre className="mt-3 bg-cyber-black p-4 rounded text-2xs text-cyan-400 border border-neutral-900 overflow-x-auto max-h-[200px]">{ev.content}</pre>
                          )}
                          {ev.file_path && (
                            <div className="mt-3 flex items-center space-x-2 text-xs">
                              <Download className="w-3.5 h-3.5 text-neutral-400" />
                              <span className="text-neutral-400">{ev.file_path}</span>
                              {ev.file_size && <span className="text-neutral-600">({(ev.file_size / 1024).toFixed(1)} KB)</span>}
                              {ev.mime_type && <span className="text-neutral-600">{ev.mime_type}</span>}
                            </div>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
          )}

          {/* ===================== REPORTS ===================== */}
          {activeTab === "reports" && (
            <div className="grid grid-cols-3 gap-6">
              <div className="col-span-1 bg-cyber-dark/40 border border-cyber-red/20 p-6 rounded-lg">
                <h2 className="text-lg font-bold text-white mb-4 border-b border-cyber-red/20 pb-2">Report Compiler</h2>
                <div className="space-y-4">
                  <div>
                    <label className="block text-xs text-neutral-400 mb-2 font-bold uppercase">Project</label>
                    <select value={selectedProject} onChange={(e) => setSelectedProject(e.target.value)} className="w-full bg-cyber-black border border-cyber-red/30 text-white rounded px-4 py-2.5 outline-none text-sm">
                      <option value="">-- Choose Project --</option>
                      {projects.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs text-neutral-400 mb-2 font-bold uppercase">Template</label>
                    <div className="grid grid-cols-2 gap-2">
                      {[
                        { key: "executive_summary", label: "Executive" },
                        { key: "technical", label: "Technical" },
                        { key: "hackerone", label: "HackerOne" },
                        { key: "bugcrowd", label: "Bugcrowd" },
                      ].map((t) => (
                        <button key={t.key} type="button" onClick={() => setReportTemplate(t.key)} className={`px-3 py-2 text-xs font-semibold rounded border transition-all ${reportTemplate === t.key ? "bg-cyber-red border-cyber-neon text-white" : "bg-cyber-black/40 border-neutral-800 hover:border-cyber-red/40"}`}>{t.label}</button>
                      ))}
                    </div>
                  </div>
                  <div>
                    <label className="block text-xs text-neutral-400 mb-2 font-bold uppercase">Format</label>
                    <div className="grid grid-cols-2 gap-2">
                      {["MARKDOWN", "HTML"].map((f) => (
                        <button key={f} type="button" onClick={() => setReportFormat(f)} className={`px-3 py-2 text-xs font-semibold rounded border transition-all ${reportFormat === f ? "bg-cyber-red border-cyber-neon text-white" : "bg-cyber-black/40 border-neutral-800 hover:border-cyber-red/40"}`}>{f}</button>
                      ))}
                    </div>
                  </div>
                  <button onClick={() => handleGenerateReport(selectedProject)} disabled={!selectedProject} className="w-full bg-cyber-red hover:bg-cyber-neon disabled:bg-neutral-800 disabled:text-neutral-500 border border-cyber-accent text-white px-6 py-2.5 rounded font-bold transition-all text-sm flex items-center justify-center space-x-2">
                    <Plus className="w-4 h-4" /><span>COMPILE REPORT</span>
                  </button>
                </div>
              </div>
              <div className="col-span-2 bg-cyber-dark/40 border border-cyber-red/20 p-6 rounded-lg">
                <h2 className="text-lg font-bold text-white mb-4 border-b border-cyber-red/20 pb-2">Compiled Reports</h2>
                <div className="space-y-4">
                  {reports.length === 0 ? <p className="text-sm text-neutral-500">No reports generated yet.</p> : reports.map((rep) => (
                    <div key={rep.id} className="bg-cyber-black/40 border border-neutral-800 p-4 rounded-lg flex justify-between items-center hover:border-cyber-red/25 transition-all">
                      <div>
                        <h3 className="font-bold text-white text-sm">{rep.title}</h3>
                        <p className="text-2xs text-neutral-400 mt-1">{rep.summary}</p>
                        <div className="flex items-center space-x-3 mt-2">
                          <span className="text-3xs bg-neutral-900 text-neutral-300 px-2 py-0.5 rounded border border-neutral-700">{rep.format}</span>
                          {rep.template && <span className="text-3xs bg-cyber-red/10 text-cyber-red px-2 py-0.5 rounded border border-cyber-red/30">{rep.template}</span>}
                        </div>
                      </div>
                      <a href="#" onClick={(e) => { e.preventDefault(); showSuccess(`Downloaded: ${rep.path}`); }} className="bg-cyber-red/10 border border-cyber-red/30 hover:border-cyber-neon p-2 rounded text-cyber-neon hover:bg-cyber-red transition-all">
                        <Download className="w-4 h-4" />
                      </a>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* ===================== APPROVALS ===================== */}
          {activeTab === "approvals" && (
            <div className="space-y-6">
              {/* Submit Approval */}
              <div className="bg-cyber-dark/40 border border-cyber-red/20 p-6 rounded-lg">
                <h2 className="text-lg font-bold text-white mb-4 border-b border-cyber-red/20 pb-2">🛡️ SUBMIT APPROVAL REQUEST</h2>
                <form onSubmit={handleCreateApproval} className="grid grid-cols-4 gap-4 items-end">
                  <div>
                    <label className="block text-xs text-neutral-400 mb-2 font-bold uppercase">Project</label>
                    <select value={selectedProject} onChange={(e) => setSelectedProject(e.target.value)} className="w-full bg-cyber-black border border-cyber-red/30 text-white rounded px-4 py-2.5 outline-none text-sm">
                      <option value="">-- Select --</option>
                      {projects.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs text-neutral-400 mb-2 font-bold uppercase">Action Type</label>
                    <select value={newApprovalType} onChange={(e) => setNewApprovalType(e.target.value)} className="w-full bg-cyber-black border border-cyber-red/30 text-white rounded px-4 py-2.5 outline-none text-sm">
                      {["active_scan", "fuzzing", "enumeration", "verification", "data_export"].map(t => <option key={t} value={t}>{t.replace("_", " ")}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs text-neutral-400 mb-2 font-bold uppercase">Description</label>
                    <input type="text" value={newApprovalDesc} onChange={(e) => setNewApprovalDesc(e.target.value)} placeholder="What needs approval..." className="w-full bg-cyber-black border border-cyber-red/30 text-white rounded px-4 py-2.5 outline-none text-sm" />
                  </div>
                  <button type="submit" className="bg-cyber-red hover:bg-cyber-neon border border-cyber-accent text-white px-6 py-2.5 rounded font-bold transition-all text-sm">SUBMIT</button>
                </form>
              </div>

              {/* Pending */}
              <div className="bg-cyber-dark/40 border border-cyber-red/20 p-6 rounded-lg">
                <h2 className="text-lg font-bold text-white mb-4 border-b border-cyber-red/20 pb-2">⏳ PENDING APPROVALS</h2>
                <div className="space-y-4">
                  {approvals.filter(a => a.status === "PENDING").length === 0 ? <p className="text-sm text-neutral-500">No pending approvals.</p> : approvals.filter(a => a.status === "PENDING").map((req) => (
                    <div key={req.id} className="bg-cyber-black/40 border border-yellow-900/40 p-5 rounded-lg flex justify-between items-center">
                      <div>
                        <div className="flex items-center space-x-3">
                          <span className="text-2xs bg-yellow-950 text-yellow-300 border border-yellow-800 px-2 py-0.5 rounded font-bold uppercase">{req.action_type.replace("_", " ")}</span>
                          <span className={`px-2 py-0.5 text-2xs rounded font-bold ${getStatusBadge(req.status)}`}>{req.status}</span>
                        </div>
                        <p className="text-sm text-white mt-2 font-semibold">{req.action_description}</p>
                        <p className="text-3xs text-neutral-500 mt-1">By: {req.requested_by} | {new Date(req.created_at).toLocaleString()}</p>
                      </div>
                      <div className="flex space-x-2">
                        <button onClick={() => handleReviewApproval(req.id, "APPROVED")} className="bg-green-950 hover:bg-green-900 border border-green-800 text-green-300 px-4 py-2 rounded text-xs font-bold transition-all flex items-center space-x-1">
                          <CheckCircle className="w-3.5 h-3.5" /><span>APPROVE</span>
                        </button>
                        <button onClick={() => handleReviewApproval(req.id, "REJECTED")} className="bg-red-950 hover:bg-red-900 border border-red-800 text-red-300 px-4 py-2 rounded text-xs font-bold transition-all flex items-center space-x-1">
                          <XCircle className="w-3.5 h-3.5" /><span>REJECT</span>
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* History */}
              <div className="bg-cyber-dark/40 border border-cyber-red/20 p-6 rounded-lg">
                <h2 className="text-lg font-bold text-white mb-4 border-b border-cyber-red/20 pb-2">📋 APPROVAL HISTORY</h2>
                <div className="space-y-3">
                  {approvals.filter(a => a.status !== "PENDING").length === 0 ? <p className="text-sm text-neutral-500">No reviewed approvals.</p> : approvals.filter(a => a.status !== "PENDING").map((req) => (
                    <div key={req.id} className="bg-cyber-black/40 border border-neutral-800 p-4 rounded-lg flex justify-between items-center">
                      <div>
                        <div className="flex items-center space-x-3">
                          <span className="text-2xs text-neutral-400 uppercase">{req.action_type.replace("_", " ")}</span>
                          <span className={`px-2 py-0.5 text-2xs rounded font-bold ${getStatusBadge(req.status)}`}>{req.status}</span>
                        </div>
                        <p className="text-xs text-white mt-1">{req.action_description}</p>
                        {req.review_notes && <p className="text-3xs text-neutral-400 mt-1 italic">Note: {req.review_notes}</p>}
                      </div>
                      <div className="text-right text-3xs text-neutral-500">
                        <p>By: {req.reviewed_by}</p>
                        <p>{req.reviewed_at ? new Date(req.reviewed_at).toLocaleString() : ""}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* ===================== AGENTS ===================== */}
          {activeTab === "agents" && (
            <div className="space-y-6">
              <div className="grid grid-cols-3 gap-6">
                <div className="col-span-1 bg-cyber-dark/40 border border-cyber-red/20 p-6 rounded-lg">
                  <h2 className="text-lg font-bold text-white mb-4 border-b border-cyber-red/20 pb-2">Agent Registry</h2>
                  <div className="space-y-3">
                    {agents.map((agent, i) => (
                      <div key={i} className="bg-cyber-black/40 border border-neutral-800 p-4 rounded">
                        <div className="flex items-center space-x-2 text-white font-bold">
                          <Terminal className="w-4 h-4 text-cyber-neon" />
                          <span>{agent.name}</span>
                        </div>
                        <p className="text-xs text-neutral-400 mt-2">{agent.description}</p>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="col-span-2 bg-cyber-dark/40 border border-cyber-red/20 p-6 rounded-lg">
                  <h2 className="text-lg font-bold text-white mb-4 border-b border-cyber-red/20 pb-2">Agent Run Traces</h2>
                  <div className="space-y-4">
                    {agentRuns.length === 0 ? <p className="text-sm text-neutral-500">No agent runs.</p> : agentRuns.map((run) => (
                      <div key={run.id} className="bg-cyber-black/40 border border-neutral-800 p-5 rounded-lg">
                        <div className="flex justify-between items-center border-b border-neutral-900 pb-2 mb-3">
                          <div className="flex items-center space-x-2">
                            <span className="font-extrabold text-white">{run.agent_name.toUpperCase()}</span>
                            <span className={`px-2 py-0.5 rounded text-3xs font-bold ${getStatusBadge(run.status)}`}>{run.status}</span>
                          </div>
                          <span className="text-3xs text-neutral-500">{new Date(run.created_at).toLocaleString()}</span>
                        </div>
                        <div className="grid grid-cols-2 gap-4 text-xs">
                          <div>
                            <p className="text-neutral-400 font-bold uppercase text-2xs mb-1">Metrics</p>
                            <p className="text-white">Duration: <span className="text-cyber-neon font-bold">{run.duration_ms.toFixed(1)} ms</span></p>
                            <p className="text-white">Tokens: <span className="text-cyber-neon font-bold">{run.tokens_used}</span></p>
                          </div>
                          <div>
                            <p className="text-neutral-400 font-bold uppercase text-2xs mb-1">Inputs</p>
                            <pre className="bg-cyber-black/80 p-2 rounded text-neutral-300 text-3xs max-h-[80px] overflow-y-auto">{JSON.stringify(run.input_data, null, 2)}</pre>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
