"""
============================================================================
CK ATS V2 - ORQUESTRADOR DO PIPELINE DE 4 CAMADAS
Fluxo de Sanitização, Extração Heurística, Avaliação IA e Score Matemático
Autor: Arthur Carvalho / CakaLabs
============================================================================
"""

import time
from database.database import db_manager
from engine.camadazero import CamadaZero
from engine.camadaum import CamadaUm
from engine.camadadois import CamadaDois
from engine.camadatres import CamadaTres


class PipelineOrquestrador:
    """Orquestrador unificado das 4 camadas de inteligência do CK ATS V2."""

    def __init__(self, gemini_api_key: str | None = None):
        self.camada_zero = CamadaZero()
        self.camada_um = CamadaUm()
        self.camada_dois = CamadaDois(gemini_api_key)
        self.camada_tres = CamadaTres()

    def processar_curriculo(self, caminho_arquivo: str, titulo_vaga: str = "Desenvolvedor", id_vaga: int = 1, id_empresa: int = 1, termos_bloqueados: list | None = None):
        """
        Executa o pipeline completo de triagem de 4 camadas:
        1. Camada 0: Sanitização e I/O (remoção de termos proibidos e extração de texto)
        2. Camada 1: Extração Heurística fria via Regex (contato, links, experiência)
        3. Camada 2: Avaliação Dinâmica de Proficiência técnica (Gemini / Heurística)
        4. Camada 3: Execução Matemática do Score Ponderado O(1)
        """
        tempo_inicio = time.time()
        termos_bloqueados = termos_bloqueados or ["cnh", "disponibilidade", "sexo", "idade", "estado civil"]

        # 1. Obter habilidades e pesos estratégicos configurados para a vaga
        habilidades_vaga = db_manager.obter_habilidades_vaga(id_vaga, id_empresa)
        if not habilidades_vaga:
            habilidades_vaga = [
                {"nome": "python", "peso": 5},
                {"nome": "fastapi", "peso": 4},
                {"nome": "docker", "peso": 3},
                {"nome": "mysql", "peso": 3},
                {"nome": "react", "peso": 2}
            ]

        # 2. Camada 0: Sanitização & I/O
        texto_limpo = self.camada_zero.processar_arquivo(caminho_arquivo, termos_bloqueados)

        # 3. Camada 1: Heurística e Regex
        nomes_habilidades = [h.get("nome", "") if isinstance(h, dict) else str(h) for h in habilidades_vaga]
        dados_frios = self.camada_um.extrair_dados_frios(texto_limpo, nomes_habilidades)

        # 4. Camada 2: Avaliação de Proficiência por IA
        bloco_exp = dados_frios.get("bloco_experiencia") or texto_limpo[:2500]
        avaliacao_ia = self.camada_dois.avaliar_experiencia(
            bloco_experiencia=bloco_exp,
            habilidades_da_vaga=habilidades_vaga,
            titulo_da_vaga=titulo_vaga
        )

        # 5. Camada 3: Cálculo Matemático do Score Ponderado
        resultado_score = self.camada_tres.calcular_score(avaliacao_ia, habilidades_vaga)

        tempo_total = round(time.time() - tempo_inicio, 2)

        return {
            "candidato": {
                "nome": dados_frios.get("nome") or "Candidato Sem Nome",
                "email": dados_frios.get("email"),
                "telefone": dados_frios.get("telefone"),
                "cep": dados_frios.get("cep"),
                "cidade_estado": "Brasil",
                "cargo_atual": titulo_vaga,
                "linkedin": dados_frios.get("linkedin"),
                "portfolios_e_links": dados_frios.get("portfolios_e_links", []),
                "bloco_experiencia": bloco_exp,
                "habilidades_detectadas": dados_frios.get("habilidades_locais", [])
            },
            "analise_ia": avaliacao_ia,
            "score": resultado_score,
            "tempo_processamento_s": tempo_total
        }
