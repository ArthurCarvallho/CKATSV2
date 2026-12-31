"""
============================================================================
CK ATS V2 - BANCO DE TALENTOS GLOBAL (Multi-Tenant)
Pesquisa Rápida por Habilidades, Senioridade e Nome
============================================================================
"""

from flask import Blueprint, current_app, render_template, request, session
from database.database import db_manager
from routes.auth_routes import login_required

talentos_bp = Blueprint("talentos", __name__, url_prefix="/talentos")


@talentos_bp.route("/")
@login_required
def index():
    """Tabela global de candidatos da empresa com busca instantânea."""
    id_empresa = session.get("id_empresa", 1)
    termo = request.args.get("q", "").strip()
    habilidade = request.args.get("skill", "").strip()

    candidatos = db_manager.listar_banco_talentos(
        id_empresa,
        termo_busca=termo,
        habilidade=habilidade,
        somente_seed=current_app.config["DEMO_MODE"],
    )

    return render_template(
        "talentos/index.html",
        active_page="talentos",
        candidatos=candidatos,
        termo_busca=termo,
        habilidade_filtro=habilidade,
        total_talentos=len(candidatos),
        recruiter_name=session.get("nome_gestor", "Recrutador Demo"),
        recruiter_role=session.get("cargo_gestor", "Sr. Talent Acquisition"),
        id_empresa=f"Empresa #{id_empresa}"
    )
