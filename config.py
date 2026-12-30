"""
============================================================================
CK ATS V2 - CONFIGURAÇÕES DO SISTEMA
Gerenciamento centralizado de variáveis de ambiente e segurança
============================================================================
"""

import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    """Configurações base para execução corporativa do Flask."""
    IS_VERCEL = os.getenv("VERCEL", "").lower() in {"1", "true"}
    SECRET_KEY = os.getenv("SECRET_KEY") or (
        "" if IS_VERCEL else os.urandom(64).hex()
    )
    PORT = int(os.getenv("PORT", "5000"))
    DEBUG = (
        os.getenv("APP_ENV", "production").lower() in {"local", "development"}
        and os.getenv("FLASK_DEBUG", "0").lower() in {"1", "true", "yes"}
    )
    SUPABASE_DB_URL = os.getenv("SUPABASE_DB_URL", "").strip()
    DEMO_MODE = IS_VERCEL or os.getenv(
        "DEMO_MODE", "true" if not SUPABASE_DB_URL else "false"
    ).lower() in {"1", "true", "yes"}
    DEMO_ACCESS_TRACKING_ENABLED = os.getenv(
        "DEMO_ACCESS_TRACKING_ENABLED", "false"
    ).lower() in {"1", "true", "yes"}
    DEMO_ACCESS_NOTIFY_EMAIL = os.getenv("DEMO_ACCESS_NOTIFY_EMAIL", "")
    SMTP_HOST = os.getenv("SMTP_HOST", "")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    SMTP_FROM = os.getenv("SMTP_FROM", "")
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max por upload
    ALLOWED_EXTENSIONS = {"pdf", "docx", "doc"}

    # Legacy MySQL config; Supabase Postgres takes precedence when configured.
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASS = os.getenv("DB_PASS", "")
    DB_NAME = os.getenv("DB_NAME", "ck_ats_v2")
    DB_PORT = int(os.getenv("DB_PORT", 3306))

    # Google Gemini IA (Camada 2 - NLP)
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

    # Configuração de Sessão e Cookies
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
