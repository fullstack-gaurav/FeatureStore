from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database settings
    database_url: str = "sqlite:///./feature_store.db"
    
    # API settings
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    
    # External API settings (for ingestion)
    external_api_base_url: Optional[str] = None
    external_api_key: Optional[str] = None
    
    # Excel settings
    excel_upload_path: str = "./data/uploads"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()

