from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "mysql+pymysql://trendsense:change-me@127.0.0.1:3306/trendsense"
    jwt_secret: str = "change-this-before-deployment"
    access_token_minutes: int = 30
    frontend_origins: str = "http://localhost:5173"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origins(self):
        return [origin.strip() for origin in self.frontend_origins.split(",") if origin.strip()]


settings = Settings()
if not settings.database_url.startswith("mysql+pymysql://"):
    raise RuntimeError("DATABASE_URL must use MySQL with the PyMySQL driver")
