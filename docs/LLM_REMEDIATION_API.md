# LLM-Powered Vulnerability Remediation API

## Overview
The `/api/llm-remediate` endpoint provides AI-driven vulnerability analysis and remediation using local LLM (Ollama) or cloud providers (DIAL AI, Anthropic, OpenAI, Azure OpenAI).

## Features
- **LLM-powered command generation** using llama3.2:1b (local) or cloud providers
- **Three execution modes**: analysis, fix, execute
- **Dual execution targets**: Docker containers OR remote hosts via SSH
- **Automatic rollback commands** for safe remediation
- **Background job processing** with status tracking
- **Intelligent command matching** using keyword-based strategies

## API Endpoint

**POST** `/api/llm-remediate`

## Request Models

### Execution Modes
1. **analysis**: LLM analyzes vulnerabilities and generates recommendations (no execution)
2. **fix**: Generate fix commands with rollback (no execution)  
3. **execute**: Actually run the remediation commands (requires `user_consent_to_execute: true`)

### Docker Container Execution

```json
{
  "vulnerabilities": [
    {
      "title": "FTP Service Running",
      "description": "FTP service (port 21) is running and accessible",
      "severity": "high",
      "location": "tcp://raven-target:21",
      "port": 21,
      "service": "ftp",
      "recommendation": "Disable FTP service"
    }
  ],
  "target": "raven-target",
  "execution_mode": "execute",
  "user_consent_to_execute": true,
  "is_remote_host": false
}
```

### Remote Host SSH Execution

```json
{
  "vulnerabilities": [
    {
      "title": "FTP Service Running",
      "description": "FTP service running on production server",
      "severity": "high",
      "location": "tcp://192.168.1.100:21",
      "port": 21,
      "service": "ftp",
      "recommendation": "Disable FTP service"
    }
  ],
  "target": "192.168.1.100",
  "execution_mode": "execute",
  "user_consent_to_execute": true,
  "is_remote_host": true,
  "ssh_username": "root",
  "ssh_password": "your-password",
  "ssh_port": 22
}
```

### Using SSH Key Authentication (Recommended)

```json
{
  "target": "prod-server.example.com",
  "execution_mode": "execute",
  "user_consent_to_execute": true,
  "is_remote_host": true,
  "ssh_username": "admin",
  "ssh_key_path": "/path/to/private_key",
  "ssh_port": 2222,
  "vulnerabilities": [...]
}
```

### Load from Scan Results

```json
{
  "scan_id": "scan-demo-001",
  "target": "raven-target",
  "execution_mode": "execute",
  "user_consent_to_execute": true
}
```

## Response

```json
{
  "job_id": "llm-remedy-3694c324-bb60-441f-82ca-5594013df5d8",
  "status": "queued",
  "target": "raven-target",
  "execution_mode": "execute",
  "recommendations": [],
  "execution_results": null,
  "llm_provider": "auto",
  "llm_model": "llama3.2:1b",
  "error": null,
  "created_at": "2026-02-17T01:19:30.136402",
  "completed_at": null
}
```

## Job Status Check

**GET** `/api/jobs/{job_id}`

### Completed Response with Execution Results

```json
{
  "job_id": "llm-remedy-3694c324-bb60-441f-82ca-5594013df5d8",
  "status": "completed",
  "target": "raven-target",
  "created_at": "2026-02-17T01:19:30.133391",
  "started_at": "2026-02-17T01:19:30.139022",
  "completed_at": "2026-02-17T01:22:33.156882",
  "result": {
    "job_id": "llm-remedy-3694c324-bb60-441f-82ca-5594013df5d8",
    "status": "completed",
    "target": "raven-target",
    "execution_mode": "execute",
    "recommendations": [
      {
        "vulnerability_index": 0,
        "action": "Stop FTP service to prevent man-in-the-middle attacks",
        "confidence": 0.85,
        "risk_level": "low",
        "commands": ["systemctl stop vsftpd"],
        "rollback_commands": ["systemctl start vsftpd"],
        "code_patch": null,
        "explanation": "Stop FTP service to prevent man-in-the-middle attacks"
      }
    ],
    "execution_results": [
      {
        "command": "systemctl stop vsftpd",
        "success": true,
        "stdout": "",
        "stderr": "",
        "exit_code": 0
      }
    ],
    "llm_provider": "auto",
    "llm_model": "llama3.2:1b",
    "error": null
  }
}
```

