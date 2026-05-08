"""VDTS 全局配置"""
import os
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    PROJECT_NAME: str = "VDTS 医疗健康智能体平台"
    VERSION: str = "0.1.0"
    DEBUG: bool = True

    # 数据库
    DATABASE_URL: str = "sqlite+aiosqlite:///./vdts.db"
    REDIS_URL: str = "redis://localhost:6379/0"

    # LLM
    LLM_API_KEY: str = Field(default="sk-xxx", validation_alias="OPENAI_API_KEY")
    LLM_BASE_URL: str = Field(default="https://api.openai.com/v1", validation_alias="OPENAI_BASE_URL")
    LLM_MODEL: str = "gpt-4o-mini"
    EMBEDDING_MODEL: str = "text-embedding-3-small"

    # 向量数据库
    CHROMA_PERSIST_DIR: str = "./chroma_data"

    # 知识图谱
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "password"

    # 服务端口
    API_GATEWAY_PORT: int = 8000
    AGENT_ENGINE_PORT: int = 8001
    MEDICATION_AGENT_PORT: int = 8002
    DATA_COLLECTION_PORT: int = 8003
    INTERVENTION_AGENT_PORT: int = 8004
    EFFICACY_AGENT_PORT: int = 8005
    RAG_SERVICE_PORT: int = 8006
    KG_SERVICE_PORT: int = 8007
    RL_OPTIMIZER_PORT: int = 8008

    # 安全
    JWT_SECRET: str = "vdts-jwt-secret-dev"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "allow"}


settings = Settings()
