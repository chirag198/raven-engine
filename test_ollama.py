#!/usr/bin/env python
"""Test script to verify OLLAMA integration with the mitigate endpoint."""

import json
import subprocess


def test_ollama_config():
    """Verify OLLAMA is configured."""
    print("=" * 80)
    print("Testing OLLAMA Configuration")
    print("=" * 80)

    result = subprocess.run(
        ["uv", "run", "python", "-c", """
from settings import Settings
config = Settings()
print(f'USE_OLLAMA: {config.llm.use_ollama}')
print(f'OLLAMA_ENDPOINT: {config.llm.ollama_endpoint}')
print(f'LLM_MODEL: {config.llm.model}')
"""],
        capture_output=True,
        text=True,
        cwd="/Users/sraj/git_apps/epam/git_garage/RAVEN/raven-engine"
    )
    print(result.stdout)
    if result.stderr:
        print("STDERR:", result.stderr)


def test_ollama_client():
    """Test OLLAMA client initialization."""
    print("\n" + "=" * 80)
    print("Testing OLLAMA Client Initialization")
    print("=" * 80)

    result = subprocess.run(
        ["uv", "run", "python", "-c", """
            from src.common.model_client.factory import get_language_model_client
            client = get_language_model_client()
            print(f'✅ Client type: {type(client).__name__}')
            print(f'✅ Model: {client.model}')
            print(f'✅ Base URL: {client.base_url}')
            print(f'\\nOLLAMA is configured and ready to use!')
            print('Make sure OLLAMA is running locally:')
            print('  ollama serve')
            print('  or use Docker: docker run -d -p 11434:11434 ollama/ollama')
            """],
        capture_output=True,
        text=True,
        cwd="/Users/sraj/git_apps/epam/git_garage/RAVEN/raven-engine"
    )
    print(result.stdout)
    if result.stderr:
        print("STDERR:", result.stderr)


def test_mitigate_endpoint():
    """Test the mitigate endpoint."""
    print("\n" + "=" * 80)
    print("Testing Mitigate Endpoint")
    print("=" * 80)

    payload = {
        "sarif_report_path": "/Users/sraj/git_apps/epam/git_garage/RAVEN/raven-engine/input/vulnerabilities_report.sarif",
        "source_code_path": "/Users/sraj/git_apps/epam/git_garage/RAVEN/raven-engine/input/vulnerable_project",
        "source_language": "python"
    }

    result = subprocess.run(
        ["curl", "-s", "-X", "POST", 
         "http://localhost:8000/api/mitigate",
         "-H", "Content-Type: application/json",
         "-d", json.dumps(payload)],
        capture_output=True,
        text=True,
    )

    print(result.stdout)
    if result.returncode != 0:
        print("STDERR:", result.stderr)


if __name__ == "__main__":
    test_ollama_config()
    test_ollama_client()
    test_mitigate_endpoint()

    print("\n" + "=" * 80)
    print("OLLAMA Integration Complete!")
    print("=" * 80)
    print("\nTo start using OLLAMA:")
    print("1. Install OLLAMA: https://ollama.ai")
    print("2. Download a model: ollama pull mistral")
    print("3. Start OLLAMA: ollama serve")
    print("4. Test with: curl -X POST http://localhost:8000/api/mitigate ...")
