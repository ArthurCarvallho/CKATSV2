"""
============================================================================
CK ATS V2 - RELATÓRIOS EXPORTÁVEIS (Excel + CSV)
Geração de relatórios corporativos por Vaga, Pipeline e Banco de Talentos
Autor: Arthur Carvalho / CakaLabs
============================================================================
"""

from __future__ import annotations

import io
import csv
from datetime import datetime
from flask import Blueprint, current_app, send_file, session, jsonify, render_template
from database.database import db_manager
from routes.auth_routes import login_required

relatorios_bp = Blueprint("relatorios", __name__, url_prefix="/relatorios")


@relatorios_bp.route("/")
@login_required
def index():
    """Painel de relatórios disponíveis para exportação."""
    id_empresa = session.get("id_empresa", 1)
    vagas = db_manager.listar_vagas(
        id_empresa, somente_seed=current_app.config["DEMO_MODE"]
    )

    return render_template(
        "relatorios/index.html",
        active_page="relatorios",
        vagas=vagas,
        recruiter_name=session.get("nome_gestor", "Recrutador Demo"),
        recruiter_role=session.get("cargo_gestor", "Sr. Talent Acquisition"),
        id_empresa=f"Empresa #{id_empresa}"
    )


@relatorios_bp.route("/vaga/<int:id_vaga>/excel")
@login_required
def exportar_vaga_excel(id_vaga: int):
    """
    Exporta o relatório completo de triagem de uma vaga em formato Excel (.xlsx).
    Inclui: candidatos, scores, status, resumo IA e dados de contato.
    """
    id_empresa = session.get("id_empresa", 1)

    # Dados
    vagas = db_manager.listar_vagas(
        id_empresa, somente_seed=current_app.config["DEMO_MODE"]
    )
    vaga = next((v for v in vagas if v.get("ID_VAGA") == id_vaga), None)
    titulo_vaga: str = str(vaga.get("TITULO", "Vaga")) if vaga else "Vaga"
    candidatos = db_manager.listar_candidatos_vaga(
        id_vaga, id_empresa, somente_seed=current_app.config["DEMO_MODE"]
    )

    try:
        from openpyxl import Workbook  # type: ignore[import-untyped]
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side  # type: ignore[import-untyped]
    except ImportError:
        return jsonify({"sucesso": False, "mensagem": "Biblioteca openpyxl não instalada. Execute: pip install openpyxl"}), 500

    wb = Workbook()

    # ── Sheet 1: Ranking de Candidatos ──
    ws = wb.active
    assert ws is not None, "Workbook deve ter uma sheet ativa"
    ws.title = "Ranking de Candidatos"

    # Estilização do cabeçalho
    header_font = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="1A1A2E", end_color="1A1A2E", fill_type="solid")
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin_border = Border(
        left=Side(style="thin", color="CCCCCC"),
        right=Side(style="thin", color="CCCCCC"),
        top=Side(style="thin", color="CCCCCC"),
        bottom=Side(style="thin", color="CCCCCC")
    )

    # Título do relatório
    ws.merge_cells("A1:G1")
    title_cell = ws["A1"]
    title_cell.value = f"CK ATS V2 — Relatório de Triagem: {titulo_vaga}"
    title_cell.font = Font(name="Calibri", bold=True, size=14, color="1A1A2E")
    title_cell.alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("A2:G2")
    subtitle_cell = ws["A2"]
    subtitle_cell.value = f"Exportado em {datetime.now().strftime('%d/%m/%Y às %H:%M')} | Gerado por {session.get('nome_gestor', 'Sistema')}"
    subtitle_cell.font = Font(name="Calibri", size=10, italic=True, color="666666")
    subtitle_cell.alignment = Alignment(horizontal="center")

    # Cabeçalho da tabela
    colunas = ["#", "Candidato", "E-mail", "Telefone", "Score (%)", "Status ATS", "Resumo IA"]
    for col_idx, col_name in enumerate(colunas, 1):
        cell = ws.cell(row=4, column=col_idx, value=col_name)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_align
        cell.border = thin_border

    # Cores por status
    status_colors: dict[str, str] = {
        "APROVADO": "27AE60",
        "ENTREVISTA": "F39C12",
        "EM_ANALISE": "3498DB",
        "NOVO": "95A5A6",
        "REJEITADO": "E74C3C"
    }

    # Dados dos candidatos
    for i, c in enumerate(candidatos, 1):
        row = i + 4
        status: str = str(c.get("STATUS_PROCESSO", "NOVO"))
        score: float = float(c.get("SCORE_TOTAL", 0))

        ws.cell(row=row, column=1, value=i).border = thin_border
        ws.cell(row=row, column=2, value=c.get("NOME", "-")).border = thin_border
        ws.cell(row=row, column=3, value=c.get("EMAIL", "-")).border = thin_border
        ws.cell(row=row, column=4, value=c.get("TELEFONE", "-")).border = thin_border

        score_cell = ws.cell(row=row, column=5, value=f"{score}%")
        score_cell.border = thin_border
        score_cell.alignment = Alignment(horizontal="center")
        if score >= 85:
            score_cell.font = Font(color="27AE60", bold=True)
        elif score >= 60:
            score_cell.font = Font(color="F39C12", bold=True)
        else:
            score_cell.font = Font(color="E74C3C", bold=True)

        status_cell = ws.cell(row=row, column=6, value=status)
        status_cell.border = thin_border
        status_cell.alignment = Alignment(horizontal="center")
        color = status_colors.get(status, "95A5A6")
        status_cell.fill = PatternFill(start_color=color, end_color=color, fill_type="solid")
        status_cell.font = Font(color="FFFFFF", bold=True)

        resumo_ia: str = str(c.get("RESUMO_IA", "-") or "-")
        ws.cell(row=row, column=7, value=resumo_ia[:200]).border = thin_border

    # Ajustar largura das colunas
    ws.column_dimensions["A"].width = 5
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 30
    ws.column_dimensions["D"].width = 18
    ws.column_dimensions["E"].width = 12
    ws.column_dimensions["F"].width = 16
    ws.column_dimensions["G"].width = 50

    # ── Sheet 2: Resumo Estatístico ──
    ws2 = wb.create_sheet("Resumo Estatístico")

    ws2.merge_cells("A1:B1")
    ws2["A1"].value = "Resumo Estatístico da Triagem"
    ws2["A1"].font = Font(name="Calibri", bold=True, size=13, color="1A1A2E")

    soma_scores: float = sum(float(c.get("SCORE_TOTAL", 0)) for c in candidatos)
    score_medio: float = soma_scores / max(len(candidatos), 1)

    metricas: list[tuple[str, str | int | float]] = [
        ("Vaga", titulo_vaga),
        ("Total de Candidatos", len(candidatos)),
        ("Score Médio", f"{score_medio:.1f}%"),
        ("Aprovados", len([c for c in candidatos if c.get("STATUS_PROCESSO") == "APROVADO"])),
        ("Em Entrevista", len([c for c in candidatos if c.get("STATUS_PROCESSO") == "ENTREVISTA"])),
        ("Em Análise", len([c for c in candidatos if c.get("STATUS_PROCESSO") == "EM_ANALISE"])),
        ("Novos", len([c for c in candidatos if c.get("STATUS_PROCESSO") == "NOVO"])),
        ("Rejeitados", len([c for c in candidatos if c.get("STATUS_PROCESSO") == "REJEITADO"])),
        ("Data de Exportação", datetime.now().strftime("%d/%m/%Y %H:%M")),
        ("Exportado por", str(session.get("nome_gestor", "Sistema"))),
    ]

    for i, (label, valor) in enumerate(metricas, 3):
        ws2.cell(row=i, column=1, value=label).font = Font(bold=True)
        ws2.cell(row=i, column=2, value=valor)

    ws2.column_dimensions["A"].width = 25
    ws2.column_dimensions["B"].width = 40

    # Gerar o arquivo em memória
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    nome_arquivo = f"CK_ATS_Relatorio_{titulo_vaga.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.xlsx"

    db_manager.registrar_log_auditoria(
        id_empresa=id_empresa,
        id_gestor=session.get("id_gestor", 1),
        acao="EXPORTAR_RELATORIO_EXCEL",
        detalhes=f"Relatório Excel da Vaga #{id_vaga} ({titulo_vaga}) exportado com {len(candidatos)} candidatos."
    )

    return send_file(
        output,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=nome_arquivo
    )


