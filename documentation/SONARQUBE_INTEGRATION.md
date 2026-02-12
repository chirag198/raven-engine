# SonarQube/SonarCloud Integration Guide

## Overview

RAVEN Engine now supports **SonarQube/SonarCloud** for static code analysis, enabling:
- Vulnerability detection
- Bug identification
- Code smell analysis
- Security hotspot detection

This integration works with both:
- **SonarCloud** (cloud-based): https://sonarcloud.io
- **Self-hosted SonarQube**: Local or on-premise installations

---

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│ RAVEN Scan (Frontend - React)                                │
│ - Credentials management                                      │
│ - Scan triggering                                            │
│ - Results visualization                                       │
└─────────────────────────────┬────────────────────────────────┘
                              │ HTTP
┌─────────────────────────────▼────────────────────────────────┐
│ RAVEN Scan (Backend - FastAPI)                               │
│ - Credential validation                                       │
│ - Project listing                                            │
│ - Scan orchestration                                         │
└─────────────────────────────┬────────────────────────────────┘
                              │ HTTP
┌─────────────────────────────▼────────────────────────────────┐
│ RAVEN Engine (CodeScannerService)                            │
│ - SonarQubeClient API wrapper                                │
│ - Issue fetching and categorization                          │
│ - SARIF format conversion                                    │
└─────────────────────────────┬────────────────────────────────┘
                              │ HTTP
┌─────────────────────────────▼────────────────────────────────┐
│ SonarCloud/SonarQube API                                     │
│ - /api/authentication/validate                               │
│ - /api/projects/search                                       │
│ - /api/issues/search                                         │
│ - /api/hotspots/search                                       │
└──────────────────────────────────────────────────────────────┘
```

---

## Quick Start

### Prerequisites

1. **SonarCloud Account**: Create at https://sonarcloud.io
2. **API Token**: Generate at https://sonarcloud.io/account/security
3. **Organization**: Your SonarCloud organization key
4. **Project**: A project already analyzed in SonarCloud

### Step 1: Configure RAVEN Engine

Add to your `.env` file:

```bash
# Enable SonarQube integration
SONARQUBE_ENABLED=true

# SonarCloud configuration
SONARQUBE_ENDPOINT=https://sonarcloud.io
SONARQUBE_TOKEN=your_token_here
SONARQUBE_ORGANIZATION=your_organization_key
SONARQUBE_PROJECT_KEY=optional_default_project
```

### Step 2: Start Services

```bash
# Start RAVEN Engine
cd raven-engine
docker compose --profile demo up -d

# Start RAVEN Scan (Frontend + Backend)
cd ../raven-scan
docker compose up -d
```

### Step 3: Access the UI

Open http://localhost:3000 in your browser.

---

## API Endpoints

### RAVEN Engine (Port 8000)

The code scanning functionality is also available directly through the RAVEN Engine API:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/code-scan` | POST | Execute static code analysis scan |

#### Code Scan Request

```bash
curl -X POST http://localhost:8000/api/code-scan \
  -H "Content-Type: application/json" \
  -d '{
    "target": "https://github.com/owner/repo",
    "project_key": "owner_repo",
    "token": "your_sonarcloud_token",
    "organization": "your_organization",
    "endpoint": "https://sonarcloud.io",
    "include_hotspots": true
  }'
```

Response:
```json
{
  "status": "success",
  "target": "https://github.com/owner/repo",
  "project_key": "owner_repo",
  "summary": {
    "total_issues": 42,
    "vulnerabilities": 3,
    "bugs": 12,
    "code_smells": 27,
    "security_hotspots": 5,
    "by_severity": {
      "BLOCKER": 1,
      "CRITICAL": 2,
      "MAJOR": 15,
      "MINOR": 20,
      "INFO": 4
    }
  },
  "vulnerabilities": [...],
  "bugs": [...],
  "code_smells": [...],
  "security_hotspots": [...]
}
```

### RAVEN Scan Backend (Port 8080)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check with raven-engine status |
| `/api/credentials/validate` | POST | Validate SonarCloud credentials |
| `/api/projects` | POST | List available projects |
| `/api/scan` | POST | Trigger scan via job queue |
| `/api/scan/direct` | POST | Direct scan (immediate results) |
| `/api/scan/{scan_id}` | GET | Get scan status/results |