## LLM Providers

### Configuration Priority
1. **ollama** (llama3.2:1b) - Local, free, ~3 min per job on CPU
2. **dial** (DIAL AI by EPAM) - Requires DIAL_API_KEY
3. **azure** (Azure OpenAI) - Requires AZURE_OPENAI_* credentials
4. **openai** (OpenAI GPT-4) - Requires OPENAI_API_KEY
5. **anthropic** (Claude) - Requires ANTHROPIC_API_KEY

### Environment Variables
```bash
# Ollama (default)
OLLAMA_ENDPOINT=http://ollama:11434
LLM_MODEL=llama3.2:1b
LLM_PROVIDER=auto

# DIAL AI
DIAL_API_KEY=your-dial-key
DIAL_ENDPOINT=https://dial.epam.com/api/v1

# Anthropic
ANTHROPIC_API_KEY=your-anthropic-key

# OpenAI
OPENAI_API_KEY=your-openai-key

# Azure OpenAI
AZURE_OPENAI_API_KEY=your-azure-key
AZURE_OPENAI_ENDPOINT=https://your-instance.openai.azure.com/
```

## Request Fields Reference

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `vulnerabilities` | array | * | Direct vulnerability input (if no scan_id) |
| `scan_id` | string | * | Load from completed scan (if no vulnerabilities) |
| `target` | string | ✓ | Target hostname, IP, or container name |
| `is_remote_host` | boolean | | True for SSH, False for Docker (default: false) |
| `ssh_username` | string | ** | SSH username (required if is_remote_host=true) |
| `ssh_password` | string | *** | SSH password |
| `ssh_key_path` | string | *** | Path to SSH private key |
| `ssh_port` | integer | | SSH port (default: 22) |
| `execution_mode` | string | | analysis/fix/execute (default: analysis) |
| `user_consent_to_execute` | boolean | | Required true if execution_mode=execute |
| `allow_dangerous_actions` | boolean | | Allow risky commands (default: false) |
| `llm_config` | object | | Override LLM provider/model |
| `selected_vulnerability_indices` | array | | Filter specific vulnerabilities |

\* One of `vulnerabilities` or `scan_id` required  
\** Required when `is_remote_host=true`  
\*** Either `ssh_password` or `ssh_key_path` required for SSH

## Performance

- **llama3.2:1b (CPU)**: ~3 minutes per remediation job
- **Faster with GPU**: Set up Ollama with NVIDIA GPU for <30s inference
- **Cloud providers**: Faster but require API costs

## Security Notes

1. **SSH Key Authentication**: Preferred over password
2. **User Consent**: Required for execute mode
3. **Dangerous Actions**: Disabled by default
4. **Credentials**: Store SSH passwords securely, prefer key-based auth
5. **Audit Logging**: All commands logged with execution results

## Example Workflows

### Workflow 1: Analyze Only
1. POST with `execution_mode: "analysis"`
2. Review recommendations
3. Manually decide which fixes to apply

### Workflow 2: Full Auto-Remediation
1. POST with `execution_mode: "execute"` + `user_consent_to_execute: true`
2. LLM generates commands
3. Commands execute automatically
4. Review execution_results

### Workflow 3: Scan → Remediate
1. Run vulnerability scan → get `scan_id`
2. POST with `scan_id` + `execution_mode: "execute"`
3. All scan vulnerabilities remediated

## Error Handling

- SSH connection failures return exit_code -1
- Docker execution errors captured in stderr
- Timeouts: 120 seconds per command
- Job failures stored in `error` field
