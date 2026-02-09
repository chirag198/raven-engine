"""Configuration management system for the vulnerability mitigation assistant.

This package provides YAML-based configuration with environment variable substitution
and Pydantic validation. The system separates sensitive data (API keys) from
application settings using settings.yaml and .env files.

Components:
- load_config: Configuration loader with YAML parsing
- models/: Pydantic models for validation
- errors: Custom configuration exceptions
"""
