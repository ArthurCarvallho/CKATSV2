import logging
import smtplib
from email.message import EmailMessage
from typing import Any

from database.database import db_manager


logger = logging.getLogger(__name__)

DEMO_READ_ONLY_MESSAGE = (
    "Esta demonstração é somente para leitura. Alterações não estão disponíveis."
)


def record_and_notify(config: dict[str, Any]) -> None:
    if db_manager.backend != "postgres":
        logger.warning(
            "A contagem diária de acesso à demonstração requer Supabase Postgres."
        )
        return

    daily_count = db_manager.registrar_acesso_demo()
    if not daily_count:
        return

    required_settings = (
        "DEMO_ACCESS_NOTIFY_EMAIL",
        "SMTP_HOST",
        "SMTP_FROM",
    )
    if not all(config.get(setting) for setting in required_settings):
        logger.warning(
            "Notificação diária não enviada: configure destinatário SMTP por ambiente."
        )
        return

    claimed_count = db_manager.reivindicar_notificacao_acesso_demo()
    if claimed_count is None:
        return

    message = EmailMessage()
    message["Subject"] = "Acessos diários à demonstração CK ATS"
    message["From"] = config["SMTP_FROM"]
    message["To"] = config["DEMO_ACCESS_NOTIFY_EMAIL"]
    message.set_content(
        f"A demonstração recebeu {claimed_count} requisições hoje. "
        "Nenhum endereço IP ou dado pessoal de visitante foi armazenado."
    )

    with smtplib.SMTP(config["SMTP_HOST"], config["SMTP_PORT"], timeout=10) as smtp:
        smtp.starttls()
        username = config.get("SMTP_USERNAME")
        password = config.get("SMTP_PASSWORD")
        if username and password:
            smtp.login(username, password)
        smtp.send_message(message)
