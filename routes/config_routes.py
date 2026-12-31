"""
============================================================================
CK ATS V2 - CONFIGURAÇÕES DO SISTEMA E TRILHA DE AUDITORIA
Preferências B2B, Tema Claro/Escuro, Idiomas e Compliance
============================================================================
"""

from flask import Blueprint, current_app, render_template, request, session, flash, redirect, url_for
from database.database import db_manager
from routes.auth_routes import login_required
from demo_access import DEMO_READ_ONLY_MESSAGE

config_bp = Blueprint("configuracoes", __name__, url_prefix="/configuracoes")


@config_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    """Painel de configurações do sistema e consulta de auditoria."""
    id_empresa = session.get("id_empresa", 1)
    id_gestor = session.get("id_gestor", 1)

    if request.method == "POST":
        if current_app.config["DEMO_MODE"]:
            flash(DEMO_READ_ONLY_MESSAGE, "warning")
            return redirect(url_for("configuracoes.index"))

        idioma = request.form.get("idioma", "pt-BR")
        session["idioma"] = idioma

        db_manager.registrar_log_auditoria(
            id_empresa=id_empresa,
            id_gestor=id_gestor,
            acao="ATUALIZAR_PREFERENCIAS",
            detalhes=f"Idioma alterado para {idioma}"
        )

        flash("Preferências atualizadas com sucesso!", "success")
        return redirect(url_for("configuracoes.index"))

    logs = (
        []
        if current_app.config["DEMO_MODE"]
        else db_manager.listar_logs_auditoria(id_empresa, limite=15)
    )

    return render_template(
        "configuracoes/index.html",
        active_page="configuracoes",
        logs=logs,
        recruiter_name=session.get("nome_gestor", "Recrutador Demo"),
        recruiter_role=session.get("cargo_gestor", "Sr. Talent Acquisition"),
        id_empresa=f"Empresa #{id_empresa}"
    )
