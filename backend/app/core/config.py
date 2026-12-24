from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    APP_NAME: str = "Krikbuzz Live"

    DATABASE_URL: str

    SECRET_KEY: str

    GROQ_API_KEY: str = ""

    GROQ_MODEL: str = "openai/gpt-oss-120b"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    DB_POOL_SIZE: int = 5

    DB_MAX_OVERFLOW: int = 10

    DB_POOL_TIMEOUT: int = 30

    DB_POOL_RECYCLE: int = 1800

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()
