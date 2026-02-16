# API Specifications

This document defines the request and response schemas for all RAVEN API endpoints. All endpoints use JSON for request and response bodies.

**Base URL:** `http://localhost:8000`

**Content-Type:** `application/json`

---

## Table of Contents

1. [Scanning Endpoints](#scanning-endpoints)
   - [System Scan (Nmap)](#system-scan)
   - [Web Vulnerability Scan](#web-vulnerability-scan)
   - [Code Scanner (CodeQL)](#code-scanner)
   - [API Vulnerability Scan](#api-vulnerability-scan)
2. [Mitigation Endpoints](#mitigation-endpoints)
   - [Code Mitigation](#code-mitigation)
   - [System Mitigation](#system-mitigation)
   - [System Mitigation Rollback](#system-mitigation-rollback)
3. [Job Management](#job-management)
   - [Get Job Status](#get-job-status)
   - [List All Scans](#list-all-scans)
   - [List All Mitigations](#list-all-mitigations)
4. [Workflows](#workflows)

---

# Scanning Endpoints

## System Scan

Perform system/network scanning using Nmap to detect open ports, services, and vulnerabilities.

### Request

**Method:** `POST`

**Endpoint:** `/api/scan`

**Schema:**
```json
{
  "target": "string",             // Required. Target IP, hostname, or container name
  "scan_type": "string",          // Required. One of: system-quick, system-full, system-vuln
  "scan_id": "string"             // Optional. Unique identifier (auto-generated in dev mode)
}
```

**Examples:**

Quick scan:
```json
{
  "target": "raven-target",
  "scan_type": "system-quick"
}
```

Full scan with custom ID:
```json
{
  "target": "192.168.1.100",
  "scan_type": "system-full",
  "scan_id": "scan-20240217-full-001"
}
```

### Response

**Status Code:** `200 OK`

**Schema:**
```json
{
  "status": "string",             // Job status: queued, processing, completed, failed
  "scan_id": "string",            // Unique scan identifier
  "message": "string",            // Status message
  "target": "string"              // Target that was scanned
}
```

**Example:**
```json
{
  "status": "queued",
  "scan_id": "a1b2c3d4-e5f6-g7h8-i9j0-k1l2m3n4o5p6",
  "message": "Scan submitted successfully",
  "target": "raven-target"
}
```

---

## Web Vulnerability Scan

Scan web applications for vulnerabilities including XSS, SQL injection, directory enumeration, and configuration exposure.

### Request

**Method:** `POST`

**Endpoint:** `/api/web-vuln-scan`

**Schema:**
```json
{
  "target": "string"              // Required. Target URL (must include http:// or https://)
}
```

**Examples:**

```json
{
  "target": "http://raven-target"
}
```

```json
{
  "target": "https://vulnerable-site.local:8443"
}
```

### Response

**Status Code:** `200 OK`

**Schema:**
```json
{
  "status": "string",             // Job status: queued, processing, completed, failed
  "scan_id": "string",            // Unique scan identifier
  "message": "string",            // Status message
  "target": "string"              // Target URL that was scanned
}
```

**Example:**
```json
{
  "status": "queued",
  "scan_id": "b2c3d4e5-f6g7-h8i9-j0k1-l2m3n4o5p6q7",
  "message": "Scan submitted successfully",
  "target": "http://raven-target"
}
```

---

## Code Scanner

Analyze source code using CodeQL to identify security vulnerabilities.

### Request

**Method:** `POST`

**Endpoint:** `/api/code-scan/codeql`

**Schema:**
```json
{
  "repository_url": "string",     // Required. GitHub repository URL
  "target_branch": "string",      // Optional. Branch to analyze (default: main)
  "languages": ["string"],        // Optional. Languages to analyze (python, javascript, java, etc.)
  "rules_filter": "string"        // Optional. Rule filter (security, all, etc.)
}
```

**Examples:**

```json
{
  "repository_url": "https://github.com/example/vulnerable-repo",
  "target_branch": "main"
}
```

```json
{
  "repository_url": "https://github.com/example/multi-lang-repo",
  "target_branch": "develop",
  "languages": ["python", "javascript", "java"],
  "rules_filter": "security"
}
```

### Response

**Status Code:** `200 OK`

**Schema:**
```json
{
  "status": "string",             // Job status: queued, processing, completed, failed
  "scan_id": "string",            // Unique scan identifier
  "message": "string",            // Status message
  "target": "string"              // Repository URL that was scanned
}
```

**Example:**
```json
{
  "status": "queued",
  "scan_id": "c3d4e5f6-g7h8-i9j0-k1l2-m3n4o5p6q7r8",
  "message": "CodeQL scan submitted successfully",
  "target": "https://github.com/example/vulnerable-repo"
}
```

---

## API Vulnerability Scan

Test APIs for common vulnerabilities like IDOR, exposed endpoints, and sensitive data exposure.

### Request

**Method:** `POST`

**Endpoint:** `/api/api-scan`

**Schema:**
```json
{
  "target": "string",             // Required. API base endpoint URL
  "auth_token": "string",         // Optional. Authentication token if needed
  "scan_depth": "string"          // Optional. Scan depth: light, medium, deep
}
```

**Examples:**

```json
{
  "target": "http://raven-target:8080/api"
}
```

```json
{
  "target": "http://internal-api.example.com/v1",
  "auth_token": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "scan_depth": "deep"
}
```

### Response

**Status Code:** `200 OK`

**Schema:**
```json
{
  "status": "string",             // Job status: queued, processing, completed, failed
  "scan_id": "string",            // Unique scan identifier
  "message": "string",            // Status message
  "target": "string"              // API endpoint that was scanned
}
```

**Example:**
```json
{
  "status": "queued",
  "scan_id": "d4e5f6g7-h8i9-j0k1-l2m3-n4o5p6q7r8s9",
  "message": "API scan submitted successfully",
  "target": "http://raven-target:8080/api"
}
```

---

# Mitigation Endpoints

## Code Mitigation

Remediate vulnerabilities found in source code using AI agents.

### Request

**Method:** `POST`

**Endpoint:** `/api/mitigate-code`

**Schema:**
```json
{
  "sarif_report_path": "string",  // Required. Path to SARIF vulnerability report
  "source_code_path": "string",   // Required. Path to vulnerable source code
  "output_path": "string",        // Optional. Output directory (default: output)
  "source_language": "string",    // Optional. Language: python, php, java, etc. (default: python)
  "scan_id": "string",            // Optional. Link to parent scan job
  "mitigation_id": "string"       // Optional. External mitigation identifier
}
```

**Examples:**

Minimal request:
```json
{
  "sarif_report_path": "input/vulnerabilities_report.sarif",
  "source_code_path": "input/vulnerable_project"
}
```

Complete request:
```json
{
  "sarif_report_path": "/input/report.sarif",
  "source_code_path": "/input/project",
  "output_path": "/output",
  "source_language": "python",
  "scan_id": "scan-20240217-codeql-001",
  "mitigation_id": "mitigation-20240217-001"
}
```

### Response

**Status Code:** `200 OK`

**Schema:**
```json
{
  "status": "string",             // Job status: accepted, processing, completed, failed
  "workflow_id": "string",        // Unique mitigation job identifier
  "message": "string",            // Status message
  "output_path": "string",        // Optional. Path to mitigation output (when completed)
  "checkpoint_path": "string"     // Optional. Path to saved checkpoints (when completed)
}
```

**Example:**
```json
{
  "status": "accepted",
  "workflow_id": "mitigation-uuid-12345",
  "message": "Mitigation job submitted to Mitigator Service",
  "output_path": null,
  "checkpoint_path": null
}
```

---

## System Mitigation

Remediate system-level vulnerabilities discovered by Nmap scans.

### Request

**Method:** `POST`

**Endpoint:** `/api/system-mitigate`

**Schema:**
```json
{
  "target": "string",                           // Required. Target container/host name
  "vulnerability_context": {                    // Optional. Inline vulnerabilities (omit if using scan_id)
    "vulnerabilities": [{                       // List of vulnerability objects
      "id": "string",                           // Unique vulnerability ID
      "title": "string",                        // Vulnerability title
      "description": "string",                  // Detailed description
      "severity": "string",                     // Severity level
      "location": "string"                      // Location (e.g., port/service)
    }],
    "results": {}                               // Additional scan results
  },
  "scan_id": "string",                          // Optional. Reference completed scan (loads vulnerabilities)
  "selected_issue_ids": ["string"],             // Optional. Specific issues to mitigate
  "selected_vulnerabilities": [{                // Optional. Specific vulnerability objects
    "id": "string",
    "title": "string"
  }],
  "user_consent_to_execute": "boolean",         // Required. If true: execute remediation, false: dry-run
  "allow_dangerous_actions": "boolean"          // Optional. Allow firewall/OS-level changes (default: false)
}
```

**Examples:**

Dry-run with inline vulnerabilities:
```json
{
  "target": "raven-target",
  "vulnerability_context": {
    "vulnerabilities": [
      {
        "id": "port-22",
        "title": "SSH Port Open",
        "description": "TCP port 22 is accessible",
        "severity": "medium",
        "location": "tcp://raven-target:22"
      }
    ],
    "results": {}
  },
  "user_consent_to_execute": false
}
```

Using scan reference:
```json
{
  "target": "raven-target",
  "scan_id": "scan-20240217-vuln-001",
  "user_consent_to_execute": false,
  "allow_dangerous_actions": false
}
```

With execution:
```json
{
  "target": "raven-target",
  "scan_id": "scan-20240217-vuln-001",
  "user_consent_to_execute": true,
  "allow_dangerous_actions": false,
  "selected_issue_ids": ["issue-001", "issue-002"]
}
```

### Response

**Status Code:** `200 OK`

**Schema:**
```json
{
  "status": "string",             // Job status: accepted, processing, completed, failed
  "workflow_id": "string",        // Unique mitigation job identifier
  "message": "string",            // Status message
  "commands_executed": [{         // Commands that were/will be executed
    "remediation_cmd": "string",  // The remediation command
    "rollback_cmd": "string",     // Rollback command if needed
    "status": "string"            // Execution status
  }],
  "errors": ["string"]            // Any errors encountered
}
```

**Example:**
```json
{
  "status": "accepted",
  "workflow_id": "mitigation-system-uuid-12345",
  "message": "System mitigation job submitted",
  "commands_executed": [],
  "errors": []
}
```

---

## System Mitigation Rollback

Undo previous system mitigation changes by running rollback commands.

### Request

**Method:** `POST`

**Endpoint:** `/api/system-mitigate/rollback`

**Schema:**
```json
{
  "target": "string",             // Required. Target container/host name
  "commands": [{                  // Required. List of rollback commands
    "original_cmd": "string",     // Original remediation command
    "rollback_cmd": "string"      // Rollback command to undo the change
  }],
  "allow_dangerous_actions": "boolean"  // Optional. Allow dangerous rollback operations (default: false)
}
```

**Example:**
```json
{
  "target": "raven-target",
  "commands": [
    {
      "original_cmd": "ufw disable",
      "rollback_cmd": "ufw enable"
    },
    {
      "original_cmd": "systemctl stop ssh",
      "rollback_cmd": "systemctl start ssh"
    }
  ],
  "allow_dangerous_actions": false
}
```

### Response

**Status Code:** `200 OK`

**Schema:**
```json
{
  "status": "string",             // Job status: accepted, processing, completed, failed
  "workflow_id": "string",        // Unique rollback job identifier
  "message": "string",            // Status message
  "rollback_results": [{          // Results of rollback commands
    "rollback_cmd": "string",     // Command that was executed
    "output": "string",           // Command output
    "success": "boolean"          // Whether command succeeded
  }],
  "errors": ["string"]            // Any errors encountered
}
```

**Example:**
```json
{
  "status": "accepted",
  "workflow_id": "rollback-uuid-12345",
  "message": "Rollback job submitted",
  "rollback_results": [],
  "errors": []
}
```

---

# Job Management

## Get Job Status

Retrieve the status and results of a scan or mitigation job.

### Request

**Method:** `GET`

**Endpoint:** `/api/jobs/{job_id}`

**Path Parameters:**
```
job_id: string  // The job ID from a scan or mitigation submission
```

**Example Request:**
```
GET /api/jobs/a1b2c3d4-e5f6-g7h8-i9j0-k1l2m3n4o5p6
```

### Response

**Status Code:** `200 OK`

**Schema:**
```json
{
  "job_id": "string",             // Job identifier
  "job_type": "string",           // Job type: scan or mitigation
  "status": "string",             // Current status: queued, processing, completed, failed
  "target": "string",             // Target being scanned/mitigated
  "created_at": "string",         // ISO 8601 creation timestamp
  "updated_at": "string",         // ISO 8601 last update timestamp
  "result": {},                   // Job results (available when completed)
  "error": "string"               // Error message if failed
}
```

**Example (Processing):**
```json
{
  "job_id": "a1b2c3d4-e5f6-g7h8-i9j0-k1l2m3n4o5p6",
  "job_type": "scan",
  "status": "processing",
  "target": "raven-target",
  "created_at": "2024-02-17T10:30:00Z",
  "updated_at": "2024-02-17T10:31:00Z",
  "result": null,
  "error": null
}
```

**Example (Completed):**
```json
{
  "job_id": "a1b2c3d4-e5f6-g7h8-i9j0-k1l2m3n4o5p6",
  "job_type": "scan",
  "status": "completed",
  "target": "raven-target",
  "created_at": "2024-02-17T10:30:00Z",
  "updated_at": "2024-02-17T10:35:00Z",
  "result": {
    "status": "done",
    "target": "raven-target",
    "vulnerabilities": [
      {
        "title": "HTTP Service Exposed",
        "description": "Port 80 is open",
        "severity": "medium",
        "location": "tcp://raven-target:80"
      }
    ],
    "results": {
      "summary": {
        "critical": 0,
        "high": 1,
        "medium": 2,
        "low": 1
      }
    }
  },
  "error": null
}
```

---

## List All Scans

Retrieve a paginated list of all scanning jobs with their current status.

### Request

**Method:** `GET`

**Endpoint:** `/api/scans`

**No parameters required**

### Response

**Status Code:** `200 OK`

**Schema:**
```json
{
  "scans": [{                     // List of scan summaries
    "job_id": "string",           // Unique scan identifier
    "status": "string",           // Current status: queued, processing, completed, failed
    "target": "string",           // Target that was scanned
    "scan_type": "string",        // Scan type: system, web, codeql, api
    "created_at": "string",       // ISO 8601 creation timestamp
    "updated_at": "string",       // ISO 8601 last update timestamp
    "errors": "string"            // Error message if failed
  }],
  "total": "integer"              // Total number of scans
}
```

**Example:**
```json
{
  "scans": [
    {
      "job_id": "b2c3d4e5-f6g7-h8i9-j0k1-l2m3n4o5p6q7",
      "status": "completed",
      "target": "raven-target",
      "scan_type": "web",
      "created_at": "2024-02-17T10:15:00Z",
      "updated_at": "2024-02-17T10:25:00Z",
      "errors": null
    },
    {
      "job_id": "a1b2c3d4-e5f6-g7h8-i9j0-k1l2m3n4o5p6",
      "status": "processing",
      "target": "raven-target",
      "scan_type": "system",
      "created_at": "2024-02-17T10:30:00Z",
      "updated_at": "2024-02-17T10:31:00Z",
      "errors": null
    }
  ],
  "total": 2
}
```

---

## List All Mitigations

Retrieve a paginated list of all mitigation jobs with their current status.

### Request

**Method:** `GET`

**Endpoint:** `/api/mitigations`

**No parameters required**

### Response

**Status Code:** `200 OK`

**Schema:**
```json
{
  "mitigations": [{               // List of mitigation summaries
    "job_id": "string",           // Unique mitigation identifier
    "status": "string",           // Current status: accepted, processing, completed, failed
    "target": "string",           // Target being mitigated
    "mitigation_type": "string",  // Type: code or system
    "created_at": "string",       // ISO 8601 creation timestamp
    "updated_at": "string",       // ISO 8601 last update timestamp
    "errors": "string"            // Error message if failed
  }],
  "total": "integer"              // Total number of mitigations
}
```

**Example:**
```json
{
  "mitigations": [
    {
      "job_id": "mitigation-uuid-12345",
      "status": "completed",
      "target": "raven-target",
      "mitigation_type": "code",
      "created_at": "2024-02-17T11:00:00Z",
      "updated_at": "2024-02-17T11:45:00Z",
      "errors": null
    },
    {
      "job_id": "mitigation-system-uuid-12346",
      "status": "processing",
      "target": "raven-target",
      "mitigation_type": "system",
      "created_at": "2024-02-17T11:50:00Z",
      "updated_at": "2024-02-17T11:51:00Z",
      "errors": null
    }
  ],
  "total": 2
}
```

---

# Workflows

## System Vulnerability Scanning and Remediation

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │
       │ POST /api/scan
       │ { target, scan_type }
       ▼
   ┌────────────┐
   │  Backend   │
   │   Queue    │
   └──────┬─────┘
          │
          │ Job submitted
          │ Returns scan_id
          │
          │ ┌─────────────────────┐
          │ │ Scan Processing     │
          │ │ (Background)        │
          │ │ - Run Nmap          │
          │ │ - Parse results     │
          │ │ - Store in Redis    │
          │ └─────────────────────┘
          │
       ┌──┴──┐
       │     │ Client polls GET /api/jobs/{scan_id}
       │     │ Returns: queued, processing, completed, failed
       │     │
       ▼     ▼
   ┌────────────┐
   │   Results  │
   │   Ready    │
   └────────────┘
       │
       │ POST /api/system-mitigate
       │ { target, scan_id, user_consent_to_execute }
       ▼
   ┌──────────────┐
   │ Mitigation   │
   │ Processing   │
   │ - Analyze    │
   │ - Plan fixes │
   │ - Execute    │
   │ - Log output │
   └──────────────┘
       │
       │ GET /api/jobs/{workflow_id}
       │ Poll for completion
       │
       ▼
   ┌──────────────┐
   │  Remediation │
   │   Complete   │
   │   Results    │
   │   Available  │
   └──────────────┘
```

## Web Application Vulnerability Detection and Code Mitigation

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │
       │ POST /api/web-vuln-scan
       │ { target }
       ▼
   ┌────────────┐
   │  Backend   │
   │   Queue    │
   └──────┬─────┘
          │
          │ Job submitted
          │ Returns scan_id
          │
          │ ┌──────────────────────┐
          │ │ Web Scan Processing  │
          │ │ (Background)         │
          │ │ - Run Nikto          │
          │ │ - Check configs      │
          │ │ - Test XSS/SQLi      │
          │ │ - Enumerate dirs     │
          │ └──────────────────────┘
          │
       ┌──┴──┐
       │     │ GET /api/jobs/{scan_id}
       │     │ Returns: queued → processing → completed
       │
       ▼     ▼
   ┌────────────┐
   │ Web Vulns  │
   │   Found    │
   └────────────┘
       │
       │ Separately: POST /api/code-scan/codeql
       │ { repository_url }
       ▼
   ┌──────────────┐
   │ CodeQL Scan  │
   │ Processing   │
   │ - Analyze    │
   │ - Generate   │
   │   SARIF      │
   └──────────────┘
       │
       │ GET /api/jobs/{codeql_scan_id}
       │ Poll for completion
       │
       ▼
   ┌──────────────┐
   │ SARIF Report │
   │   Ready      │
   └──────────────┘
       │
       │ POST /api/mitigate-code
       │ { sarif_report_path, source_code_path }
       ▼
   ┌──────────────┐
   │ Code Patching│
   │ Agent Run    │
   │ - Load SARIF │
   │ - Generate   │
   │   patches    │
   │ - Save files │
   └──────────────┘
       │
       │ GET /api/jobs/{workflow_id}
       │ Poll for completion
       │
       ▼
   ┌──────────────┐
   │   Patched    │
   │   Code       │
   │   Ready      │
   └──────────────┘
```

---

## HTTP Status Codes

| Code | Status | Meaning |
|------|--------|---------|
| 200 | OK | Request successful |
| 400 | Bad Request | Invalid request schema (missing required field, wrong type) |
| 404 | Not Found | Job ID does not exist |
| 409 | Conflict | Resource already exists (duplicate scan_id) |
| 503 | Service Unavailable | Redis/backend service unavailable |

---

## Field Types and Constraints

| Field | Type | Constraints |
|-------|------|-------------|
| `scan_id` | string | UUID format or custom identifier; must be unique |
| `workflow_id` | string | UUID format; unique per mitigation job |
| `target` | string | Hostname, IP, URL, or container name |
| `status` | string | One of: queued, processing, completed, failed |
| `timestamp` | string | ISO 8601 format (e.g., 2024-02-17T10:30:00Z) |
| `severity` | string | One of: critical, high, medium, low, info |
| `user_consent_to_execute` | boolean | Required for system mitigation; true=execute, false=dry-run |

---

## Polling Strategy

For async endpoints (all scanning and mitigation endpoints), use the following polling pattern:

1. **Submit request** → Receive `scan_id` or `workflow_id`
2. **Poll `/api/jobs/{id}`** every 5-10 seconds
3. **Check `status` field:**
   - `queued` or `processing` → Continue polling
   - `completed` → Results available in `result` field
   - `failed` → Error details in `error` field
4. **Stop polling** when status reaches `completed` or `failed`
5. **Timeout recommendation:** 5-10 minutes for most scans; 30+ minutes for code analysis

---

## Common Error Responses

**Duplicate scan_id (409 Conflict):**
```json
{
  "detail": "scan_id already in use; each scan must have a unique ID."
}
```

**Missing required field (400 Bad Request):**
```json
{
  "detail": "Field 'target' is required"
}
```

**Redis unavailable (503 Service Unavailable):**
```json
{
  "detail": "Job queue unavailable. Check Redis connection."
}
```

**Job not found (404 Not Found):**
```json
{
  "detail": "Job not found"
}
```
