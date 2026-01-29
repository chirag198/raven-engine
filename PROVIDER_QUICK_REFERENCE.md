# Quick Reference: LLM Provider Configuration

## TL;DR - Switch Providers in One Line

```bash
# Use OLLAMA (default, auto-detect)
export LLM_PROVIDER=auto

# Use OpenAI
export LLM_PROVIDER=openai

# Use Azure
export LLM_PROVIDER=azure
```

## Current System State

**✅ Tested & Working:**
- Provider registry pattern implemented
- 3 providers available: OLLAMA, OpenAI, Azure
- Backend API responds to requests
- All agents respect `LLM_PROVIDER` setting
- Health check: `curl http://localhost:8000/`

## Configuration Files

### [settings.py](settings.py#L50-L67) - LLMConfig class
- Contains `provider` field (default: "auto")
- Uses validation_alias="LLM_PROVIDER"
- Default model: "mistral"

### [src/common/model_client/factory.py](src/common/model_client/factory.py)
- PROVIDER_REGISTRY dict: {"ollama", "openai", "azure"}
- AUTO_PROVIDER_ORDER: ["ollama", "azure", "openai"]
- get_language_model_client(): Main factory function

### [.env](.env#L40-L67) - Environment variables
- LLM_PROVIDER=auto (provider selection)
- LLM_MODEL=mistral (model name)
- Provider endpoints & API keys

## How It Works

```
1. User sets LLM_PROVIDER env var
2. Settings.llm.provider reads it
3. get_language_model_client() checks PROVIDER_REGISTRY
4. Correct factory function is called
5. All agents use returned LLM client
```

## Testing

```bash
# Test provider configuration
cd /Users/sraj/git_apps/epam/git_garage/RAVEN/raven-engine
.venv/bin/python << 'EOF'
from src.common.model_client.factory import get_language_model_client
client = get_language_model_client()
print(f"✅ Using: {type(client).__name__}" if client else "❌ No provider")
EOF

# Start backend API
.venv/bin/python -m src.backend_api.app

# Health check
curl http://localhost:8000/

# Test mitigate endpoint
curl -X POST http://localhost:8000/api/mitigate \
  -H "Content-Type: application/json" \
  -d '{"sarif_report_path":"/tmp/test.sarif","source_code_path":"/tmp/code","source_language":"python"}'
```

## Provider Details

### OLLAMA (Auto-detected First)
```bash
LLM_PROVIDER=ollama
OLLAMA_ENDPOINT=http://localhost:11434
```
Requirements: OLLAMA running locally

### OpenAI
```bash
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-proj-xxx...
```
Requirements: Valid API key from OpenAI

### Azure OpenAI
```bash
LLM_PROVIDER=azure
AZURE_OPENAI_API_KEY=xxx...
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
```
Requirements: Azure credentials + resource endpoint

## Switching Providers at Runtime

1. **Stop the system:**
   ```bash
   killall python
   ```

2. **Update .env:**
   ```bash
   # Change LLM_PROVIDER line
   LLM_PROVIDER=openai  # or "azure" or "auto"
   OPENAI_API_KEY=sk-...
   ```

3. **Start the system:**
   ```bash
   .venv/bin/python -m src.backend_api.app
   ```

The entire system will automatically use the new provider!

## What Changed

- ✅ Added `LLM_PROVIDER` env var for provider selection
- ✅ Implemented PROVIDER_REGISTRY pattern in factory.py
- ✅ Refactored get_language_model_client() for dynamic provider selection
- ✅ All agents/workflows now respect the single configuration point
- ✅ Added AUTO_PROVIDER_ORDER for auto-detection with explicit priority

## Related Documentation

- [Full Provider Registry Guide](PROVIDER_REGISTRY.md)
- [Settings Configuration](settings.py#L50-L67)
- [Factory Implementation](src/common/model_client/factory.py)
- [Backend API](src/backend_api/app.py)
- [Workflows](src/services/mitigator_gateway/mitigator/workflows/)

---

**Status:** ✅ Ready for Production | **Last Updated:** 2024
