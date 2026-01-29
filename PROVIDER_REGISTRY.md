# LLM Provider Registry System

## Overview

The RAVEN Engine now implements a **single-point configuration pattern** for LLM providers via the `LLM_PROVIDER` environment variable. This ensures the entire system (all agents, workflows, and APIs) consistently uses the same language model provider.

## Configuration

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

## Architecture

### Provider Registry Pattern

```python
# src/common/model_client/factory.py

PROVIDER_REGISTRY: dict[str, Callable[[], Any | None]] = {
    "ollama": _get_ollama_client,
    "openai": _get_openai_client,
    "azure": _get_azure_openai_client,
}

AUTO_PROVIDER_ORDER = ["ollama", "azure", "openai"]

def get_language_model_client() -> Any | None:
    """
    Factory function that creates language model clients.
    Respects LLM_PROVIDER configuration.
    """
    config = Settings()
    provider = config.llm.provider.lower()
    
    if provider == "auto":
        # Try each provider in order
        for prov_name in AUTO_PROVIDER_ORDER:
            client = PROVIDER_REGISTRY[prov_name]()
            if client:
                logger.info(f"Using {prov_name} provider (auto-detected)")
                return client
    elif provider in PROVIDER_REGISTRY:
        # Use specified provider
        client = PROVIDER_REGISTRY[provider]()
        if client:
            logger.info(f"Using {provider} provider (explicitly configured)")
            return client
        else:
            logger.warning(f"Provider '{provider}' configured but not available")
    else:
        logger.error(f"Unknown provider: {provider}")
    
    return None
```

### Settings Integration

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
        description="Model name for the selected provider",
    )
    use_ollama: bool = True  # Legacy, kept for backward compatibility
    
    # Provider-specific settings
    ollama_endpoint: str = "http://localhost:11434"
    openai_api_key: str | None = None
    azure_openai_api_key: str | None = None
    azure_openai_endpoint: str | None = None
```

## Usage Examples

### Example 1: Using OLLAMA (Default)

```bash
# .env
LLM_PROVIDER=auto
LLM_MODEL=mistral
OLLAMA_ENDPOINT=http://localhost:11434
```

With OLLAMA running locally, the system will automatically detect and use it.

### Example 2: Force OpenAI Provider

```bash
# .env
LLM_PROVIDER=openai
LLM_MODEL=gpt-4
OPENAI_API_KEY=sk-proj-xxx...
```

All agents and workflows will use OpenAI's GPT-4 model exclusively.

### Example 3: Azure OpenAI

```bash
# .env
LLM_PROVIDER=azure
LLM_MODEL=gpt-4
AZURE_OPENAI_API_KEY=xxx...
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
```

System uses Azure's OpenAI deployment.

## How It Works in Workflows

All agents in the system automatically use the configured provider:

```python
# src/mitigator/agents/pre_processor.py (example)

def create_pre_processor_agent():
    # This automatically uses whatever provider is configured
    llm = get_language_model_client()
    
    if not llm:
        logger.warning("No LLM available, using NoOpAgent")
        return NoOpAgent()
    
    return PreProcessorAgent(llm=llm, ...)
```

**Benefits:**
- ✅ Single configuration point for entire system
- ✅ Easy to switch providers (just change `LLM_PROVIDER`)
- ✅ Auto-detection with explicit fallback order
- ✅ Works with all agents and workflows automatically
- ✅ Clear logging of which provider is being used
- ✅ Graceful fallback to NoOpAgent if no provider available

## Testing Provider Configuration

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
else:
    print(f"⚠️  No provider available")
```

## Adding New Providers

To add a new LLM provider:

1. Create a factory function in `src/common/model_client/factory.py`:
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

2. Register it in `PROVIDER_REGISTRY`:
   ```python
   PROVIDER_REGISTRY["custom"] = _get_custom_client
   ```

3. Add to `AUTO_PROVIDER_ORDER` if desired:
   ```python
   AUTO_PROVIDER_ORDER = ["ollama", "custom", "azure", "openai"]
   ```

4. Add configuration to `settings.py`:
   ```python
   custom_api_key: str | None = None
   ```

## Logging and Debugging

The system logs detailed information about provider selection:

```
INFO: Attempting to initialize OLLAMA provider...
INFO: Using ollama provider (auto-detected)
WARNING: Failed to initialize openai provider: Missing API key
INFO: Using azure provider (explicitly configured)
ERROR: Unknown provider: invalid_name
```

Check logs in:
- Standard output when running locally
- Application logs when deployed
- Backend API logs at `/tmp/backend_api.log`

## Backward Compatibility

The old `USE_OLLAMA` environment variable is deprecated but still supported via the `LLMConfig.use_ollama` field. The new `LLM_PROVIDER` variable takes precedence.

```bash
# Old way (still works):
USE_OLLAMA=true

# New way (recommended):
LLM_PROVIDER=ollama
```

## Troubleshooting

| Symptom | Cause | Solution |
|---------|-------|----------|
| "No LLM provider available" | No providers working | Check OLLAMA running or set API keys |
| Wrong provider being used | `LLM_PROVIDER` not set | Set `LLM_PROVIDER=provider_name` |
| OLLAMA client fails | OLLAMA not running | Start OLLAMA: `ollama serve` |
| OpenAI client fails | Missing API key | Set `OPENAI_API_KEY=sk-...` |
| Azure client fails | Missing credentials | Set `AZURE_OPENAI_API_KEY` and `AZURE_OPENAI_ENDPOINT` |

---

**Last Updated:** 2024
**System:** RAVEN Engine
**Status:** ✅ Production Ready
