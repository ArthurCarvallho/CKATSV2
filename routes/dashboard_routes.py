"""
============================================================================
CK ATS V2 - DASHBOARD INTELIGENTE CONTROLLER
Cockpit Executivo de Telemetria, Pódio e ROI
============================================================================
"""

from flask import Blueprint, current_app, render_template, session
from database.database import db_manager
from routes.auth_routes import login_required

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@dashboard_bp.route("/dashboard")
@login_required
def index():
    """Renderiza a visão principal do Cockpit com dados dinâmicos do Tenant."""
    id_empresa = session.get("id_empresa", 1)
    
    # Obter lista de vagas ativas para a tabela e o seletor do pódio
    somente_seed = current_app.config["DEMO_MODE"]
    vagas = db_manager.listar_vagas(id_empresa, somente_seed=somente_seed)
    metricas = db_manager.obter_metricas_dashboard(
        id_empresa, somente_seed=somente_seed
    )
    podio_por_vaga = {}
    for vaga in vagas:
        candidatos = db_manager.listar_candidatos_vaga(
            vaga["ID_VAGA"], id_empresa, somente_seed=somente_seed
        )
        podio_por_vaga[str(vaga["ID_VAGA"])] = [
            {
                "name": candidato.get("NOME") or "Nome não informado",
                "title": candidato.get("CARGO_ATUAL") or "Cargo não informado",
                "location": candidato.get("CIDADE_ESTADO")
                or "Localidade não informada",
                "score": (
                    float(candidato["SCORE_TOTAL"])
                    if candidato.get("SCORE_TOTAL") is not None
                    else None
                ),
                "status": candidato.get("STATUS_PROCESSO")
                or "Etapa não informada",
                "summary": candidato.get("RESUMO_IA") or "",
            }
            for candidato in candidatos[:3]
        ]

    nome_gestor = session.get("nome_gestor", "Recrutador Demo")
    iniciais = "".join([n[0] for n in nome_gestor.split()[:2]]).upper() or "RS"

    context = {
        "active_page": "dashboard",
        "recruiter_name": nome_gestor,
        "recruiter_role": session.get("cargo_gestor", "Sr. Talent Acquisition"),
        "recruiter_initials": iniciais,
        "id_empresa": f"Empresa #{id_empresa}",
        "metricas": metricas,
        "vagas": vagas,
        "podio_por_vaga": podio_por_vaga,
    }
    return render_template("dashboard.html", **context)
