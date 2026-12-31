import json
import os
import re
import tempfile
import unittest
from unittest.mock import patch

from app import create_app
from config import Config
from database.database import DatabaseManager, _compat_dict_row, db_manager
from demo_access import record_and_notify
from engine.camadazero import CamadaZero
from engine.camadadois import CamadaDois, has_configured_gemini_key


class PublicDemoTests(unittest.TestCase):
    def test_seed_is_synthetic_and_idempotent(self):
        manager = DatabaseManager()
        manager.backend = "memory"
        manager._mock_vagas_storage = []
        manager._mock_vagas_skills = {}
        manager._mock_candidatos_storage = []
        manager._mock_aplicacoes_storage = []

        manager._carregar_seed_memoria()
        manager._carregar_seed_memoria()

        self.assertEqual(len(manager._mock_vagas_storage), 2)
        self.assertEqual(len(manager._mock_candidatos_storage), 3)
        self.assertEqual(len(manager._mock_aplicacoes_storage), 3)
        self.assertTrue(all(c["EMAIL"].endswith("@example.invalid")
                            for c in manager._mock_candidatos_storage))
        self.assertTrue(all(c["TELEFONE"] == "-"
                            for c in manager._mock_candidatos_storage))
        self.assertTrue(all(c["is_demo_seed"]
                            for c in manager._mock_candidatos_storage))

    @patch.dict(os.environ, {"GEMINI_API_KEY": ""})
    @patch("engine.camadadois.genai.Client")
    def test_no_api_key_returns_deterministic_fiction_without_network(self, client):
        model = CamadaDois()
        first = model.avaliar_experiencia(
            "Texto que não deve ser analisado.", [{"nome": "python"}], "Vaga"
        )
        second = model.avaliar_experiencia(
            "Outro conteúdo.", [{"nome": "python"}], "Outra vaga"
        )

        self.assertEqual(first, second)
        self.assertTrue(first["simulado"])
        self.assertEqual(first["habilidades"][0]["proficiencia"], 4)
        client.assert_not_called()

    def test_nonempty_gemini_key_is_recognized_without_exposing_it(self):
        configured_key = "AIza-fake-test-key-not-a-secret"
        self.assertTrue(has_configured_gemini_key(configured_key))
        self.assertFalse(has_configured_gemini_key("  "))

        with patch("engine.camadadois.genai.Client") as client:
            model = CamadaDois(api_key=configured_key)

        self.assertIsNotNone(model.client)
        client.assert_called_once_with(api_key=configured_key)

    @patch("engine.camadadois.genai.Client")
    def test_gemini_call_failure_is_marked_as_simulated(self, client_factory):
        client = client_factory.return_value
        client.models.generate_content.side_effect = RuntimeError("request failed")
        model = CamadaDois(api_key="configured-test-key")

        result = model.avaliar_experiencia(
            "Experiência fictícia com Python.", [{"nome": "python"}], "Vaga"
        )

        self.assertTrue(result["simulado"])
        self.assertEqual(result["modo"], "fallback heurístico")

    def test_demo_queries_use_only_seeded_rows(self):
        manager = DatabaseManager()
        manager.backend = "memory"
        manager._mock_vagas_storage = []
        manager._mock_vagas_skills = {}
        manager._mock_candidatos_storage = []
        manager._mock_aplicacoes_storage = []
        manager._carregar_seed_memoria()

        manager._mock_vagas_storage.append({
            "ID_VAGA": 99, "ID_EMPRESA": 1, "TITULO": "Não fictícia",
            "is_demo_seed": False,
        })
        manager._mock_candidatos_storage.append({
            "ID_CANDIDATO": 999, "ID_EMPRESA": 1, "NOME": "Não fictício",
            "EMAIL": "private@example.invalid", "is_demo_seed": False,
        })
        manager._mock_aplicacoes_storage.append({
            "ID_APLICACAO": 99, "ID_CANDIDATO": 999, "ID_VAGA": 1,
            "SCORE_TOTAL": 1, "STATUS_PROCESSO": "APROVADO",
            "is_demo_seed": False,
        })

        metrics = manager.obter_metricas_dashboard(1, somente_seed=True)
        self.assertEqual(metrics, {
            "candidaturas": 3,
            "perfis": 3,
            "vagas": 2,
            "em_entrevista_ou_aprovados": 1,
        })
        self.assertEqual(len(manager.listar_vagas(1, somente_seed=True)), 2)
        self.assertEqual(
            len(manager.listar_candidatos_vaga(1, 1, somente_seed=True)), 2
        )
        self.assertEqual(
            len(manager.listar_banco_talentos(1, somente_seed=True)), 3
        )

    def test_demo_scrubs_old_ips_and_does_not_add_audit_rows(self):
        manager = DatabaseManager()
        manager.backend = "memory"
        manager._mock_audit_logs = [
            {"ID_LOG": 1, "ID_EMPRESA": 1, "IP_ORIGEM": "old visitor value"},
            {"ID_LOG": 2, "ID_EMPRESA": 2, "IP_ORIGEM": "other tenant value"},
        ]
        manager.limpar_ips_auditoria_demo(1)

        self.assertNotIn("IP_ORIGEM", manager._mock_audit_logs[0])
        self.assertIn("IP_ORIGEM", manager._mock_audit_logs[1])

        app = create_app()
        app.config.update(TESTING=True, DEMO_MODE=True)
        with app.app_context():
            manager.registrar_log_auditoria(1, 1, "VISITA", "Demonstração")

        self.assertEqual(len(manager._mock_audit_logs), 2)

    def test_public_demo_login_reaches_seeded_dashboard_and_blocks_uploads(self):
        app = create_app()
        app.config.update(
            TESTING=True,
            DEMO_MODE=True,
            GEMINI_API_KEY="configured-test-key",
        )
        client = app.test_client()

        response = client.post("/login", data={"demo_access": "1"})
        self.assertEqual(response.status_code, 302)

        dashboard = client.get("/dashboard")
        self.assertEqual(dashboard.status_code, 200)
        self.assertIn("Demonstração somente para leitura", dashboard.get_data(as_text=True))
        self.assertNotIn("A chave da IA não está configurada", dashboard.get_data(as_text=True))
        dashboard_html = dashboard.get_data(as_text=True)
        self.assertIn(">3</div>", dashboard_html)
        self.assertIn(">2</div>", dashboard_html)
        self.assertNotIn("global-search", dashboard_html)
        self.assertNotIn("roiChart", dashboard_html)
        self.assertNotIn("84% dos candidatos", dashboard_html)
        self.assertIn("Resumo registrado", dashboard_html)
        podium_json = re.search(
            r'<script id="podium-data" type="application/json">(.*?)</script>',
            dashboard_html,
        )
        self.assertIsNotNone(podium_json)
        podium = json.loads(podium_json.group(1))
        self.assertEqual(
            [candidate["name"] for candidate in podium["1"]],
            ["Alex Exemplo", "Bia Demonstração"],
        )
        self.assertEqual(
            [candidate["score"] for candidate in podium["1"]],
            [92.0, 84.0],
        )
        self.assertNotIn("Perfil fictício A", dashboard_html)
        for path in (
            "/vagas/",
            "/vagas/1/pipeline",
            "/talentos/",
            "/relatorios/",
            "/configuracoes/",
        ):
            with self.subTest(path=path):
                self.assertEqual(client.get(path).status_code, 200)

        upload = client.post("/api/upload-cv")
        self.assertEqual(upload.status_code, 403)
        self.assertIn("não recebe nem armazena", upload.get_json()["mensagem"])

    def test_anonymous_demo_access_and_public_csv_are_safe(self):
        app = create_app()
        app.config.update(TESTING=True, DEMO_MODE=True)
        client = app.test_client()

        self.assertEqual(client.get("/dashboard").status_code, 302)
        login = client.get("/login")
        self.assertIn("Entrar na demonstração", login.get_data(as_text=True))
        client.post("/login", data={"demo_access": "1"})

        settings = client.get("/configuracoes/").get_data(as_text=True)
        self.assertNotIn("IP_ORIGEM", settings)
        self.assertNotIn("Origem do acesso", settings)
        self.assertNotIn('name="idioma"', settings)
        self.assertIn("somente para leitura", settings.casefold())

        report = client.get("/relatorios/auditoria/csv")
        report_text = report.get_data(as_text=True)
        self.assertEqual(report.status_code, 200)
        self.assertNotIn("IP", report_text)
        self.assertEqual(
            report_text.strip().splitlines()[-1].lstrip("\ufeff"),
            "ID;Gestor;Ação;Detalhes;Data/Hora",
        )

        candidate_csv = client.get("/relatorios/vaga/1/csv")
        candidate_csv_text = candidate_csv.get_data(as_text=True).lstrip("\ufeff")
        self.assertEqual(candidate_csv.status_code, 200)
        self.assertIn("Alex Exemplo", candidate_csv_text)
        self.assertNotIn("private@example.invalid", candidate_csv_text)

    def test_demo_write_routes_are_blocked_without_changing_seed(self):
        app = create_app()
        app.config.update(TESTING=True, DEMO_MODE=True)
        client = app.test_client()
        client.post("/login", data={"demo_access": "1"})
        before = db_manager.obter_metricas_dashboard(1, somente_seed=True)

        with patch.object(db_manager, "cadastrar_vaga") as create_job:
            response = client.post(
                "/vagas/cadastrar", data={"titulo": "Vaga de teste"}
            )
        self.assertEqual(response.status_code, 302)
        create_job.assert_not_called()

        with patch.object(db_manager, "atualizar_status_candidato_vaga") as move:
            response = client.post(
                "/api/pipeline/mover-status",
                json={"id_aplicacao": 1, "novo_status": "REJEITADO"},
            )
        self.assertEqual(response.status_code, 403)
        self.assertIn("somente para leitura", response.get_json()["mensagem"])
        move.assert_not_called()

        response = client.post(
            "/configuracoes/", data={"idioma": "en-US"}, follow_redirects=True
        )
        self.assertIn("somente para leitura", response.get_data(as_text=True))
        with client.session_transaction() as browser_session:
            self.assertNotIn("idioma", browser_session)

        self.assertEqual(
            db_manager.obter_metricas_dashboard(1, somente_seed=True), before
        )

    def test_dashboard_shows_empty_podium_when_job_has_no_applications(self):
        app = create_app()
        app.config.update(TESTING=True, DEMO_MODE=True)
        client = app.test_client()
        client.post("/login", data={"demo_access": "1"})

        with (
            patch.object(
                db_manager,
                "listar_vagas",
                return_value=[{
                    "ID_VAGA": 99,
                    "TITULO": "Vaga sem aplicações",
                    "DEPARTAMENTO": "Demonstração",
                    "LOCALIZACAO": "Remoto",
                    "TOTAL_CANDIDATOS": 0,
                    "STATUS": "ATIVA",
                }],
            ),
            patch.object(db_manager, "listar_candidatos_vaga", return_value=[]),
        ):
            response = client.get("/dashboard")

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "Ainda não há candidatos aplicados a esta vaga.",
            response.get_data(as_text=True),
        )

    def test_dashboard_shows_empty_podium_when_there_are_no_jobs(self):
        app = create_app()
        app.config.update(TESTING=True, DEMO_MODE=True)
        client = app.test_client()
        client.post("/login", data={"demo_access": "1"})

        with patch.object(db_manager, "listar_vagas", return_value=[]):
            response = client.get("/dashboard")

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "Cadastre uma vaga para visualizar o pódio.",
            response.get_data(as_text=True),
        )

    def test_vercel_mode_requires_deployment_settings(self):
        class MissingVercelSettings(Config):
            IS_VERCEL = True
            SECRET_KEY = ""
            SUPABASE_DB_URL = ""

        with self.assertRaisesRegex(RuntimeError, "SECRET_KEY"):
            create_app(MissingVercelSettings)

        class MissingSupabaseSettings(Config):
            IS_VERCEL = True
            SECRET_KEY = "test-only-secret"
            SUPABASE_DB_URL = ""

        with self.assertRaisesRegex(RuntimeError, "SUPABASE_DB_URL"):
            create_app(MissingSupabaseSettings)

    def test_vercel_mode_keeps_demo_routes_available_and_blocks_uploads(self):
        class VercelTestConfig(Config):
            IS_VERCEL = True
            SECRET_KEY = "test-only-secret"
            SUPABASE_DB_URL = "postgresql://example.invalid/ckats"
            DEMO_MODE = False
            TESTING = True

        with patch.object(db_manager, "backend", "memory"):
            app = create_app(VercelTestConfig)
            client = app.test_client()
            client.post("/login", data={"demo_access": "1"})

            for path in (
                "/dashboard",
                "/vagas/",
                "/talentos/",
                "/relatorios/",
                "/static/js/dashboard.js",
            ):
                with self.subTest(path=path):
                    response = client.get(path)
                    try:
                        self.assertEqual(response.status_code, 200)
                    finally:
                        response.close()

            with patch("routes.api_routes.os.makedirs") as make_directory:
                upload = client.post("/api/upload-cv")

        self.assertEqual(upload.status_code, 403)
        make_directory.assert_not_called()
        self.assertIn(
            "Alex Exemplo",
            client.get("/dashboard").get_data(as_text=True),
        )

    def test_missing_tesseract_returns_a_clear_ocr_fallback(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            image_path = os.path.join(temp_dir, "synthetic.png")
            with open(image_path, "wb") as image_file:
                image_file.write(b"synthetic test file")

            with patch("engine.camadazero.OCR_IMAGEM_DISPONIVEL", False):
                with self.assertRaisesRegex(ValueError, "tesseract não encontrado"):
                    CamadaZero().processar_arquivo(image_path)

    @patch("demo_access.smtplib.SMTP")
    def test_access_notice_is_sent_at_most_once(self, smtp):
        config = {
            "DEMO_ACCESS_NOTIFY_EMAIL": "owner@example.invalid",
            "SMTP_HOST": "smtp.example.invalid",
            "SMTP_PORT": 587,
            "SMTP_FROM": "noreply@example.invalid",
            "SMTP_USERNAME": "demo-user",
            "SMTP_PASSWORD": "demo-password",
        }

        with (
            patch.object(db_manager, "backend", "postgres"),
            patch.object(db_manager, "registrar_acesso_demo", return_value=7) as count,
            patch.object(
                db_manager,
                "reivindicar_notificacao_acesso_demo",
                side_effect=[7, None],
            ) as claim,
        ):
            record_and_notify(config)
            record_and_notify(config)

        self.assertEqual(count.call_count, 2)
        self.assertEqual(claim.call_count, 2)
        self.assertEqual(smtp.call_count, 1)

    def test_postgres_dict_rows_keep_existing_case_and_index_access(self):
        class FakeColumn:
            def __init__(self, name):
                self.name = name

        class FakeCursor:
            description = [FakeColumn("id_vaga"), FakeColumn("titulo")]

        row_factory = _compat_dict_row(FakeCursor())
        row = row_factory((4, "Vaga fictícia"))

        self.assertEqual(row["ID_VAGA"], 4)
        self.assertEqual(row[0], 4)
        self.assertEqual(row["TITULO"], "Vaga fictícia")


if __name__ == "__main__":
    unittest.main()