### Request/Response Examples

#### Validate Credentials

```bash
curl -X POST http://localhost:8080/api/credentials/validate \
  -H "Content-Type: application/json" \
  -d '{
    "token": "your_sonarcloud_token",
    "organization": "your_organization",
    "endpoint": "https://sonarcloud.io"
  }'
```

Response:
```json
{
  "valid": true,
  "user": "username",
  "name": "Full Name",
  "email": "user@example.com"
}
```

#### List Projects

```bash
curl -X POST http://localhost:8080/api/projects \
  -H "Content-Type: application/json" \
  -d '{
    "token": "your_sonarcloud_token",
    "organization": "your_organization",
    "endpoint": "https://sonarcloud.io"
  }'
```

Response:
```json
{
  "status": "success",
  "count": 5,
  "projects": [
    {
      "key": "org_project-name",
      "name": "Project Name",
      "qualifier": "TRK",
      "visibility": "public"
    }
  ]
}
```

#### Trigger Scan

```bash
curl -X POST http://localhost:8080/api/scan/direct \
  -H "Content-Type: application/json" \
  -d '{
    "github_url": "https://github.com/owner/repo",
    "project_key": "owner_repo",
    "credentials": {
      "token": "your_token",
      "organization": "your_org",
      "endpoint": "https://sonarcloud.io"
    }
  }'
```

Response:
```json
{
  "status": "success",
  "scan_id": null,
  "message": "Found 42 issues",
  "results": {
    "target": "https://github.com/owner/repo",
    "project_key": "owner_repo",
    "summary": {
      "total_issues": 42,
      "vulnerabilities": 3,
      "bugs": 12,
      "code_smells": 27
    },
    "vulnerabilities": [...],
    "bugs": [...],
    "code_smells": [...]
  }
}
```

---

## SonarCloud Configuration

### Getting Credentials

1. **Create SonarCloud Account**
   - Go to https://sonarcloud.io
   - Sign up with GitHub, GitLab, or Bitbucket

2. **Create Organization**
   - Import from your code hosting provider
   - Note your organization key (e.g., `my-organization`)

3. **Generate API Token**
   - Go to https://sonarcloud.io/account/security
   - Click "Generate Tokens"
   - Name: `raven-scan` (or any name)
   - Copy the token immediately (shown only once!)

4. **Import/Create Project**
   - Go to your organization
   - Click "Analyze new project"
   - Import from GitHub or create manually
   - Note the project key (e.g., `my-org_my-project`)

### Project Key Format

- **Auto-derived from GitHub URL**:
  - `https://github.com/owner/repo` → `owner_repo`
  - `https://github.com/my-org/my-project` → `my-org_my-project`

- **Manual key**: Check your project settings in SonarCloud

### Free Tier Limits

SonarCloud free tier includes:
- **50,000 lines of code** for public repositories
- Unlimited public projects
- Basic analysis features

---

## Implementation Details

### CodeScannerService

File: `src/services/scanner_gateway/scanners/code_service.py`

Key components:

#### SonarQubeClient
- HTTP client for SonarQube/SonarCloud API
- Handles authentication (Basic Auth with token)
- Methods: `get_projects()`, `get_issues()`, `get_security_hotspots()`, `validate_credentials()`

#### CodeScannerService
- Extends `BaseScanner`
- Implements `scan()` method
- Converts results to SARIF format
- Supports both direct and queued scanning

### Factory Registration

File: `src/services/scanner_gateway/scanners/factory.py`

```python
# Supported scan types for code scanning:
if kind in ("code", "sonarqube", "sonarcloud"):
    return CodeScannerService()
```

### Configuration

File: `settings.py` (ToolRegistry class)

```python
class ToolRegistry(BaseSettings):
    sonarqube_enabled: bool
    sonarqube_endpoint: str
    sonarqube_token: str
    sonarqube_organization: str
    sonarqube_project_key: str
```

---

## SARIF Output Format

Scan results are converted to SARIF (Static Analysis Results Interchange Format):

