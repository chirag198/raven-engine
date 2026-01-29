import os
from pathlib import Path
from string import Template
from dotenv import load_dotenv
import yaml
from settings import Settings

# Replicate what load_config does
def _load_env(config_path):
    env_path = config_path.parent / ".env"
    if env_path.exists():
        load_dotenv(env_path)

def _parse_env(text):
    return Template(text).safe_substitute(os.environ)

config_path = Path("src/mitigator/settings.yaml")
config_text = config_path.read_text(encoding="utf-8")

_load_env(config_path)
config_text = _parse_env(config_text)
config_data = yaml.safe_load(config_text)

# Check what we have before applying defaults
print("BEFORE _apply_defaults:")
print(f"  openai.api_key = {config_data.get('models', {}).get('openai', {}).get('api_key')}")
print(f"  azure.api_key = {config_data.get('models', {}).get('azure_openai', {}).get('api_key')}")

# Now apply defaults like load_config does
def _is_placeholder(value):
    return isinstance(value, str) and "${" in value

settings = Settings()
models = config_data.get("models", {})
openai = models.get("openai", {})
azure = models.get("azure_openai", {})

print("\nChecking placeholders:")
print(f"  openai api_key is placeholder? {_is_placeholder(openai.get('api_key'))}")
print(f"  azure api_key is placeholder? {_is_placeholder(azure.get('api_key'))}")

def _apply_defaults(config_data):
    def _is_placeholder(value):
        return isinstance(value, str) and "${" in value

    settings = Settings()
    models = config_data.get("models", {})
    if _is_placeholder(models.get("genai_type")):
        models["genai_type"] = "openai"

    openai = models.get("openai", {})
    if _is_placeholder(openai.get("model_name")):
        openai["model_name"] = "gpt-4o"
    if _is_placeholder(openai.get("api_key")):
        openai["api_key"] = settings.llm.openai_api_key or ""

    azure = models.get("azure_openai", {})
    if _is_placeholder(azure.get("api_base")):
        azure["api_base"] = settings.llm.azure_openai_endpoint or ""
    if _is_placeholder(azure.get("api_version")):
        azure["api_version"] = ""
    if _is_placeholder(azure.get("api_key")):
        azure["api_key"] = settings.llm.azure_openai_api_key or ""
    if _is_placeholder(azure.get("deployment_name")):
        azure["deployment_name"] = ""

    config_data["models"] = models

    if _is_placeholder(config_data.get("source_language")):
        config_data["source_language"] = "python"
    if _is_placeholder(config_data.get("mitigation_input_path")):
        config_data["mitigation_input_path"] = "input/vulnerable_project"
    if _is_placeholder(config_data.get("sarif_report_path")):
        config_data["sarif_report_path"] = "input/vulnerabilities_report.sarif"
    if _is_placeholder(config_data.get("mitigation_output_path")):
        config_data["mitigation_output_path"] = "output"
    if _is_placeholder(config_data.get("log_level")):
        config_data["log_level"] = settings.logging.level

print("\nSettings values:")
print(f"  settings.llm.openai_api_key = '{settings.llm.openai_api_key}'")
print(f"  settings.llm.azure_openai_api_key = '{settings.llm.azure_openai_api_key}'")

_apply_defaults(config_data)
print("\nAFTER _apply_defaults:")
print(f"  openai.api_key = {config_data.get('models', {}).get('openai', {}).get('api_key')}")
print(f"  azure.api_key = {config_data.get('models', {}).get('azure_openai', {}).get('api_key')}")

# Now try to create MitigationConfig
from src.mitigator.config.models.mitigation_config import MitigationConfig
print("\nTrying to create MitigationConfig...")
try:
    config = MitigationConfig(**config_data)
    print("SUCCESS!")
except Exception as e:
    print(f"ERROR: {e}")
