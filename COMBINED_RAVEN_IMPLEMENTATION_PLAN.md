---
name: RAVEN Combined Implementation Plan
overview: "Unified plan covering: (1) Execution agent and consent-based system mitigation with dry run, rollback, and safety guards; (2) Complete nmap roster (quick/full/vuln); (3) Code scan via CodeQL with LLM-driven GitHub PR mitigation; (4) API vulnerability scan (over-exposure/IDOR) with GitHub PR mitigation. Testing uses sample code and app in raven-target; production connects to real GitHub."
todos: []
isProject: false
---

# RAVEN Combined Implementation Plan

This plan merges **Execution Agent & Consent Mitigation** with **Nmap Roster, CodeQL Code Scan, and API Vulnerability Scan with PR Mitigation**.

---

## Current State

- **Parent class**: [BaseOperationService](src/services/base_service.py) is the abstract base; only [MitigationService](src/services/mitigator_gateway/service.py) inherits it. [ScanService](src/services/scanner_gateway/service.py) does not extend it.
- **Mitigation flows**: (1) **SARIF/code**: `POST /api/mitigate` forwards to mitigator-service (port 8200). (2) **Gateway**: `MitigationService.execute_mitigation()` uses [SystemMitigator](src/services/mitigator_gateway/mitigators/system_mitigator.py) with `vulnerability_context`; returns recommendations/actions_taken but **no execution on target** and is **not** exposed by an API route.
- **Target container**: [docker-compose.yml](docker-compose.yml) defines `target-machine` as **raven-target** (profile demo). **raven-target is a throwaway container for testing only**; no code runs commands inside it via `docker exec` today.
- **Nmap**: ScanService supports `system-quick`, `system-full`, `system-vuln`. [SystemScannerService](src/services/scanner_gateway/scanners/system_service.py) maps only to `"quick"` or `"full"` — **system-vuln is run as "full"**. [scanner-service](scanner-service/app.py) already has quick, full, vuln commands.
- **Code scan**: [CodeScannerService](src/services/scanner_gateway/scanners/code_service.py) is a placeholder; no CodeQL, no GitHub PR flow.
- **API scan**: [APIMitigator](src/services/mitigator_gateway/mitigators/api_mitigator.py) exists; **no dedicated API vulnerability scanner** for over-exposure/IDOR.
- **Target assets**: [target/](target/) has PHP web app (www/); no sample API app or sample repo for code scan yet.

---

## Part A: Execution Agent and Consent-Based System Mitigation

### A.1 Architecture

```mermaid
sequenceDiagram
  participant Client
  participant API
  participant MitigationService
  participant Mitigators
  participant LLM
  participant ExecutionAgent
  participant TargetContainer

  Client->>API: POST /api/system-mitigate (consent, selected_issues)
  API->>MitigationService: execute_mitigation(..., user_consent_to_execute)
  MitigationService->>Mitigators: mitigate(vulnerability_context)
  Mitigators->>LLM: Generate remediation (recommendations + commands)
  Mitigators->>ExecutionAgent: run_commands(commands, dry_run=not consent)
  alt consent=true
    ExecutionAgent->>TargetContainer: docker exec (live)
    ExecutionAgent-->>MitigationService: output + rollback_script
  else consent=false
    ExecutionAgent->>TargetContainer: docker exec (run commands, capture output)
    ExecutionAgent-->>MitigationService: stdout/stderr + disclaimer
  end
  MitigationService->>API: result (output, rollback_available)
  API->>Client: response
```



### A.2 Execution Agent (New Component)

**Location**: `src/common/execution/` (or `src/services/execution_agent/`).

**Responsibilities**:

- **Run commands on target container**: Execute shell commands inside raven-target via Docker API (backend with socket) or dedicated **executor service** (HTTP `POST /execute`).
- **Dry run** (`user_consent_to_execute=False`): **Actually run** commands in raven-target, capture stdout/stderr, return output with disclaimer *"If these commands were executed, the following would happen"*. Container state may change; no rollback. Acceptable because **raven-target is throwaway for testing only**.
- **Live run**: Execute in sequence; on failure or unexpected output, **rollback** all previous commands (LLM provides rollback commands per step).
- **All-or-nothing**: One failure → rollback all. User can also request rollback after success.
- **Safety**: Blocklist (e.g. `rm -rf /`, `ufw disable`, `iptables -F`, paths like `/etc`, `/usr`, `mkfs`) unless `allow_dangerous_actions: bool` is set. **Document** in API and UI that `allow_dangerous_actions` enables risky operations and should require explicit user confirmation.

**Interface**: `run_commands(container_name, commands: list[dict], dry_run: bool, allow_dangerous: bool) -> ExecutionResult` with `cmd`, `rollback_cmd`, `description` per command. **Returns**: `output_per_command`, `success`, `rollback_performed`, `rollback_output`, `message` (e.g. dry-run disclaimer).

