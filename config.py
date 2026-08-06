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
    SECRET_KEY = os.getenv("SECRET_KEY", "ck_ats_v2_enterprise_secure_token_99x82")
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max por upload
    ALLOWED_EXTENSIONS = {"pdf", "docx", "doc"}

    # MySQL 8.0 Multi-Tenant Config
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


# Garantir que a pasta de uploads exista
os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
