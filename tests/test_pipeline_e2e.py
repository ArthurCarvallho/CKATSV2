"""
============================================================================
CK ATS V2 - TESTES AUTOMATIZADOS E2E DO PIPELINE DE 4 CAMADAS
Validação de Sanitização, Extração, IA, Matemática e Persistência Multi-Tenant
============================================================================
"""

import os
import sys
import io
import tempfile
import unittest

# Garantir import do diretório raiz
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.camadazero import CamadaZero
from engine.camadaum import CamadaUm
from engine.camadadois import CamadaDois
from engine.camadatres import CamadaTres
from engine.pipeline import PipelineOrquestrador
from database.database import db_manager
from app import create_app


class TestPipelineE2E(unittest.TestCase):

    def setUp(self):
        self.app = create_app()
        self.app.config.update(TESTING=True, DEMO_MODE=False)
        self.client = self.app.test_client()

        # Cria currículo simulado temporário
        temp_dir = tempfile.TemporaryDirectory(prefix="ck-ats-tests-")
        self.addCleanup(temp_dir.cleanup)
        self.sample_cv_path = os.path.join(temp_dir.name, "sample_cv.txt")
        with open(self.sample_cv_path, "w", encoding="utf-8") as f:
            f.write("""
            Lucas Cavalcanti
            lucas.cavalcanti@cakalabs.com
            (11) 98765-4321
            São Paulo - SP
            linkedin.com/in/lucascavalcanti
            github.com/lucas-dev
            CNH B - Disponibilidade para viagens

            EXPERIÊNCIA PROFISSIONAL:
            Engenheiro de Software Sênior com 6 anos atuando em Python, FastAPI e arquitetura de microsserviços.
            Desenvolvimento de APIs de alta performance com MySQL e otimização de queries relacionais.
            Criação de pipelines CI/CD com Docker e Kubernetes na AWS.
            Implementação de interfaces modernas em React e TypeScript.
            """)

    def test_01_camada_zero_sanitizacao(self):
        """Camada 0 deve extrair texto e purgar termos proibidos (ex: CNH, disponibilidade)."""
        c0 = CamadaZero()
        texto_limpo = c0.processar_arquivo(self.sample_cv_path, ["cnh", "disponibilidade"])
        
        self.assertNotIn("cnh", texto_limpo.lower())
        self.assertNotIn("disponibilidade", texto_limpo.lower())
        self.assertIn("lucas", texto_limpo.lower())

    def test_02_camada_um_extracao(self):
        """Camada 1 deve extrair nome, email, telefone e links corretamente."""
        c0 = CamadaZero()
        texto_limpo = c0.processar_arquivo(self.sample_cv_path)
        
        c1 = CamadaUm()
        habilidades = ["python", "fastapi", "docker", "mysql", "react"]
        dados = c1.extrair_dados_frios(texto_limpo, habilidades)

        self.assertIsNotNone(dados["nome"])
        self.assertIn("Lucas", dados["nome"])
        self.assertEqual(dados["email"], "lucas.cavalcanti@cakalabs.com")
        self.assertEqual(dados["telefone"], "11987654321")
        self.assertIsNotNone(dados["linkedin"])
        self.assertIn("linkedin.com/in/lucascavalcanti", dados["linkedin"])

    def test_03_camada_tres_calculo_ponderado(self):
        """Camada 3 deve calcular rigorosamente a média ponderada (Score O(1))."""
        c3 = CamadaTres()
        habilidades_vaga = [
            {"nome": "python", "peso": 5},
            {"nome": "fastapi", "peso": 4},
            {"nome": "docker", "peso": 3}
        ]
        # Simula resposta da Camada 2 onde o candidato tem nota 5 em Python, 4 em FastAPI, 3 em Docker
        avaliacao_ia = {
            "resumo": "Excelente perfil backend.",
            "confianca_ia": 0.95,
            "habilidades_analisadas": [
                {"habilidade": "python", "proficiencia": 5, "evidencia": "6 anos de experiência"},
                {"habilidade": "fastapi", "proficiencia": 4, "evidencia": "Construção de APIs"},
                {"habilidade": "docker", "proficiencia": 3, "evidencia": "Pipelines CI/CD"}
            ]
        }

        # Pontos obtidos: (5*5 + 4*4 + 3*3) = 25 + 16 + 9 = 50
        # Pontos máximos: (5*5 + 4*5 + 3*5) = 25 + 20 + 15 = 60
        # Score esperado: (50 / 60) * 100 = 83.33%
        resultado = c3.calcular_score(avaliacao_ia, habilidades_vaga)

        self.assertEqual(resultado["score_final"], 83.33)
        self.assertEqual(resultado["status_ats"], "ENTREVISTA")
        self.assertEqual(resultado["pontuacao_absoluta"], 50)
        self.assertEqual(resultado["pontuacao_maxima_possivel"], 60)

    def test_04_pipeline_completo_e_persistencia(self):
        """PipelineOrquestrador deve integrar as 4 camadas e persistir no banco."""
        orquestrador = PipelineOrquestrador()
        resultado = orquestrador.processar_curriculo(
            caminho_arquivo=self.sample_cv_path,
            titulo_vaga="Sr. Full Stack Developer",
            id_vaga=1,
            id_empresa=1
        )

        self.assertIn("candidato", resultado)
        self.assertIn("score", resultado)
        self.assertGreaterEqual(resultado["score"]["score_final"], 0)
        self.assertLessEqual(resultado["score"]["score_final"], 100)

        # Persistência
        persistencia = db_manager.salvar_candidato_pipeline(
            id_empresa=1,
            id_vaga=1,
            dados_pipeline=resultado
        )
        self.assertTrue(persistencia["sucesso"])
        self.assertIn("id_candidato", persistencia)

    def test_05_endpoints_api_flask(self):
        """Testa endpoints HTTP da API REST (autenticação, pódio, mover status)."""
        # 1. Login
        with self.client.session_transaction() as sess:
            sess["id_gestor"] = 1
            sess["id_empresa"] = 1
            sess["nome_gestor"] = "Renata Silva"
            sess["cargo_gestor"] = "Sr. Talent Acquisition"

        # 2. Pódio
        res_podium = self.client.get("/api/vagas/1/podium")
        self.assertEqual(res_podium.status_code, 200)
        json_podium = res_podium.get_json()
        self.assertTrue(json_podium["sucesso"])
        self.assertGreater(len(json_podium["podium"]), 0)

        # 3. Mover Status Kanban
        res_mover = self.client.post("/api/pipeline/mover-status", json={
            "id_aplicacao": 1,
            "novo_status": "APROVADO"
        })
        self.assertEqual(res_mover.status_code, 200)
        self.assertTrue(res_mover.get_json()["sucesso"])


if __name__ == "__main__":
    unittest.main()
