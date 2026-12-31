"""
============================================================================
CK ATS V2 - APLICAÇÃO PRINCIPAL (Flask Application Factory)
Sistema Corporativo de Triagem e Ranqueamento de Currículos com IA
Autor: Arthur Carvalho / CakaLabs
============================================================================
"""

import os

from flask import Flask, session
from config import Config
from database.database import db_manager
from engine.camadadois import has_configured_gemini_key

# Importar Blueprints Modulares
from routes.auth_routes import auth_bp
from routes.dashboard_routes import dashboard_bp
from routes.vagas_routes import vagas_bp
from routes.talentos_routes import talentos_bp
from routes.config_routes import config_bp
from routes.api_routes import api_bp
from routes.relatorios_routes import relatorios_bp


def create_app(config_class=Config):
    """Fábrica de aplicação Flask modular e extensível."""
    app = Flask(__name__)
    app.config.from_object(config_class)
    if app.config["IS_VERCEL"]:
        if not app.config["SECRET_KEY"]:
            raise RuntimeError("SECRET_KEY é obrigatória no Vercel.")
        if not app.config["SUPABASE_DB_URL"]:
            raise RuntimeError("SUPABASE_DB_URL é obrigatória no Vercel.")
        app.config["DEMO_MODE"] = True

    # Registro de Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(vagas_bp)
    app.register_blueprint(talentos_bp)
    app.register_blueprint(config_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(relatorios_bp)

    @app.context_processor
    def demo_banner_context():
        return {
            "demo_mode": app.config["DEMO_MODE"],
            "simulated_ai": not has_configured_gemini_key(
                app.config["GEMINI_API_KEY"]
            ),
            "upload_vagas": (
                db_manager.listar_vagas(session["id_empresa"])
                if "id_empresa" in session and not app.config["DEMO_MODE"]
                else []
            ),
        }

    @app.before_request
    def record_demo_link_access():
        from flask import request

        if (
            app.config["DEMO_ACCESS_TRACKING_ENABLED"]
            and request.endpoint != "static"
        ):
            from demo_access import record_and_notify

            try:
                record_and_notify(app.config)
            except Exception:
                app.logger.exception("Falha ao registrar acesso à demonstração.")

    # Inicializar banco de dados se conectado
    db_manager.iniciar_banco()
    if app.config["DEMO_MODE"]:
        db_manager.limpar_ips_auditoria_demo(1)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(
        debug=app.config["DEBUG"],
        host="0.0.0.0",
        port=int(os.environ.get("PORT", app.config["PORT"])),
    )