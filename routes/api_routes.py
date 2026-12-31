"""
============================================================================
CK ATS V2 - API REST ASSÍNCRONA (Fetch API)
Endpoints JSON para Kanban, Lazy Loading de IA e Telemetria
============================================================================
"""

import os
from flask import Blueprint, current_app, request, jsonify, session
from werkzeug.utils import secure_filename
from database.database import db_manager
from routes.auth_routes import login_required
from engine.pipeline import PipelineOrquestrador

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/upload-cv", methods=["POST"])
@api_bp.route("/vagas/<int:id_vaga>/upload", methods=["POST"])
@login_required
def upload_curriculo(id_vaga: int | None = None):
    """
    Recebe um ou múltiplos arquivos de currículo (PDF/DOCX/PNG),
    executa o Pipeline de 4 Camadas e persiste o candidato na vaga.
    """
    if current_app.config["DEMO_MODE"] or current_app.config["IS_VERCEL"]:
        return jsonify({
            "sucesso": False,
            "mensagem": (
                "O modo público de demonstração não recebe nem armazena currículos. "
                "Explore os perfis fictícios já incluídos no pipeline."
            ),
        }), 403

    id_empresa = session.get("id_empresa", 1)
    id_gestor = session.get("id_gestor", 1)

    if id_vaga is None:
        id_vaga = int(request.form.get("id_vaga") or 1)

    orquestrador = PipelineOrquestrador(
        gemini_api_key=current_app.config["GEMINI_API_KEY"]
    )

    # Obter informações da vaga para calibrar a IA
    vagas = db_manager.listar_vagas(id_empresa)
    vaga_atual = next((v for v in vagas if v.get("ID_VAGA") == id_vaga), None)
    titulo_vaga = vaga_atual.get("TITULO", "Desenvolvedor de Software") if vaga_atual else "Desenvolvedor"

    # Coletar arquivos do request
    arquivos = request.files.getlist("curriculo") or request.files.getlist("curriculos") or request.files.getlist("files[]")
    if not arquivos and "file" in request.files:
        arquivos = [request.files["file"]]

    if not arquivos or all(f.filename == "" for f in arquivos):
        return jsonify({"sucesso": False, "mensagem": "Nenhum arquivo enviado para processamento."}), 400

    processados = []
    erros = []
    upload_folder = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_folder, exist_ok=True)

    for arq in arquivos:
        if not arq or not arq.filename:
            continue

        nome_seguro = secure_filename(arq.filename)
        caminho_salvo = os.path.join(upload_folder, nome_seguro)

        try:
            arq.save(caminho_salvo)

            # Executa o Pipeline de 4 Camadas
            resultado_pipeline = orquestrador.processar_curriculo(
                caminho_arquivo=caminho_salvo,
                titulo_vaga=str(titulo_vaga),
                id_vaga=id_vaga,
                id_empresa=id_empresa
            )

            # Salva no Banco de Dados (ou Mock persistente)
            salvo = db_manager.salvar_candidato_pipeline(
                id_empresa=id_empresa,
                id_vaga=id_vaga,
                dados_pipeline=resultado_pipeline
            )

            # Auditoria
            db_manager.registrar_log_auditoria(
                id_empresa=id_empresa,
                id_gestor=id_gestor,
                acao="TRIAGEM_CURRICULO_IA",
                detalhes=f"Currículo {nome_seguro} triado para Vaga #{id_vaga}. Score: {resultado_pipeline.get('score', {}).get('score_final')}%"
            )

            analise_ia = resultado_pipeline.get("analise_ia")
            processados.append({
                "arquivo": nome_seguro,
                "candidato": resultado_pipeline.get("candidato", {}).get("nome"),
                "score": resultado_pipeline.get("score", {}).get("score_final"),
                "status": resultado_pipeline.get("score", {}).get("status_ats"),
                "tempo_s": resultado_pipeline.get("tempo_processamento_s"),
                "resumo_ia": analise_ia.get("resumo") if isinstance(analise_ia, dict) else "Processado.",
                "ia_simulada": bool(
                    isinstance(analise_ia, dict) and analise_ia.get("simulado")
                ),
                "ia_modo": analise_ia.get("modo") if isinstance(analise_ia, dict) else None,
            })

        except Exception as e:
            erros.append({"arquivo": nome_seguro, "erro": str(e)})

    return jsonify({
        "sucesso": len(processados) > 0,
        "processados": processados,
        "erros": erros,
        "total": len(processados),
        "ia_indisponivel": any(item["ia_simulada"] for item in processados),
    })


@api_bp.route("/pipeline/mover-status", methods=["POST"])
@login_required
def mover_status():
    """Atualiza a etapa de um candidato no Kanban em tempo real via Fetch API."""
    if current_app.config["DEMO_MODE"]:
        return jsonify({"sucesso": False, "mensagem": (
            "Esta demonstração é somente para leitura. "
            "A mudança de etapa está desativada."
        )}), 403

    id_empresa = session.get("id_empresa", 1)
    id_gestor = session.get("id_gestor", 1)

    dados = request.get_json() or {}
    id_aplicacao = dados.get("id_aplicacao")
    novo_status = dados.get("novo_status")

    if not id_aplicacao or not novo_status:
        return jsonify({"sucesso": False, "mensagem": "Parâmetros inválidos."}), 400

    sucesso = db_manager.atualizar_status_candidato_vaga(
        id_aplicacao=int(id_aplicacao),
        novo_status=novo_status,
        id_empresa=id_empresa
    )

    if sucesso:
        db_manager.registrar_log_auditoria(
            id_empresa=id_empresa,
            id_gestor=id_gestor,
            acao="MOVER_ETAPA_KANBAN",
            detalhes=f"Aplicação #{id_aplicacao} movida para {novo_status}."
        )
        return jsonify({"sucesso": True, "novo_status": novo_status})

    return jsonify({"sucesso": False, "mensagem": "Erro ao atualizar status."}), 500


@api_bp.route("/vagas/<int:id_vaga>/podium", methods=["GET"])
@login_required
def obter_podium(id_vaga: int):
    """Retorna os top matches de uma vaga para atualização dinâmica do Cockpit."""
    id_empresa = session.get("id_empresa", 1)
    candidatos = db_manager.listar_candidatos_vaga(
        id_vaga,
        id_empresa,
        somente_seed=current_app.config["DEMO_MODE"],
    )
    
    # Ordenar por score e pegar top 5
    top_5 = sorted(candidatos, key=lambda x: x.get("SCORE_TOTAL", 0), reverse=True)[:5]
    return jsonify({"sucesso": True, "podium": top_5})
