# RAVEN Security Model: Scan-Mitigation Correlation

## Overview

RAVEN implements a **defense-in-depth** security model where scan and mitigation data are intentionally separated to prevent full system compromise if either database is breached.

## Threat Model

**Scenario**: An attacker gains read access to either:
- **Scanner Database** (Redis with scan data)
- **Mitigator Database** (Redis with mitigation data)

**Goal**: Prevent the attacker from correlating which systems were scanned with what remediation actions were taken.

## Architecture

### 1. Separate ID Spaces

```
┌─────────────────┐           ┌──────────────────┐
│  Scanner DB     │           │  Mitigator DB    │
│  (Redis scan:*) │           │  (Redis job:*)   │
├─────────────────┤           ├──────────────────┤
│ scan_id: UUID-A │           │ mitigation_id:   │
│ target: [HIDDEN]│           │   UUID-B         │
│ results: [...]  │           │ actions: [...]   │
│                 │           │                  │
│ NO mitigation   │           │ NO scan info     │
│ info stored     │           │ stored           │
└─────────────────┘           └──────────────────┘
         │                            │
         │                            │
         └────────────┬───────────────┘
                      │
            ┌─────────▼──────────┐
            │ Correlation Store  │
            │  (Encrypted Link)  │
            ├────────────────────┤
            │ HMAC(scan_id) →    │
            │   mitigation_id    │
            │                    │
            │ Requires SECRET_KEY│
            │ to decrypt/lookup  │
            └────────────────────┘
```

### 2. HMAC-Based Correlation

The correlation between `scan_id` and `mitigation_id` is stored using HMAC hashing:

```python
correlation_key = HMAC-SHA256(scan_id, SECRET_KEY)
Redis[correlation_key] = JSON({
    "mitigation_id": "UUID-B",
    "created_at": "timestamp"
})
```

**Security Properties**:
- Without `SECRET_KEY`, attacker cannot compute correlation key
- Cannot reverse-lookup scan_id from mitigation_id
- Correlation data auto-expires after 24 hours (configurable TTL)

## Production vs Development

### Production Mode (`DEV_MODE=false`)

**Requirements**:
- `scan_id` MUST be provided by external system in scan request
- `mitigation_id` MUST be provided by external system in mitigation request
- Backend validates presence of IDs and rejects requests without them

**Why**: In production, IDs are managed by your orchestration system (e.g., CI/CD pipeline, SIEM, ticketing system). This ensures proper audit trails and prevents ID collision.

**Example**:
```bash
# Production - IDs required
curl -X POST http://localhost:8000/api/scan \
  -H 'Content-Type: application/json' \
  -d '{
    "target": "10.0.1.50",
    "scan_type": "full",
    "scan_id": "JIRA-VULN-12345"  # ← Required
  }'
```

### Development Mode (`DEV_MODE=true`)

**Auto-Generation**:
- If `scan_id` is not provided, Backend auto-generates UUID
- If `mitigation_id` is not provided, backend auto-generates UUID
- Useful for local testing without external orchestration

**Example**:
```bash
# Development - IDs optional (auto-generated)
curl -X POST http://localhost:8000/api/scan \
  -H 'Content-Type: application/json' \
  -d '{
    "target": "localhost",
    "scan_type": "quick"
    # scan_id auto-generated
  }'
```

## API Workflow

### 1. Submit Scan

```bash
POST /api/scan
{
  "target": "192.168.1.100",
  "scan_type": "full",
  "scan_id": "external-scan-001"  # Optional in DEV_MODE
}

Response:
{
  "status": "queued",
  "scan_id": "external-scan-001",
  "message": "Scan submitted successfully"
}
```

**Stored in Scanner DB**:
```
raven:jobs:scan:external-scan-001 = {
  "scan_id": "external-scan-001",
  "type": "scan",
  "target": "192.168.1.100",  # Only in scanner DB
  "status": "queued",
  "result": {...}
}
```

### 2. Submit Mitigation (Linked to Scan)

```bash
POST /api/mitigate
{
  "sarif_report_path": "/input/report.sarif",
  "source_code_path": "/input/project",
  "scan_id": "external-scan-001",           # Link to scan
  "mitigation_id": "external-mitigation-001" # Optional in DEV_MODE
}

Response:
{
  "status": "accepted",
  "workflow_id": "external-mitigation-001",
  "message": "Mitigation job submitted"
}
```

**Stored in Mitigator DB**:
```
raven:jobs:mitigation:external-mitigation-001 = {
  "mitigation_id": "external-mitigation-001",
  "type": "mitigation",
  "status": "queued",
  "result": {...}
  # NO target or scan_id stored here
}
```

**Stored in Correlation Store**:
```
raven:correlation:HMAC(external-scan-001) = {
  "mitigation_id": "external-mitigation-001",
  "created_at": "2026-02-09T10:30:00"
}
```

