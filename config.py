"""
根据环境变量 ENV 区分开发/生产，集中管理数据库连接与 CORS。
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ENV = os.getenv("ENV", "development").lower()

if ENV == "production":
    DATABASE_URL = os.getenv("DATABASE_URL")
    if not DATABASE_URL:
        raise ValueError("生产环境必须设置环境变量 DATABASE_URL")
    _origins = os.getenv("ALLOWED_ORIGINS", "")
    ALLOWED_ORIGINS = [s.strip() for s in _origins.split(",") if s.strip()]
    if not ALLOWED_ORIGINS:
        raise ValueError("生产环境必须设置环境变量 ALLOWED_ORIGINS（逗号分隔，如 https://example.com）")
else:
    # development：本地 SQLite 与 localhost:3000
    DATABASE_URL = os.getenv("DATABASE_URL", str(BASE_DIR / "blog.db"))
    _origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000")
    ALLOWED_ORIGINS = [s.strip() for s in _origins.split(",") if s.strip()]
    if not ALLOWED_ORIGINS:
        ALLOWED_ORIGINS = ["http://localhost:3000"]
