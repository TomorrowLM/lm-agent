"""应用配置 —— 统一加载 .env，提供类型安全的配置项"""

from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings


# config.py 位于 src/core，向上三级到达项目根目录。
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_FILE)


class Settings(BaseSettings):
    # 应用
    app_name: str = "LM Agent API"
    app_version: str = "0.1.0"
    debug: bool = False

    # 服务
    host: str = "127.0.0.1"
    port: int = 3000
    
    # 数据库
    database_url: str = "postgresql+asyncpg://postgres:111@localhost:5432/postgres"

    # LLM
    ai_base_url: str = "https://api.openai.com/v1"
    openai_base_url: str = "https://api.openai.com/v1"
    openai_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com/v1"
    deepseek_api_key: str = ""
    glm_base_url: str = ""
    glm_api_key: str = ""

    model_config = {
        "env_file": ENV_FILE,
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


settings = Settings()