```json
{
  "$schema": "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json",
  "version": "2.1.0",
  "runs": [
    {
      "tool": {
        "driver": {
          "name": "SonarQube",
          "informationUri": "https://sonarqube.org"
        }
      },
      "results": [
        {
          "ruleId": "python:S1481",
          "level": "warning",
          "message": {
            "text": "Remove this unused local variable"
          },
          "locations": [
            {
              "physicalLocation": {
                "artifactLocation": {
                  "uri": "src/main.py"
                },
                "region": {
                  "startLine": 42
                }
              }
            }
          ]
        }
      ]
    }
  ]
}
```

### Severity Mapping

| SonarQube Severity | SARIF Level |
|-------------------|-------------|
| BLOCKER | error |
| CRITICAL | error |
| MAJOR | warning |
| MINOR | note |
| INFO | note |

---

## Troubleshooting

### "Invalid credentials"

**Causes:**
- Expired or revoked token
- Wrong organization key
- Token doesn't have required permissions

**Solutions:**
1. Generate a new token at https://sonarcloud.io/account/security
2. Verify organization key matches exactly
3. Ensure token has "Execute Analysis" permission

### "Project not found"

**Causes:**
- Project key mismatch
- Project not yet analyzed
- Wrong organization

**Solutions:**
1. Check project key in SonarCloud dashboard
2. Run initial analysis on the project
3. Verify project is in the correct organization

### "No issues found"

**Possible reasons:**
- Project hasn't been analyzed yet
- All issues have been resolved
- Filter excludes current issues

**Solutions:**
1. Trigger analysis in SonarCloud (manually or via CI/CD)
2. Check SonarCloud dashboard for actual issues
3. Verify scan parameters (types, severities, statuses)

### Connection Errors

**Causes:**
- Network issues
- SonarCloud service outage
- Firewall blocking requests

**Solutions:**
1. Check network connectivity
2. Verify SonarCloud status: https://status.sonarcloud.io
3. Check firewall rules for outbound HTTPS

---

## Security Considerations

### Token Storage

- **Never commit tokens** to version control
- Store in `.env` file (gitignored)
- Use environment variables in production
- Consider using secrets manager (Vault, AWS Secrets Manager)

### API Rate Limits

SonarCloud has rate limits:
- Be mindful of frequent API calls
- Implement caching for project lists
- Use pagination for large result sets

### Network Security

- All API calls use HTTPS
- Tokens are sent via Basic Auth
- No sensitive data stored locally

---

## Files Reference

### RAVEN Engine

| File | Purpose |
|------|---------|
| `settings.py` | SonarQube configuration fields |
| `src/services/scanner_gateway/scanners/code_service.py` | Main scanner implementation |
| `src/services/scanner_gateway/scanners/factory.py` | Scanner factory (updated) |
| `src/services/scanner_gateway/service.py` | ScanService gateway layer |
| `src/backend_api/routes.py` | API endpoints including `/api/code-scan` |
| `src/backend_api/models.py` | Pydantic request/response models |
| `.env.example` | Configuration template |

### RAVEN Scan

| File | Purpose |
|------|---------|
| `backend/app.py` | FastAPI backend API |
| `backend/requirements.txt` | Python dependencies |
| `backend/Dockerfile` | Backend container |
| `frontend/src/App.jsx` | Main React component |
| `frontend/src/App.css` | Styling |
| `frontend/package.json` | Node.js dependencies |
| `frontend/Dockerfile` | Frontend container |
| `docker-compose.yml` | Service orchestration |

---

## Next Steps

### Planned Improvements

1. **GitHub Integration**
   - Automatic project import from GitHub
   - Webhook for push-triggered scans

2. **CI/CD Integration**
   - GitHub Actions workflow template
   - GitLab CI configuration

3. **Analysis Triggering**
   - Trigger new analysis (not just fetch results)
   - sonar-scanner CLI integration

4. **Advanced Features**
   - Issue assignment and tracking
   - Trend analysis over time
   - Custom quality gates

---

## Support

For issues or questions:
- Check RAVEN Engine documentation
- Review SonarCloud documentation: https://docs.sonarcloud.io
- Submit issues to the RAVEN repository
