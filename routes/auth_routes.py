"""
============================================================================
CK ATS V2 - AUTENTICAÇÃO E SEGURANÇA B2B (Multi-Tenant)
Verificação Real de Credenciais, Hash de Senha e Trilha de Auditoria
============================================================================
"""

from functools import wraps
from flask import Blueprint, current_app, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import check_password_hash
from database.database import db_manager

auth_bp = Blueprint("auth", __name__)


def login_required(f):
    """
    Decorator que protege rotas contra acesso não autenticado.
    Redireciona para /login ou retorna 401 JSON se for uma rota de API.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "id_gestor" not in session:
            if request.path.startswith("/api/"):
                return jsonify({"sucesso": False, "mensagem": "Sessão não autenticada."}), 401
            flash("Sessão expirada ou não autenticada. Faça login novamente.", "danger")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated_function


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Tela de login empresarial com verificação real de credenciais."""
    # Se já está logado, redireciona direto
    if "id_gestor" in session:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        if current_app.config["DEMO_MODE"] and request.form.get("demo_access") == "1":
            session.clear()
            session["id_empresa"] = 1
            session["id_gestor"] = 1
            session["nome_gestor"] = "Recrutador Demo"
            session["cargo_gestor"] = "Demonstração"
            session["email_gestor"] = "demo@example.invalid"
            return redirect(url_for("dashboard.index"))

        if current_app.config["DEMO_MODE"]:
            return render_template("login.html")

        email = request.form.get("email", "").strip()
        senha = request.form.get("senha", "").strip()
        id_empresa = request.form.get("id_empresa", "1")

        if not email or not senha:
            flash("Por favor, preencha o e-mail corporativo e a senha.", "danger")
            return render_template("login.html")

        id_empresa_int = int(id_empresa) if id_empresa.isdigit() else 1

        # Consultar credenciais reais no banco de dados
        gestor = db_manager.autenticar_gestor(id_empresa_int, email)

        valido = False
        password_hash = str(gestor.get("SENHA", "")) if gestor else ""
        if gestor and password_hash.count("$") >= 2:
            valido = check_password_hash(password_hash, senha)

        if gestor and valido:
            # Credenciais válidas — criar sessão segura
            session["id_empresa"] = id_empresa_int
            session["id_gestor"] = gestor["ID_GESTOR"]
            session["nome_gestor"] = gestor["NOME"]
            session["cargo_gestor"] = gestor.get("CARGO", "Recrutador(a)")
            session["email_gestor"] = gestor["EMAIL"]

            db_manager.registrar_log_auditoria(
                id_empresa=id_empresa_int,
                id_gestor=int(gestor["ID_GESTOR"]),
                acao="LOGIN_SUCESSO",
                detalhes=f"Gestor {email} autenticado com sucesso.",
                ip=request.remote_addr
            )

            flash(f"Bem-vindo(a), {gestor['NOME']}!", "success")
            return redirect(url_for("dashboard.index"))
        else:
            # Credenciais inválidas — registrar tentativa suspeita
            db_manager.registrar_log_auditoria(
                id_empresa=id_empresa_int,
                id_gestor=0,
                acao="LOGIN_FALHA",
                detalhes=f"Tentativa de login com e-mail: {email}. Credenciais rejeitadas.",
                ip=request.remote_addr
            )
            flash("E-mail ou senha incorretos. Verifique suas credenciais.", "danger")
            return render_template("login.html")

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    """Encerra a sessão do usuário de RH de forma segura."""
    if "id_empresa" in session:
        db_manager.registrar_log_auditoria(
            id_empresa=session.get("id_empresa", 1),
            id_gestor=int(session.get("id_gestor") or 0),
            acao="LOGOUT",
            detalhes=f"Sessão de {session.get('nome_gestor', 'Desconhecido')} encerrada.",
            ip=request.remote_addr
        )
    session.clear()
    flash("Sessão encerrada com sucesso.", "info")
    return redirect(url_for("auth.login"))
