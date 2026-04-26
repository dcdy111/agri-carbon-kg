"""
Flask 配置
"""

import os
from dataclasses import dataclass


@dataclass
class Config:
    """基础配置"""
    SECRET_KEY: str = os.getenv('SECRET_KEY', 'carbon-sink-secret-key-2026')
    DEBUG: bool = os.getenv('FLASK_DEBUG', 'true').lower() == 'true'

    # 通义千问配置
    DASHSCOPE_API_KEY: str = os.getenv('DASHSCOPE_API_KEY', '')
    LLM_MODEL: str = os.getenv('LLM_MODEL', 'qwen_flash')

    # Celery 配置
    CELERY_BROKER_URL: str = os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/0')
    CELERY_RESULT_BACKEND: str = os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')

    # 主库 MySQL（会话与消息）；留空则仅内存对话不落库
    MYSQL_HOST: str = os.getenv('MYSQL_HOST', '')
    MYSQL_PORT: str = os.getenv('MYSQL_PORT', '3306')
    MYSQL_USER: str = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD: str = os.getenv('MYSQL_PASSWORD', '')
    MYSQL_DATABASE: str = os.getenv('MYSQL_DATABASE', 'carbon_agent')

    # 可选：MongoDB 图谱快照、Neo4j 图库、Redis 缓存（见 storage 包）
    MONGODB_URI: str = os.getenv('MONGODB_URI', '')
    NEO4J_URI: str = os.getenv('NEO4J_URI', '')
    REDIS_URL: str = os.getenv('REDIS_URL', '')

    # CORS 配置
    CORS_ORIGINS: str = os.getenv('CORS_ORIGINS', '*')


@dataclass
class DevelopmentConfig(Config):
    """开发环境配置"""
    DEBUG = True


@dataclass
class ProductionConfig(Config):
    """生产环境配置"""
    DEBUG = False


@dataclass
class TestingConfig(Config):
    """测试环境配置"""
    TESTING = True
    DEBUG = True


class Settings:
    """配置管理"""

    def __init__(self):
        env = os.getenv('FLASK_ENV', 'development')

        if env == 'production':
            self.config = ProductionConfig()
        elif env == 'testing':
            self.config = TestingConfig()
        else:
            self.config = DevelopmentConfig()

    def __getattr__(self, name):
        return getattr(self.config, name)
