import os
from pathlib import Path

from dotenv import load_dotenv

from settings import Settings

# Load the .env file like _load_env does
root_env_file = Path("src/mitigator/settings.yaml").parents[2] / ".env"
print(f"Loading .env from: {root_env_file}")
print(f"  Exists: {root_env_file.exists()}")

if root_env_file.exists():
    load_dotenv(root_env_file)

print("\nEnvironment variables:")
print(f"  OPENAI_API_KEY = '{os.environ.get('OPENAI_API_KEY')}'")
print(f"  AZURE_OPENAI_API_KEY = '{os.environ.get('AZURE_OPENAI_API_KEY')}'")

# Now load settings
settings = Settings()
print("\nSettings values:")
print(f"  settings.llm.openai_api_key = '{settings.llm.openai_api_key}'")
print(f"  settings.llm.azure_openai_api_key = '{settings.llm.azure_openai_api_key}'")
print(f"  type(settings.llm.openai_api_key) = {type(settings.llm.openai_api_key)}")
print(f"  settings.llm.openai_api_key is None = {settings.llm.openai_api_key is None}")