**Wire into**: [BaseOperationService](src/services/base_service.py) (optional execution agent access); MitigationService calls it after mitigator returns commands. Optionally refactor [ScanService](src/services/scanner_gateway/service.py) to extend BaseOperationService later so it can use the execution agent if needed.

### A.3 Command Generation (LLM)

- Extend [VulnerabilityRemediatorAgent](src/common/agents/implementations.py) or add **CommandGeneratorAgent** so system mitigation outputs `commands[]` with `cmd` and `rollback_cmd`. LLM prefers single command per fix; multiple vulnerabilities → ordered list.
- [SystemMitigator](src/services/mitigator_gateway/mitigators/system_mitigator.py): After WorkflowComposer, add command-generation step, then call execution agent.

### A.4 API and Request Model

- **SystemMitigationRequest**: `target`, `vulnerability_context` (or `scan_id`), `selected_issue_ids`/`selected_vulnerabilities`, `user_consent_to_execute`, `allow_dangerous_actions` (default False).
- **Routes**: `POST /api/system-mitigate`, `POST /api/system-mitigate/rollback` (user-triggered rollback by execution id).
- **MitigationService.execute_mitigation**: Add `user_consent_to_execute`, `allow_dangerous_actions`; pass to mitigator and execution agent.
- **BaseMitigator.mitigate**: Accept these in `**kwargs`.

### A.5 Dry Run Behavior (Confirmed)

Dry run = run commands in raven-target, capture stdout/stderr, return with disclaimer. Container state may change; no rollback. raven-target is throwaway for testing only.

---

## Part B: Complete Nmap Roster

**Goal**: All advertised types (`system-quick`, `system-full`, `system-vuln`) run the correct nmap variant.

**Change**: [src/services/scanner_gateway/scanners/system_service.py](src/services/scanner_gateway/scanners/system_service.py) — replace single-line mapping with explicit: `system-quick` → `quick`, `system-full` → `full`, `system-vuln` → `vuln`. Default to `full` for unknown variants. Pass mapped `nmap_type` to scanner service. Scanner-service already supports quick/full/vuln.

**Optional**: Align [ScanRequest](src/backend_api/models.py) / docs so clients send `system-quick` / `system-full` / `system-vuln`. For future expansion, [scanner-service/app.py](scanner-service/app.py) can add more command variants (e.g. version-only, stealth) and corresponding scan_type values.

---

## Part C: Code Scan (CodeQL) and Mitigation via GitHub PR

**Goal**: Run CodeQL on source; mitigation = LLM + tools to create branch, apply fixes, open GitHub PR. Credentials provided. Test with sample code in raven-target; production = real GitHub.

**Components**:

- **CodeQL runner**: Create DB + `codeql database analyze` → SARIF. Run in dedicated container or backend. Input: source path (or cloned repo path). Output: SARIF path/JSON.
- **CodeScannerService**: Replace placeholder; call CodeQL runner, normalize SARIF to vulnerabilities structure.
- **GitHub PR tools**: New `src/common/github/pr_tools.py`: create branch, commit files, open PR (PyGithub or REST). Token from request or env (`GITHUB_TOKEN`). Optional mock/dry run for testing (write patch to local path, fake PR URL).
- **LLM + PR**: Agent/tools consume CodeQL findings, generate fixes, call GitHub PR tools (or local write for testing).
- **API**: New request model (e.g. `source_path`, `repo_url`, optional `language`), route `POST /api/code-scan`. Mitigation for code: accept code-scan result/scan_id and trigger PR workflow with credentials.
- **Config/settings**: Optional `GITHUB_TOKEN`, `CODEQL_CLI_PATH` or image that includes CodeQL CLI. If CodeQL runs in a container, add a Dockerfile or use an image with CodeQL CLI (scanner-service or new codeql-service).
- **Sample code**: Add or document sample codebase in target/ or mounted volume for CodeQL testing.

---

## Part D: API Vulnerability Scan and Mitigation via PR

**Goal**: Scan API endpoints for over-exposure (IDOR, excessive data, missing auth); mitigation = LLM + GitHub PR (same credentials as code).

**Scan**: New [api_scanner.py](src/services/scanner_gateway/scanners/api_scanner.py): input base URL (optional OpenAPI spec), optional auth; call endpoints with altered IDs/params, compare responses; flag IDOR, oversized/sensitive responses. Output: structured vulnerabilities.

**Integration**: Register API scan type in ScanService and factory; new route `POST /api/api-scan` with `APIScanRequest` (target, optional spec, optional auth).

**Mitigation**: [APIMitigator](src/services/mitigator_gateway/mitigators/api_mitigator.py) consumes API scan results; LLM suggests fixes; **same GitHub PR tools** open PR with API fix. Credentials as in code scan.

