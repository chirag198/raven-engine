# RAVEN Engine: LLM Provider Configuration & AI Health Check

**Status:** ✅ Production Ready  
**Last Updated:** January 2026  
**Components:** Provider Registry, AI Readiness Endpoint

---

## Table of Contents

1. [Quick Start](#quick-start)
2. [LLM Provider Configuration](#llm-provider-configuration)
3. [AI Readiness Endpoint](#ai-readiness-endpoint)
4. [Architecture & Implementation](#architecture--implementation)
5. [Configuration Examples](#configuration-examples)
6. [Testing & Troubleshooting](#testing--troubleshooting)

---

## Quick Start

### Check AI Readiness

```bash
curl http://localhost:8000/api/ai-readiness | jq .
```

**Response:**
```json
{
  "ready": true,
  "provider": "auto",
  "model": "mistral",
  "message": "✅ AI system is ready using ChatOllama",
  "error": null
}
```

### Set LLM Provider

```bash
# Use OLLAMA (local, auto-detect)
export LLM_PROVIDER=auto

# Use OpenAI
export LLM_PROVIDER=openai
export OPENAI_API_KEY=sk-proj-xxx...

# Use Azure
export LLM_PROVIDER=azure
export AZURE_OPENAI_API_KEY=xxx...
export AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
```

---

## LLM Provider Configuration

### Overview

The RAVEN Engine implements a **single-point configuration pattern** for LLM providers via the `LLM_PROVIDER` environment variable. This ensures the entire system (all agents, workflows, and APIs) consistently uses the same language model provider.

### Environment Variables

```bash
# Select LLM provider: "auto" (default), "ollama", "openai", or "azure"
LLM_PROVIDER=auto

# Model name for the selected provider
LLM_MODEL=mistral

# Provider-specific configuration
OLLAMA_ENDPOINT=http://localhost:11434
OPENAI_API_KEY=sk-xxx...          # Required if using OpenAI provider
AZURE_OPENAI_API_KEY=xxx...        # Required if using Azure provider
AZURE_OPENAI_ENDPOINT=https://...  # Required if using Azure provider
```

### Provider Options

| Provider | Value | Requirements | Use Case |
|----------|-------|--------------|----------|
| **Auto** | `auto` | None | Tries providers in order: OLLAMA → Azure → OpenAI |
| **OLLAMA** | `ollama` | Local OLLAMA instance running | Local development, offline inference |
| **OpenAI** | `openai` | Valid OpenAI API key | Cloud-based, production deployments |
| **Azure** | `azure` | Azure credentials + endpoint | Enterprise Azure environments |

### Auto-Detection Priority

When `LLM_PROVIDER=auto`, the system tries providers in this order:

1. **OLLAMA** (local, preferred) - No external dependencies
2. **Azure OpenAI** (cloud) - Enterprise-ready
3. **OpenAI** (cloud) - Wide availability

**First available provider is used.** If none work, system falls back to `NoOpAgent`.

---

## AI Readiness Endpoint

### Endpoint

```
GET /api/ai-readiness
```

### Purpose

Check if the AI system is ready and the configured LLM provider is working correctly. This is useful for:

- ✓ Monitoring AI system health
- ✓ Debugging provider configuration issues
- ✓ Startup scripts and orchestration
- ✓ Health checks (Kubernetes, Docker, etc.)
- ✓ Integration with CI/CD pipelines

### Response Format

```json
{
  "ready": boolean,
  "provider": "string",
  "model": "string",
  "message": "string",
  "error": "string | null"
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| `ready` | boolean | Whether the AI system is ready and working |
| `provider` | string | The configured LLM provider (auto, ollama, openai, azure) |
| `model` | string | The configured model name |
| `message` | string | Human-readable status message |
| `error` | string \| null | Error details if `ready` is false, null otherwise |

### Status Codes

- **200 OK** - Request processed successfully (check `ready` field for actual status)
- **500 Internal Server Error** - Unexpected error during health check

### Examples

#### ✅ Success: OLLAMA Running (Auto-detect)

```bash
curl -s http://localhost:8000/api/ai-readiness | jq .
```

```json
{
  "ready": true,
  "provider": "auto",
  "model": "mistral",
  "message": "✅ AI system is ready using ChatOllama",
  "error": null
}
```

#### ❌ Fail: OpenAI Not Configured

```bash
curl -s http://localhost:8000/api/ai-readiness | jq .
```

```json
{
  "ready": false,
  "provider": "openai",
  "model": "mistral",
  "message": "No LLM provider available",
  "error": "Failed to initialize any LLM provider"
}
```

#### ⚠️ Fail: Invalid Provider

```json
{
  "ready": false,
  "provider": "invalid_provider",
  "model": "mistral",
  "message": "No LLM provider available",
  "error": "Failed to initialize any LLM provider"
}
```

### Health Check Scenarios

| Scenario | ready | message | error |
|----------|-------|---------|-------|
| OLLAMA available (auto-detect) | true | "✅ AI system is ready using ChatOllama" | null |
| Provider initialized but invocation failed | false | "LLM initialized but invocation failed" | error details |
| Missing credentials/provider not available | false | "No LLM provider available" | "Failed to initialize..." |
| Invalid provider name | false | "No LLM provider available" | "Failed to initialize..." |
| Unexpected error | false | "Failed to check AI readiness" | error details |

### Endpoint Implementation

**Location:** `src/backend_api/routes.py` (lines 40-98)

**What it does:**
1. Reads `LLM_PROVIDER` and `LLM_MODEL` settings
2. Initializes the configured provider via `get_language_model_client()`
3. Sends test prompt: "Respond with 'OK' only."
4. Returns status with provider information

---

## Architecture & Implementation

### Provider Registry Pattern

The system uses a **registry pattern** for flexible provider management:

```python
# src/common/model_client/factory.py

PROVIDER_REGISTRY: dict[str, Callable[[], Any | None]] = {
    "ollama": _get_ollama_client,
    "openai": _get_openai_client,
    "azure": _get_azure_openai_client,
}

AUTO_PROVIDER_ORDER = ["ollama", "azure", "openai"]

def get_language_model_client() -> Any | None:
    """Factory function that creates language model clients."""
    config = Settings()
    provider = config.llm.provider.lower()
    
    if provider == "auto":
        # Try each provider in priority order
        for prov_name in AUTO_PROVIDER_ORDER:
            client = PROVIDER_REGISTRY[prov_name]()
            if client:
                return client
    elif provider in PROVIDER_REGISTRY:
        # Use specified provider
        return PROVIDER_REGISTRY[provider]()
    
    return None
```

### Settings Configuration

```python
# settings.py

class LLMConfig(BaseSettings):
    """LLM configuration with provider selection"""
    
    provider: str = Field(
        default="auto",
        validation_alias="LLM_PROVIDER",
        description="LLM provider: 'auto', 'ollama', 'openai', or 'azure'",
    )
    model: str = Field(
        default="mistral",
        validation_alias="LLM_MODEL",
    )
    use_ollama: bool = True  # Legacy, backward compatibility
    
    # Provider-specific settings
    ollama_endpoint: str = "http://localhost:11434"
    openai_api_key: str | None = None
    azure_openai_api_key: str | None = None
    azure_openai_endpoint: str | None = None
```

### System Flow

```
Environment (.env)
     ↓
Settings.llm.provider
     ↓
get_language_model_client() [Factory]
     ↓
PROVIDER_REGISTRY[provider]() [Registry Lookup]
     ↓
Specific Provider Factory
     ↓
LLM Client (ChatOllama/ChatOpenAI/AzureChatOpenAI)
     ↓
All Agents & Workflows [Use Single Client]
```

### Response Model

```python
# src/backend_api/models.py

class AIReadinessResponse(BaseModel):
    """AI system readiness check response."""
    
    ready: bool
    provider: str
    model: str
    message: str
    error: str | None = None
```

---

## Configuration Examples

### Example 1: Using OLLAMA (Default - Auto-Detect)

**Setup:**
```bash
# .env
LLM_PROVIDER=auto
LLM_MODEL=mistral
OLLAMA_ENDPOINT=http://localhost:11434
```

**Start OLLAMA:**
```bash
ollama serve
```

**Test:**
```bash
curl -s http://localhost:8000/api/ai-readiness | jq .ready
# Output: true
```

**Benefits:**
- No external dependencies
- Good for development
- Automatic fallback if OLLAMA unavailable
- Lightweight and fast

### Example 2: Force OpenAI Provider

**Setup:**
```bash
# .env
LLM_PROVIDER=openai
LLM_MODEL=gpt-4
OPENAI_API_KEY=sk-proj-xxx...
```

**Test:**
```bash
curl -s http://localhost:8000/api/ai-readiness | jq .provider
# Output: "openai"
```

**Use Cases:**
- Production deployments
- Advanced models (GPT-4)
- Enterprise support
- Cloud-based inference

### Example 3: Azure OpenAI

**Setup:**
```bash
# .env
LLM_PROVIDER=azure
LLM_MODEL=gpt-4
AZURE_OPENAI_API_KEY=xxxxx
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
```

**Test:**
```bash
curl -s http://localhost:8000/api/ai-readiness | jq .provider
# Output: "azure"
```

**Use Cases:**
- Enterprise Azure environments
- Azure integration
- Compliance requirements

### Example 4: Explicit OLLAMA Provider

**Setup:**
```bash
# .env
LLM_PROVIDER=ollama
LLM_MODEL=mistral
OLLAMA_ENDPOINT=http://localhost:11434
```

**Test:**
```bash
curl -s http://localhost:8000/api/ai-readiness | jq .provider
# Output: "ollama"
```

**Notes:**
- Explicit provider (won't fallback)
- OLLAMA must be running
- Will fail if OLLAMA unavailable

---

## Testing & Troubleshooting

### Health Check Scripts

#### Bash: Wait for AI Ready

```bash
#!/bin/bash

for i in {1..30}; do
  RESPONSE=$(curl -s http://localhost:8000/api/ai-readiness)
  READY=$(echo $RESPONSE | jq .ready)
  
  if [ "$READY" = "true" ]; then
    echo "✅ AI system is ready"
    exit 0
  fi
  
  echo "⏳ Waiting for AI system... ($i/30)"
  sleep 2
done

echo "❌ AI system failed to initialize"
exit 1
```

#### Python: Check AI Readiness

```python
import requests
import time

def wait_for_ai_ready(max_attempts=30, timeout=2):
    """Wait for AI system to be ready."""
    for attempt in range(1, max_attempts + 1):
        try:
            response = requests.get(
                "http://localhost:8000/api/ai-readiness",
                timeout=timeout
            )
            data = response.json()
            
            if data["ready"]:
                print(f"✅ AI system is ready ({data['provider']})")
                return True
            
            print(f"⏳ AI not ready ({attempt}/{max_attempts})")
            time.sleep(2)
            
        except Exception as e:
            print(f"⏳ Waiting for API ({attempt}/{max_attempts})")
            time.sleep(2)
    
    print("❌ AI system failed to initialize")
    return False
```

### Troubleshooting

#### Issue: `"ready": false` with Missing Provider Error

**Causes:**
- OLLAMA not running (if using auto-detect or ollama provider)
- API keys not configured (if using openai or azure providers)
- Invalid `LLM_PROVIDER` setting
- Network connectivity issues

**Solutions:**

1. **Check provider configuration:**
   ```bash
   echo "LLM_PROVIDER: $LLM_PROVIDER"
   echo "OPENAI_API_KEY: ${OPENAI_API_KEY:-(not set)}"
   echo "AZURE_OPENAI_API_KEY: ${AZURE_OPENAI_API_KEY:-(not set)}"
   ```

2. **If using OLLAMA:**
   ```bash
   # Check if OLLAMA is running
   curl http://localhost:11434/api/tags
   
   # Start OLLAMA if needed
   ollama serve
   
   # List available models
   ollama list
   ```

3. **If using OpenAI:**
   ```bash
   # Verify API key is set
   export OPENAI_API_KEY=sk-proj-xxx...
   ```

4. **If using Azure:**
   ```bash
   # Verify credentials
   export AZURE_OPENAI_API_KEY=xxxxx
   export AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
   ```

#### Issue: LLM Initialized But Invocation Failed

The provider initialized but failed to respond to the test prompt.

**Solutions:**
- Check OLLAMA model is available: `ollama list`
- Check OLLAMA is responding: `curl http://localhost:11434/api/tags`
- Check network connectivity to cloud providers
- Review backend logs for detailed error messages

#### Issue: Wrong Provider Being Used

**Check current configuration:**
```bash
curl -s http://localhost:8000/api/ai-readiness | jq '{provider, model}'
```

**To change provider:**
```bash
# Update .env
export LLM_PROVIDER=ollama
# or
export LLM_PROVIDER=openai

# Restart backend API
pkill -f "python -m src.backend_api.app"
python -m src.backend_api.app
```

### Testing Provider Configuration

```python
from src.common.model_client.factory import get_language_model_client, PROVIDER_REGISTRY
from settings import Settings

# Check current configuration
config = Settings()
print(f"Provider: {config.llm.provider}")
print(f"Model: {config.llm.model}")
print(f"Available providers: {list(PROVIDER_REGISTRY.keys())}")

# Test provider initialization
client = get_language_model_client()
if client:
    print(f"✅ Using: {type(client).__name__}")
    # Test invocation
    response = client.invoke("Test prompt")
    print(f"✅ Response: {response}")
else:
    print(f"❌ No provider available")
```

---

## System Integration

### Agents Using Provider Configuration

All agents automatically use the configured provider:

- ✅ PreProcessorAgent
- ✅ TestGeneratorAgent
- ✅ TestOptimizerAgent
- ✅ TestExecutorAgent
- ✅ VulnerabilityRemediatorAgent

### Workflows Using Provider Configuration

- ✅ TestEngineerWorkflow
- ✅ VulnerabilityRemediatorWorkflow

### APIs Using Provider Configuration

- ✅ `GET /` - Health check
- ✅ `GET /api/ai-readiness` - AI health check
- ✅ `POST /api/scan` - System scanning
- ✅ `POST /api/web-vuln-scan` - Web scanning
- ✅ `POST /api/mitigate` - Vulnerability mitigation

---

## Adding New Providers

To add a new LLM provider:

1. **Create a factory function** in `src/common/model_client/factory.py`:
   ```python
   def _get_custom_client() -> Any | None:
       config = Settings()
       try:
           return CustomLLMClient(
               api_key=config.llm.custom_api_key,
               model=config.llm.model,
           )
       except Exception as e:
           logger.warning(f"Failed to initialize custom provider: {e}")
           return None
   ```

2. **Register in PROVIDER_REGISTRY:**
   ```python
   PROVIDER_REGISTRY["custom"] = _get_custom_client
   ```

3. **Add to AUTO_PROVIDER_ORDER** if desired:
   ```python
   AUTO_PROVIDER_ORDER = ["ollama", "custom", "azure", "openai"]
   ```

4. **Add configuration to settings.py:**
   ```python
   custom_api_key: str | None = None
   ```

---

## Implementation Status

### Completed

- [x] Single-point configuration implemented (`LLM_PROVIDER`)
- [x] Provider registry pattern working
- [x] All agents using new system
- [x] All workflows using new system
- [x] All APIs using new system
- [x] Backend API tested and working
- [x] AI readiness endpoint implemented and tested
- [x] Comprehensive documentation

### Files Modified

| File | Changes |
|------|---------|
| `settings.py` | Added `provider` field to LLMConfig |
| `src/common/model_client/factory.py` | Refactored with provider registry pattern |
| `src/backend_api/models.py` | Added AIReadinessResponse model |
| `src/backend_api/routes.py` | Added `/api/ai-readiness` endpoint |
| `.env` | Updated with LLM_PROVIDER documentation |

### Tested Scenarios

| Scenario | Result |
|----------|--------|
| OLLAMA auto-detect | ✅ PASS |
| OpenAI provider (no key) | ✅ PASS |
| Invalid provider | ✅ PASS |
| Backend API startup | ✅ PASS |
| Health endpoint | ✅ PASS |

---

## Performance & Reliability

- **Latency:** 100-500ms typical (includes LLM test invocation)
- **No caching:** Fresh health check every request
- **Timeout:** 10 seconds for LLM invocation
- **Graceful degradation:** Falls back to NoOpAgent if no provider available
- **Backward compatibility:** Old `USE_OLLAMA` setting still works

---

## Backward Compatibility

The old `USE_OLLAMA` environment variable still works:

```bash
export USE_OLLAMA=true  # Still supported (legacy)
export LLM_PROVIDER=ollama  # Recommended new way
```

---

## Related Documentation

- **Backend API**: `src/backend_api/` directory
- **LLM Clients**: `src/common/model_client/` directory
- **Settings**: `settings.py`
- **Workflows**: `src/services/mitigator_gateway/mitigator/workflows/`

---

## Support & Debugging

### Common Commands

```bash
# Check AI readiness
curl http://localhost:8000/api/ai-readiness | jq .

# Check only ready status
curl -s http://localhost:8000/api/ai-readiness | jq .ready

# Check provider being used
curl -s http://localhost:8000/api/ai-readiness | jq .provider

# Get full details
curl -s http://localhost:8000/api/ai-readiness | jq .

# Wait for AI to be ready
curl -s http://localhost:8000/api/ai-readiness | jq '.ready'
```

### Logging

The system logs detailed information about provider selection:

```
INFO: Attempting to initialize OLLAMA provider...
INFO: ✅ Successfully initialized ollama
INFO: LLM Provider setting: auto
INFO: Attempting auto-detection with providers: ['ollama', 'azure', 'openai']
ERROR: Unknown provider: invalid_name
```

Check logs:
- Standard output when running locally
- Application logs when deployed
- Backend API logs: `/tmp/backend_api.log`

---

**Status:** ✅ Production Ready  
**Last Updated:** January 2026  
**Version:** 1.0