@relatorios_bp.route("/vaga/<int:id_vaga>/csv")
@login_required
def exportar_vaga_csv(id_vaga: int):
    """Exporta o ranking de candidatos de uma vaga em CSV."""
    id_empresa = session.get("id_empresa", 1)

    vagas = db_manager.listar_vagas(
        id_empresa, somente_seed=current_app.config["DEMO_MODE"]
    )
    vaga = next((v for v in vagas if v.get("ID_VAGA") == id_vaga), None)
    titulo_vaga: str = str(vaga.get("TITULO", "Vaga")) if vaga else "Vaga"
    candidatos = db_manager.listar_candidatos_vaga(
        id_vaga, id_empresa, somente_seed=current_app.config["DEMO_MODE"]
    )

    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")

    # Header
    writer.writerow(["#", "Candidato", "E-mail", "Telefone", "Cidade/Estado", "Score (%)", "Status ATS", "Resumo IA", "Data Aplicação"])

    for i, c in enumerate(candidatos, 1):
        resumo_ia: str = str(c.get("RESUMO_IA", "-") or "-")
        writer.writerow([
            i,
            c.get("NOME", "-"),
            c.get("EMAIL", "-"),
            c.get("TELEFONE", "-"),
            c.get("CIDADE_ESTADO", "-"),
            c.get("SCORE_TOTAL", 0),
            c.get("STATUS_PROCESSO", "NOVO"),
            resumo_ia[:200],
            c.get("DATA_APLICACAO", "-")
        ])

    bytes_output = io.BytesIO(output.getvalue().encode("utf-8-sig"))
    bytes_output.seek(0)

    nome_arquivo = f"CK_ATS_Ranking_{titulo_vaga.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.csv"

    db_manager.registrar_log_auditoria(
        id_empresa=id_empresa,
        id_gestor=session.get("id_gestor", 1),
        acao="EXPORTAR_RELATORIO_CSV",
        detalhes=f"Relatório CSV da Vaga #{id_vaga} ({titulo_vaga}) exportado."
    )

    return send_file(
        bytes_output,
        mimetype="text/csv",
        as_attachment=True,
        download_name=nome_arquivo
    )


