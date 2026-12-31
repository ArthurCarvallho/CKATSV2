"""
============================================================================
CK ATS V2 - GESTÃO ESTRATÉGICA DE VAGAS E PIPELINE KANBAN
Cadastro com Pesos de Habilidades (1 a 5) e Visão Kanban por Vaga
============================================================================
"""

from flask import Blueprint, current_app, render_template, request, redirect, url_for, session, flash, jsonify
from database.database import db_manager
from routes.auth_routes import login_required
from demo_access import DEMO_READ_ONLY_MESSAGE

vagas_bp = Blueprint("vagas", __name__, url_prefix="/vagas")


@vagas_bp.route("/")
@login_required
def index():
    """Listagem de todas as vagas cadastradas no Tenant."""
    id_empresa = session.get("id_empresa", 1)
    vagas = db_manager.listar_vagas(
        id_empresa, somente_seed=current_app.config["DEMO_MODE"]
    )
    
    return render_template(
        "vagas/index.html",
        active_page="vagas",
        vagas=vagas,
        recruiter_name=session.get("nome_gestor", "Recrutador Demo"),
        recruiter_role=session.get("cargo_gestor", "Sr. Talent Acquisition"),
        id_empresa=f"Empresa #{id_empresa}"
    )


@vagas_bp.route("/cadastrar", methods=["GET", "POST"])
@login_required
def cadastrar():
    """Formulário estratégico para definir vaga, habilidades e pesos (1 a 5)."""
    id_empresa = session.get("id_empresa", 1)
    id_gestor = session.get("id_gestor", 1)

    if request.method == "POST":
        if current_app.config["DEMO_MODE"]:
            flash(DEMO_READ_ONLY_MESSAGE, "warning")
            return redirect(url_for("vagas.cadastrar"))

        titulo = request.form.get("titulo", "").strip()
        departamento = request.form.get("departamento", "Geral").strip()
        localizacao = request.form.get("localizacao", "Remoto").strip()
        descricao = request.form.get("descricao", "").strip()

        # Extrair habilidades e pesos enviados
        nomes_habilidades = request.form.getlist("habilidade_nome[]")
        pesos_habilidades = request.form.getlist("habilidade_peso[]")

        habilidades_pesos = []
        for nome, peso in zip(nomes_habilidades, pesos_habilidades):
            if nome.strip():
                habilidades_pesos.append({
                    "nome": nome.strip().lower(),
                    "peso": int(peso) if peso.isdigit() else 1
                })

        if not titulo:
            flash("O título da vaga é obrigatório.", "danger")
            return render_template("vagas/cadastrar.html", active_page="vagas")

        id_vaga = db_manager.cadastrar_vaga(
            id_empresa=id_empresa,
            id_gestor=id_gestor,
            titulo=titulo,
            departamento=departamento,
            localizacao=localizacao,
            descricao=descricao,
            habilidades_pesos=habilidades_pesos
        )

        db_manager.registrar_log_auditoria(
            id_empresa=id_empresa,
            id_gestor=id_gestor,
            acao="CADASTRAR_VAGA",
            detalhes=f"Vaga #{id_vaga} ({titulo}) criada com {len(habilidades_pesos)} habilidades ponderadas."
        )

        flash(f"Vaga '{titulo}' cadastrada com sucesso!", "success")
        return redirect(url_for("vagas.pipeline", id_vaga=id_vaga))

    return render_template(
        "vagas/cadastrar.html",
        active_page="vagas",
        recruiter_name=session.get("nome_gestor", "Recrutador Demo"),
        recruiter_role=session.get("cargo_gestor", "Sr. Talent Acquisition"),
        id_empresa=f"Empresa #{id_empresa}"
    )


@vagas_bp.route("/<int:id_vaga>/pipeline")
@login_required
def pipeline(id_vaga: int):
    """Visão Kanban / Pipeline de candidatos aplicados à vaga com seus respectivos scores."""
    id_empresa = session.get("id_empresa", 1)
    
    # Buscar detalhes da vaga
    vagas = db_manager.listar_vagas(
        id_empresa, somente_seed=current_app.config["DEMO_MODE"]
    )
    vaga_atual = next((v for v in vagas if v["ID_VAGA"] == id_vaga), None)
    if not vaga_atual and vagas:
        vaga_atual = vagas[0]

    # Obter candidatos aplicados e agrupá-los por coluna Kanban
    candidatos = db_manager.listar_candidatos_vaga(
        id_vaga, id_empresa, somente_seed=current_app.config["DEMO_MODE"]
    )

    kanban = {
        "NOVO": [],
        "EM_ANALISE": [],
        "ENTREVISTA": [],
        "APROVADO": [],
        "REJEITADO": []
    }

    for c in candidatos:
        status = c.get("STATUS_PROCESSO", "NOVO")
        if status in kanban:
            kanban[status].append(c)
        else:
            kanban["NOVO"].append(c)

    return render_template(
        "vagas/pipeline.html",
        active_page="vagas",
        vaga=vaga_atual,
        kanban=kanban,
        total_candidatos=len(candidatos),
        recruiter_name=session.get("nome_gestor", "Recrutador Demo"),
        recruiter_role=session.get("cargo_gestor", "Sr. Talent Acquisition"),
        id_empresa=f"Empresa #{id_empresa}"
    )
