"""
============================================================================
CK ATS V2 - APLICAÇÃO PRINCIPAL (Flask Application Factory)
Sistema Corporativo de Triagem e Ranqueamento de Currículos com IA
Autor: Arthur Carvalho / CakaLabs
============================================================================
"""

from flask import Flask
from config import Config
from database.database import db_manager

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

    # Registro de Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(vagas_bp)
    app.register_blueprint(talentos_bp)
    app.register_blueprint(config_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(relatorios_bp)

    # Inicializar banco de dados se conectado
    try:
        db_manager.iniciar_banco()
    except Exception as e:
        print(f"[AVISO APP] Não foi possível executar auto-inicialização do banco: {e}")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)