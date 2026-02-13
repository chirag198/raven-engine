# EPAM DIAL Integration Guide

## Overview

The RAVEN Engine now supports **EPAM DIAL** (Distributed Inference for AI Language models) as an LLM provider. DIAL provides access to various AI models through EPAM's unified API gateway at `https://ai-proxy.lab.epam.com`.

DIAL uses the Azure OpenAI API format, making it compatible with LangChain's `AzureChatOpenAI` client.

---

## Quick Start

### 1. Get Your DIAL Credentials

Visit [EPAM AI DIAL](https://ai-proxy.lab.epam.com) to obtain:
- **API Key**: Your authentication token
- **Deployment Name**: The model you want to use (e.g., `claude-sonnet-4-5@20250929`, `gpt-4`, `gpt-3.5-turbo`)

### 2. Configure Environment Variables

Add the following to your `.env` file:

```bash
# Set DIAL as your LLM provider
LLM_PROVIDER=dial

# DIAL credentials
DIAL_API_KEY=your_dial_api_key_here
DIAL_DEPLOYMENT=claude-sonnet-4-5@20250929

# Optional: Override defaults if needed
DIAL_ENDPOINT=https://ai-proxy.lab.epam.com
DIAL_API_VERSION=2024-02-01
```

### 3. Test the Integration

Run the test script to verify everything is working:

```bash
cd raven-engine
python test_dial_integration.py
```

Expected output:
```
✅ DIAL configuration looks good!
✅ Successfully initialized LLM client: AzureChatOpenAI
✅ DIAL inference test successful!
🎉 All tests passed! DIAL integration is working correctly.
```

---

## Configuration Options

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `LLM_PROVIDER` | LLM provider selection | `auto` | Yes (set to `dial`) |
| `DIAL_API_KEY` | Your DIAL API key | - | Yes |
| `DIAL_DEPLOYMENT` | Model deployment name | - | Yes |
| `DIAL_ENDPOINT` | DIAL API endpoint | `https://ai-proxy.lab.epam.com` | No |
| `DIAL_API_VERSION` | Azure OpenAI API version | `2024-02-01` | No |

### Provider Selection Modes

The `LLM_PROVIDER` setting supports multiple modes:

1. **`dial` (Recommended)**: Use DIAL exclusively
   ```bash
   LLM_PROVIDER=dial
   ```

2. **`auto`**: Try providers in priority order: ollama → dial → azure → openai
   ```bash
   LLM_PROVIDER=auto
   ```
   > DIAL will be used if Ollama is not available and DIAL credentials are configured.

3. **Other providers**: `ollama`, `openai`, `azure`

---

## Available Models

DIAL provides access to various models through different deployments:

### Claude Models (Anthropic)
- `claude-sonnet-4-5@20250929` - Claude 4.5 Sonnet (latest)
- `claude-3-5-sonnet-20241022` - Claude 3.5 Sonnet
- `claude-3-opus-20240229` - Claude 3 Opus

### GPT Models (OpenAI)
- `gpt-4` - GPT-4 (latest)
- `gpt-4-turbo` - GPT-4 Turbo
- `gpt-3.5-turbo` - GPT-3.5 Turbo

> **Note**: Available models may vary. Check EPAM's DIAL documentation for the current list.

---

## Architecture Integration

DIAL integrates seamlessly with RAVEN's existing LLM provider system:

```
┌─────────────────────────────────┐
│ Application Layer               │
│ (Agents, Workflows, etc.)       │
└────────────┬────────────────────┘
             │
┌────────────▼────────────────────┐
│ Model Client Factory            │
│ src/common/model_client/        │
│ factory.py                      │
└────────────┬────────────────────┘
             │
    ┌────────┴────────┐
    ↓                 ↓
┌─────────┐     ┌──────────────┐
│ Ollama  │ ... │ DIAL         │
│ OpenAI  │     │ (Azure API)  │
│ Azure   │     └──────────────┘
└─────────┘
```

### Key Files

1. **`settings.py`**: DIAL configuration fields (lines 70-80)
   - `dial_api_key`
   - `dial_endpoint`
   - `dial_deployment`
   - `dial_api_version`

2. **`src/common/model_client/factory.py`**: DIAL client implementation
   - `_get_dial_client()` function (lines 99-128)
   - Registered in `PROVIDER_REGISTRY` (line 136)
   - Included in `AUTO_PROVIDER_ORDER` (line 140)

3. **`.env.example`**: Configuration template (lines 77-83)

---

## Usage Examples

### Example 1: Basic API Call

```python
from src.common.model_client.factory import get_language_model_client

# Initialize client (automatically uses DIAL if configured)
client = get_language_model_client()

# Make a simple query
response = client.invoke("What is the capital of France?")
print(response.content)
```

### Example 2: Using with Agent Registry

DIAL works automatically with the existing agent system:

```python
from src.common.agents.registry import AgentRegistry

# Agent registry uses DIAL as the LLM backend
registry = AgentRegistry()

# All agents will use DIAL for LLM operations
agent = registry.get_agent("PreProcessorAgent")
result = agent.invoke({
    "vulnerability_report": sarif_report,
    "source_language": "python"
})
```

### Example 3: Switching Models

Change models by updating the deployment name:

```bash
# Use Claude Sonnet
DIAL_DEPLOYMENT=claude-sonnet-4-5@20250929

# Or use GPT-4
DIAL_DEPLOYMENT=gpt-4

# Or use GPT-3.5 (faster, cheaper)
DIAL_DEPLOYMENT=gpt-3.5-turbo
```

---

## Troubleshooting

### Issue: "EPAM DIAL credentials not configured"

**Cause**: `DIAL_API_KEY` or `DIAL_DEPLOYMENT` not set.

**Solution**:
1. Verify `.env` file exists in project root
2. Check that `DIAL_API_KEY` and `DIAL_DEPLOYMENT` are set
3. Restart the application to reload environment variables

### Issue: "Failed to initialize EPAM DIAL"

**Cause**: Invalid credentials or network issues.

**Solution**:
1. Verify API key is correct
2. Check network connectivity to `https://ai-proxy.lab.epam.com`
3. Ensure deployment name is valid
4. Check DIAL service status

### Issue: "No LLM provider could be initialized in auto mode"

**Cause**: None of the configured providers are available.

**Solution**:
1. Set `LLM_PROVIDER=dial` explicitly to use only DIAL
2. Verify DIAL credentials are configured correctly
3. Run `python test_dial_integration.py` to diagnose issues

### Issue: Rate Limiting or Quota Exceeded

**Cause**: DIAL API rate limits or quota exceeded.

**Solution**:
1. Check your DIAL account quota
2. Implement retry logic with exponential backoff
3. Consider using a cheaper model (e.g., `gpt-3.5-turbo` instead of `gpt-4`)

---

## Performance Considerations

### Model Selection

| Model | Speed | Cost | Use Case |
|-------|-------|------|----------|
| `gpt-3.5-turbo` | Fast | Low | Simple tasks, high volume |
| `gpt-4` | Medium | Medium | Complex reasoning |
| `claude-sonnet-4-5` | Medium | Medium | Balanced performance |

### Best Practices

1. **Use appropriate models**: Don't use expensive models for simple tasks
2. **Set temperature=0**: For deterministic outputs (already configured)
3. **Implement caching**: Cache LLM responses for repeated queries
4. **Monitor usage**: Track token usage to optimize costs

---

## Security Considerations

### API Key Management

🔒 **Never commit API keys to version control!**

- Store API keys in `.env` file (ignored by git)
- Use environment variables in production
- Rotate keys regularly
- Use separate keys for development and production

### Network Security

- DIAL uses HTTPS encryption for all API calls
- All traffic goes through EPAM's secure gateway
- No direct model API access required

---

## Migration from Other Providers

### From Ollama

```bash
# Before (Ollama)
LLM_PROVIDER=ollama
LLM_MODEL=mistral

# After (DIAL)
LLM_PROVIDER=dial
DIAL_DEPLOYMENT=claude-sonnet-4-5@20250929
```

### From OpenAI

```bash
# Before (OpenAI)
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
LLM_MODEL=gpt-4

# After (DIAL)
LLM_PROVIDER=dial
DIAL_API_KEY=your_dial_key
DIAL_DEPLOYMENT=gpt-4
```

### From Azure OpenAI

DIAL uses the same API format as Azure OpenAI, so migration is straightforward:

```bash
# Before (Azure OpenAI)
LLM_PROVIDER=azure
AZURE_OPENAI_API_KEY=...
AZURE_OPENAI_ENDPOINT=https://...

# After (DIAL)
LLM_PROVIDER=dial
DIAL_API_KEY=your_dial_key
DIAL_ENDPOINT=https://ai-proxy.lab.epam.com
```

---

## Testing and Validation

### Automated Testing

Run the included test script:

```bash
python test_dial_integration.py
```

This tests:
1. ✅ Configuration validation
2. ✅ Client initialization
3. ✅ Basic inference

### Manual Testing

Test DIAL in the RAVEN API:

```bash
# Start the backend
python main.py

# Test health endpoint with LLM readiness
curl http://localhost:8000/api/ai-readiness
```

Expected response:
```json
{
  "llm_provider": "dial",
  "llm_available": true,
  "model": "claude-sonnet-4-5@20250929"
}
```

---

## Support and Resources

### Documentation
- [EPAM AI DIAL Portal](https://ai-proxy.lab.epam.com)
- [RAVEN Architecture](./ARCHITECTURE.md)
- [LangChain Azure OpenAI Docs](https://python.langchain.com/docs/integrations/chat/azure_chat_openai)

### Getting Help
- Check DIAL service status
- Review logs: `settings.py` logging configuration
- Contact EPAM AI Platform team for DIAL-specific issues

---

## Changelog

### Version 1.0 (Feb 2026)
- ✅ Initial DIAL integration
- ✅ Support for Azure OpenAI-compatible API
- ✅ Auto-provider detection
- ✅ Test script and documentation
- ✅ Full LangChain integration

---

## Future Enhancements

Potential improvements for DIAL integration:

1. **Multi-model routing**: Use different DIAL models for different tasks
2. **Cost tracking**: Monitor and report token usage per DIAL deployment
3. **A/B testing**: Compare DIAL models against other providers
4. **Caching layer**: Implement response caching to reduce API calls
5. **Retry logic**: Advanced retry strategies for rate limiting

---

**Congratulations!** You've successfully integrated EPAM DIAL with the RAVEN Engine. 🎉