@relatorios_bp.route("/talentos/excel")
@login_required
def exportar_talentos_excel():
    """Exporta o Banco de Talentos completo da empresa em Excel."""
    id_empresa = session.get("id_empresa", 1)
    candidatos = db_manager.listar_banco_talentos(
        id_empresa, somente_seed=current_app.config["DEMO_MODE"]
    )

    try:
        from openpyxl import Workbook  # type: ignore[import-untyped]
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side  # type: ignore[import-untyped]
    except ImportError:
        return jsonify({"sucesso": False, "mensagem": "Biblioteca openpyxl não instalada."}), 500

    wb = Workbook()
    ws = wb.active
    assert ws is not None, "Workbook deve ter uma sheet ativa"
    ws.title = "Banco de Talentos"

    # Estilização
    header_font = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="1A1A2E", end_color="1A1A2E", fill_type="solid")
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin_border = Border(
        left=Side(style="thin", color="CCCCCC"),
        right=Side(style="thin", color="CCCCCC"),
        top=Side(style="thin", color="CCCCCC"),
        bottom=Side(style="thin", color="CCCCCC")
    )

    # Título
    ws.merge_cells("A1:F1")
    ws["A1"].value = "CK ATS V2 — Banco de Talentos"
    ws["A1"].font = Font(name="Calibri", bold=True, size=14, color="1A1A2E")
    ws["A1"].alignment = Alignment(horizontal="center")

    ws.merge_cells("A2:F2")
    ws["A2"].value = f"Exportado em {datetime.now().strftime('%d/%m/%Y às %H:%M')}"
    ws["A2"].font = Font(name="Calibri", size=10, italic=True, color="666666")
    ws["A2"].alignment = Alignment(horizontal="center")

    # Cabeçalho
    colunas = ["#", "Nome", "E-mail", "Cargo Atual", "Cidade/Estado", "Score Médio"]
    for col_idx, col_name in enumerate(colunas, 1):
        cell = ws.cell(row=4, column=col_idx, value=col_name)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_align
        cell.border = thin_border

    # Dados
    for i, c in enumerate(candidatos, 1):
        row = i + 4
        ws.cell(row=row, column=1, value=i).border = thin_border
        ws.cell(row=row, column=2, value=c.get("NOME", "-")).border = thin_border
        ws.cell(row=row, column=3, value=c.get("EMAIL", "-")).border = thin_border
        ws.cell(row=row, column=4, value=c.get("CARGO_ATUAL", "-")).border = thin_border
        ws.cell(row=row, column=5, value=c.get("CIDADE_ESTADO", "-")).border = thin_border
        ws.cell(row=row, column=6, value=f"{c.get('SCORE_MEDIO', 0)}%").border = thin_border

    ws.column_dimensions["A"].width = 5
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 30
    ws.column_dimensions["D"].width = 25
    ws.column_dimensions["E"].width = 20
    ws.column_dimensions["F"].width = 15

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    nome_arquivo = f"CK_ATS_Banco_Talentos_{datetime.now().strftime('%Y%m%d')}.xlsx"

    db_manager.registrar_log_auditoria(
        id_empresa=id_empresa,
        id_gestor=session.get("id_gestor", 1),
        acao="EXPORTAR_BANCO_TALENTOS",
        detalhes=f"Banco de Talentos exportado com {len(candidatos)} candidatos."
    )

    return send_file(
        output,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=nome_arquivo
    )


@relatorios_bp.route("/auditoria/csv")
@login_required
def exportar_auditoria_csv():
    """Exporta os logs de auditoria em CSV para compliance."""
    id_empresa = session.get("id_empresa", 1)
    logs = (
        []
        if current_app.config["DEMO_MODE"]
        else db_manager.listar_logs_auditoria(id_empresa, limite=500)
    )

    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow(["ID", "Gestor", "Ação", "Detalhes", "Data/Hora"])

    for log in logs:
        writer.writerow([
            log.get("ID_LOG", "-"),
            log.get("NOME_GESTOR", "-"),
            log.get("ACAO", "-"),
            log.get("DETALHES", "-"),
            log.get("DATA_REGISTRO", "-")
        ])

    bytes_output = io.BytesIO(output.getvalue().encode("utf-8-sig"))
    bytes_output.seek(0)

    nome_arquivo = f"CK_ATS_Auditoria_{datetime.now().strftime('%Y%m%d')}.csv"

    return send_file(
        bytes_output,
        mimetype="text/csv",
        as_attachment=True,
        download_name=nome_arquivo
    )
