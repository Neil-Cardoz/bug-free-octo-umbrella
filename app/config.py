from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "checkout-api"
    environment: str = "local"
    failure_rate: float = 0.0
    publish_cloudwatch_metrics: bool = False
    aws_region: str = "ap-south-1"
    cloudwatch_namespace: str = "CloudOps/Checkout"
    jira_base_url: str | None = None
    jira_email: str | None = None
    jira_api_token: str | None = None
    jira_project_key: str = "OPS"


@lru_cache
def get_settings() -> Settings:
    return Settings()