### 3. Check Scan Status

```bash
GET /api/scan/status/external-scan-001

Response:
{
  "scan_id": "external-scan-001",
  "status": "completed",
  "target": "192.168.1.100",
  "result": {...}
}
```

### 4. Check Mitigation Status (via scan_id)

The correlation is transparent to the API consumer:

```bash
# Backend internally looks up mitigation_id from scan_id
GET /api/jobs/external-scan-001

# Returns mitigation status by querying correlation store
```

## Compromise Scenarios

### Scenario 1: Scanner DB Compromised

**Attacker gains**:
- List of scanned targets (IPs, hostnames)
- Vulnerability findings
- Scan timestamps

**Attacker CANNOT**:
- Determine which mitigations were applied
- Access remediation code or test results
- Correlate scans to specific mitigations (no SECRET_KEY)

### Scenario 2: Mitigator DB Compromised

**Attacker gains**:
- Remediation code changes
- Test results
- Mitigation timestamps

**Attacker CANNOT**:
- Determine which systems were scanned
- Access vulnerability findings
- Correlate mitigations to specific scans (no SECRET_KEY)

### Scenario 3: Both DBs Compromised (but not SECRET_KEY)

**Attacker gains**:
- Full scan results
- Full mitigation results

**Attacker CANNOT**:
- Correlate which scan led to which mitigation
- Cannot compute HMAC(scan_id) without SECRET_KEY
- Cannot reverse-lookup scan_id from correlation keys

### Scenario 4: SECRET_KEY Compromised (worst case)

**Mitigation**:
- Rotate SECRET_KEY immediately
- Correlation data auto-expires after 24 hours
- Regenerate correlation mappings with new key
- Audit logs track all correlation lookups

## Configuration

### Environment Variables

```bash
# Required in production
DEV_MODE=false              # Require explicit IDs
SECRET_KEY=<64-char-hex>    # For HMAC correlation

# Optional
JOB_RESULT_TTL=86400        # 24 hours (correlation TTL)
```

### Generate Secure SECRET_KEY

```bash
# Method 1: OpenSSL
openssl rand -hex 32

# Method 2: Python
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## Best Practices

1. **Production Deployment**:
   - Always set `DEV_MODE=false`
   - Generate strong `SECRET_KEY` (32+ characters)
   - Store SECRET_KEY in secrets manager (Vault, AWS Secrets Manager)
   - Rotate SECRET_KEY periodically (e.g., every 90 days)

2. **Local Development**:
   - Set `DEV_MODE=true` for convenience
   - Use dummy SECRET_KEY (not production key)
   - Test with both explicit IDs and auto-generated UUIDs

3. **Audit & Monitoring**:
   - Log all correlation lookups
   - Alert on unusual correlation access patterns
   - Monitor for failed ID validations (potential attack)

4. **Key Rotation**:
   - Old correlations become invalid after rotation
   - Re-establish correlations if needed (within TTL window)
   - Plan maintenance windows for key rotation

## Implementation Files

- `src/common/correlation_manager.py` - Secure correlation storage
- `src/backend_api/routes.py` - Scan/mitigation endpoints with ID validation
- `src/backend_api/models.py` - Request models with optional scan_id/mitigation_id
- `settings.py` - DEV_MODE and SECRET_KEY configuration

## Testing

### Unit Tests (Correlation Manager)

```python
from src.common.correlation_manager import get_correlation_manager

manager = get_correlation_manager()

# Link scan to mitigation
manager.link_scan_to_mitigation("scan-001", "mitigation-001")

# Retrieve mitigation ID
mitigation_id = manager.get_mitigation_id("scan-001")
assert mitigation_id == "mitigation-001"

# Delete correlation
manager.delete_correlation("scan-001")
```

### Integration Tests

```bash
# Test production mode (requires IDs)
DEV_MODE=false curl -X POST http://localhost:8000/api/scan \
  -d '{"target": "localhost", "scan_type": "quick"}'
# Should return 400 - scan_id required

# Test development mode (auto-generates IDs)
DEV_MODE=true curl -X POST http://localhost:8000/api/scan \
  -d '{"target": "localhost", "scan_type": "quick"}'
# Should return 200 with generated scan_id
```

## Compliance

This security model helps meet requirements for:

- **GDPR**: Data minimization, separation of concerns
- **SOC 2**: Access controls, audit trails
- **ISO 27001**: Defense in depth, key management
- **NIST**: Principle of least privilege, data segmentation

## Future Enhancements

- **End-to-end encryption**: Encrypt correlation data at rest
- **Distributed key management**: Use HSM for SECRET_KEY storage
- **Time-based access**: Require 2FA for correlation lookups
- **Blockchain audit trail**: Immutable correlation history
