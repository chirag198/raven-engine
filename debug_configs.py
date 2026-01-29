from src.mitigator.config.models.openai_config import OpenAIConfig
from src.mitigator.config.models.azure_openai_config import AzureOpenAIConfig

# Check if these can be created with None values or empty dicts
try:
    config = OpenAIConfig(api_key="", model_name="gpt-4o")
    print(f"OpenAIConfig with empty api_key: OK")
except Exception as e:
    print(f"OpenAIConfig with empty api_key: ERROR - {e}")

try:
    config = OpenAIConfig()
    print(f"OpenAIConfig with defaults: OK - api_key={config.api_key}")
except Exception as e:
    print(f"OpenAIConfig with defaults: ERROR - {e}")

try:
    config = AzureOpenAIConfig(api_key="", api_base="", api_version="", deployment_name="")
    print(f"AzureOpenAIConfig with empty values: OK")
except Exception as e:
    print(f"AzureOpenAIConfig with empty values: ERROR - {e}")

try:
    config = AzureOpenAIConfig()
    print(f"AzureOpenAIConfig with defaults: OK - api_key={config.api_key}")
except Exception as e:
    print(f"AzureOpenAIConfig with defaults: ERROR - {e}")

# Now try the full LanguageModelConfig
from src.mitigator.config.models.model_client_config import LanguageModelConfig

try:
    config = LanguageModelConfig(genai_type="openai", openai=OpenAIConfig(api_key="", model_name="gpt-4o"), azure_openai=AzureOpenAIConfig(api_key="", api_base="", api_version="", deployment_name=""))
    print(f"LanguageModelConfig with empty values: OK")
except Exception as e:
    print(f"LanguageModelConfig with empty values: ERROR - {e}")