**Sample API**: Add small REST API in target/ with intentional IDOR/over-exposure for testing.

---

## Credentials and Testing vs Production

- **GitHub**: Token (and optionally repo/owner) via request or env. Testing: mock PR or test repo; production: real token and PR creation.
- **Testing**: Sample code and sample API in/with raven-target; scans can run without GitHub; PR can be mocked.
- **Production**: Real repos/APIs; real GitHub token; real PRs.

---

## File and Component Summary (All Parts)


| Area                               | Files to add/modify                                                                                                                                                                                                                                                                                                                                         |
| ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Execution agent**                | New: `src/common/execution/agent.py`, `runner.py`, `safety.py`; optional executor-service with Docker socket                                                                                                                                                                                                                                                |
| **Base service**                   | [src/services/base_service.py](src/services/base_service.py): optional execution agent access                                                                                                                                                                                                                                                               |
| **System mitigation API**          | [src/backend_api/models.py](src/backend_api/models.py): SystemMitigationRequest; [src/backend_api/routes.py](src/backend_api/routes.py): POST /api/system-mitigate, POST /api/system-mitigate/rollback                                                                                                                                                      |
| **MitigationService / Mitigators** | [src/services/mitigator_gateway/service.py](src/services/mitigator_gateway/service.py): consent + dangerous flags, call execution agent; [SystemMitigator](src/services/mitigator_gateway/mitigators/system_mitigator.py): command generation + execution; [BaseMitigator](src/services/mitigator_gateway/mitigators/base.py): kwargs for consent/dangerous |
| **Command generation**             | New agent or extend VulnerabilityRemediator to output `commands[]` with `rollback_cmd`                                                                                                                                                                                                                                                                      |
| **Nmap roster**                    | [src/services/scanner_gateway/scanners/system_service.py](src/services/scanner_gateway/scanners/system_service.py): map system-quick→quick, system-full→full, system-vuln→vuln                                                                                                                                                                              |
| **CodeQL scan**                    | New CodeQL runner; [src/services/scanner_gateway/scanners/code_service.py](src/services/scanner_gateway/scanners/code_service.py): use runner, normalize SARIF; new route POST /api/code-scan and request model                                                                                                                                             |
| **GitHub PR**                      | New [src/common/github/pr_tools.py](src/common/github/pr_tools.py): create branch, commit, open PR; LLM tools that call them                                                                                                                                                                                                                                |
| **Code mitigation (PR)**           | Wire LLM to PR tools for code findings; credentials in request/env                                                                                                                                                                                                                                                                                          |
| **API scan**                       | New [src/services/scanner_gateway/scanners/api_scanner.py](src/services/scanner_gateway/scanners/api_scanner.py); ScanService + factory; POST /api/api-scan, APIScanRequest                                                                                                                                                                                 |
| **API mitigation (PR)**            | APIMitigator + same GitHub PR tools for API scan results                                                                                                                                                                                                                                                                                                    |
| **Sample assets**                  | Sample codebase and sample API app for raven-target (in target/ or mounted volume)                                                                                                                                                                                                                                                                          |
| **Config / Docker (CodeQL)**       | Settings: `GITHUB_TOKEN`, `CODEQL_CLI_PATH`; Docker: CodeQL CLI in container (scanner-service or codeql-service) if not on backend                                                                                                                                                                                                                          |


---

## Implementation Order (Combined)

1. **Nmap roster**: Fix mapping in `system_service.py` (quick/full/vuln).
2. **Execution agent core**: Safety module, runner (docker exec or executor-service client), ExecutionAgent with `run_commands`, rollback tracking, all-or-nothing.
3. **Wire execution agent**: BaseOperationService + MitigationService; add `user_consent_to_execute`, `allow_dangerous_actions` to `execute_mitigation`.
4. **Command generation**: LLM outputs `commands[]` with `rollback_cmd` for system mitigation.
5. **SystemMitigator**: Integrate command generation and execution agent; return execution and rollback info.
6. **System mitigation API**: SystemMitigationRequest, POST /api/system-mitigate, POST /api/system-mitigate/rollback.
7. **GitHub PR tools**: Implement `src/common/github/pr_tools.py` (branch, commit, open PR; token; optional mock).
8. **CodeQL runner**: Implement create DB + analyze; return SARIF.
9. **CodeScannerService**: Integrate CodeQL; normalize to vulnerabilities; POST /api/code-scan and request model.
10. **Code mitigation (PR)**: Wire LLM to GitHub PR tools for code findings.
11. **API vulnerability scanner**: Implement over-exposure/IDOR checks; register; POST /api/api-scan.
12. **API mitigation (PR)**: Wire API scan results to mitigation and PR creation.
13. **Sample code and API**: Add or document sample code and sample API app in raven-target.
14. **Optional**: Dedicated executor service with Docker socket if backend must not have Docker access.
