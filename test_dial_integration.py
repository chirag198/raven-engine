#!/usr/bin/env python3
"""Test script for EPAM DIAL integration.

This script tests the DIAL LLM provider integration with the RAVEN Engine.
Run this after configuring DIAL credentials in your .env file.

Usage:
    python test_dial_integration.py
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from openai import AzureOpenAI
from settings import Settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Global client instance
_dial_client = None


def test_dial_configuration():
    """Test if DIAL is properly configured in settings."""
    print("\n" + "=" * 60)
    print("TESTING EPAM DIAL CONFIGURATION")
    print("=" * 60)

    config = Settings()

    print(f"\n📋 LLM Configuration:")
    print(f"  Provider: {config.llm.provider}")
    print(f"  Model: {config.llm.model}")
    print(f"\n🔌 DIAL Settings:")
    print(f"  Endpoint: {config.llm.dial_endpoint}")
    print(f"  API Version: {config.llm.dial_api_version}")
    print(f"  Deployment: {config.llm.dial_deployment if config.llm.dial_deployment else '(not set)'}")
    print(f"  API Key: {'✅ Set' if config.llm.dial_api_key else '❌ Not set'}")

    if not config.llm.dial_api_key:
        print("\n⚠️  WARNING: DIAL_API_KEY is not set!")
        print("   Set it in your .env file to use DIAL.")
        return False

    if not config.llm.dial_deployment:
        print("\n⚠️  WARNING: DIAL_DEPLOYMENT is not set!")
        print("   Set it in your .env file (e.g., 'claude-sonnet-4-5@20250929').")
        return False

    print("\n✅ DIAL configuration looks good!")
    return True


def get_dial_client():
    """Get or create DIAL client using AzureOpenAI (like the notebook)."""
    global _dial_client
    
    if _dial_client is not None:
        return _dial_client
    
    config = Settings()
    
    try:
        _dial_client = AzureOpenAI(
            api_key=config.llm.dial_api_key,
            api_version=config.llm.dial_api_version,
            azure_endpoint=config.llm.dial_endpoint
        )
        return _dial_client
    except Exception as e:
        logger.error(f"Failed to create DIAL client: {e}")
        return None


def test_dial_client():
    """Test if DIAL client can be initialized."""
    print("\n" + "=" * 60)
    print("TESTING DIAL CLIENT INITIALIZATION")
    print("=" * 60)

    try:
        client = get_dial_client()

        if client is None:
            print("\n❌ Failed to initialize DIAL client!")
            print("   Check your configuration and ensure credentials are set.")
            return False

        print(f"\n✅ Successfully initialized DIAL client: {type(client).__name__}")
        return True

    except Exception as e:
        print(f"\n❌ Error initializing client: {e}")
        return False


def test_dial_inference():
    """Test if DIAL can perform a simple inference."""
    print("\n" + "=" * 60)
    print("TESTING DIAL INFERENCE")
    print("=" * 60)

    try:
        client = get_dial_client()
        config = Settings()

        if client is None:
            print("\n❌ Cannot test inference - client not initialized")
            return False

        print("\n📤 Sending test prompt to DIAL...")
        print(f"   Using deployment: {config.llm.dial_deployment}")
        test_prompt = "What is 2 + 2? Answer with just the number."

        # Use the chat completions API like in the notebook
        response = client.chat.completions.create(
            model=config.llm.dial_deployment,
            messages=[{"role": "user", "content": test_prompt}]
        )

        # Extract content from response
        content = response.choices[0].message.content

        print(f"📥 Response received: {content}")
        print("\n✅ DIAL inference test successful!")
        return True

    except Exception as e:
        print(f"\n❌ Error during inference: {e}")
        print(f"   Details: {type(e).__name__}")
        return False


def main():
    """Run all DIAL integration tests."""
    print("\n" + "=" * 60)
    print("EPAM DIAL INTEGRATION TEST")
    print("=" * 60)

    results = []

    # Test 1: Configuration
    results.append(("Configuration", test_dial_configuration()))

    # Test 2: Client initialization (only if config is good)
    if results[0][1]:
        results.append(("Client Initialization", test_dial_client()))
    else:
        print("\n⏭️  Skipping client tests due to configuration issues")
        results.append(("Client Initialization", False))

    # Test 3: Inference (only if client initialized)
    if results[1][1]:
        results.append(("Inference", test_dial_inference()))
    else:
        print("\n⏭️  Skipping inference test due to client initialization failure")
        results.append(("Inference", False))

    # Print summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {test_name}: {status}")

    total_passed = sum(1 for _, passed in results if passed)
    print(f"\n  Total: {total_passed}/{len(results)} tests passed")

    if total_passed == len(results):
        print("\n🎉 All tests passed! DIAL integration is working correctly.")
        return 0
    else:
        print("\n⚠️  Some tests failed. Check the output above for details.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
