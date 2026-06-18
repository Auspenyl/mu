import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / '.env')

DEFAULT_DATABASE_URL = 'mysql+pymysql://root:123456@127.0.0.1:3306/smart_rental'


class BaseConfig:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        DEFAULT_DATABASE_URL,
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_AS_ASCII = False
    MAX_CONTENT_LENGTH = 20 * 1024 * 1024
    UPLOAD_FOLDER = os.path.join(os.getcwd(), 'uploads')
    # 支持 图片 + VR/3D模型格式
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'glb', 'gltf'}
    # Redis / caching / rate limit defaults (can be overridden via env)
    REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    CACHE_TYPE = os.getenv('CACHE_TYPE', 'null')
    CACHE_REDIS_URL = os.getenv('CACHE_REDIS_URL', REDIS_URL)
    # Flask-Limiter uses RATELIMIT_STORAGE_URI (not URL)
    RATELIMIT_STORAGE_URI = os.getenv('RATELIMIT_STORAGE_URI', REDIS_URL)


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
    # Use simple in-memory cache for development to avoid null warnings
    CACHE_TYPE = os.getenv('CACHE_TYPE', 'simple')


class TestingConfig(BaseConfig):
    TESTING = True
    # 测试环境强制使用 SQLite 内存数据库，绝对不会影响 MySQL 生产数据库！
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    
class ProductionConfig(BaseConfig):
    DEBUG = False
    # In production default to Redis-based cache; set REDIS_URL env var accordingly
    CACHE_TYPE = os.getenv('CACHE_TYPE', 'redis')


config_map = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
