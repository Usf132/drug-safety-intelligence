"""One shared credential per process. No keys, no secrets."""
from functools import lru_cache

from azure.identity import DefaultAzureCredential, get_bearer_token_provider

from . import config


@lru_cache(maxsize=1)
def get_credential() -> DefaultAzureCredential:
    return DefaultAzureCredential()


@lru_cache(maxsize=1)
def get_token_provider():
    return get_bearer_token_provider(get_credential(), config.COGNITIVE_SCOPE)


@lru_cache(maxsize=1)
def get_openai_client():
    from openai import AzureOpenAI  # imported lazily
    return AzureOpenAI(
        azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
        azure_ad_token_provider=get_token_provider(),
        api_version=config.AZURE_OPENAI_API_VERSION,
        max_retries=8,
    )