import os
import json
import re
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()


def has_configured_gemini_key(api_key: str) -> bool:
    return bool(api_key.strip())


class CamadaDois:
    def __init__(self, api_key: str | None = None):
        # 1. O Motor da IA é instanciado internamente
        api_key = (api_key if api_key is not None else os.getenv("GEMINI_API_KEY", "")).strip()
        self.modelo = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        
        self.client = None
        self.client_initialization_failed = False
        if has_configured_gemini_key(api_key):
            try:
                self.client = genai.Client(api_key=api_key)
            except Exception:
                print("[IA ALERTA] Não foi possível iniciar cliente Gemini.")
                self.client_initialization_failed = True
                self.client = None
        else:
            # Fallback para modo heurístico/dev se a chave for placeholder
            self.client = None

    def avaliar_experiencia(self, bloco_experiencia: str, habilidades_da_vaga: list, titulo_da_vaga: str):
        """
        Envia o bloco de experiência para o LLM.
        Retorna um dicionário estruturado (Explainable AI) avaliando a proficiência para cada habilidade.
        """
        if not bloco_experiencia:
            return {
                "habilidades": [],
                "resumo": "Nenhuma experiência encontrada pelo fatiador.",
                "confianca": 0,
                "simulado": self.client is None,
            }

        # Extrai nomes de habilidades em formato lista de strings
        habilidades_nomes = []
        for h in habilidades_da_vaga:
            if isinstance(h, dict):
                habilidades_nomes.append(h.get("nome", ""))
            else:
                habilidades_nomes.append(str(h))

        if self.client is None:
            if self.client_initialization_failed:
                return self._avaliar_experiencia_fallback(
                    bloco_experiencia, habilidades_nomes, titulo_da_vaga
                )
            return self._avaliar_experiencia_demo(habilidades_nomes)

        # Se o cliente Gemini estiver ativo, executa via LLM
        if self.client:
            prompt = f"""
Você é um recrutador sênior especializado em contratar profissionais para o cargo de: {titulo_da_vaga}.

Analise APENAS o bloco de experiência profissional abaixo:
========================
{bloco_experiencia}
========================

As habilidades exigidas pela vaga são: {", ".join(habilidades_nomes)}

Sua tarefa é identificar evidências práticas de utilização dessas tecnologias e atribuir nota de 1 a 5 para cada uma identificada.

Responda SOMENTE em JSON válido:
{{
    "habilidades": [
        {{
            "nome": "Python",
            "proficiencia": 4,
            "evidencia": "Desenvolvimento de APIs Flask.",
            "confianca": 92
        }}
    ],
    "resumo": "Resumo em até duas frases focadas em resultados.",
    "confianca": 92
}}
"""
            try:
                resposta = self.client.models.generate_content(
                    model=self.modelo,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.1
                    )
                )
                if resposta.text:
                    resultado = json.loads(resposta.text)
                    resultado["simulado"] = False
                    return resultado
            except Exception:
                print("[IA AVISO] Falha na chamada Gemini API. Aplicando fallback heurístico.")

        # Fallback inteligente (Heurístico / Offline Dev)
        return self._avaliar_experiencia_fallback(bloco_experiencia, habilidades_nomes, titulo_da_vaga)

    def _avaliar_experiencia_demo(self, habilidades_nomes: list):
        """Retorna avaliação sintética fixa, sem analisar o documento ou chamar serviços."""
        notas = (4, 3, 5)
        habilidades = [
            {
                "nome": habilidade.capitalize(),
                "proficiencia": notas[index % len(notas)],
                "evidencia": "Evidência fictícia criada para demonstração.",
                "confianca": 100,
            }
            for index, habilidade in enumerate(habilidades_nomes)
            if habilidade.strip()
        ]
        return {
            "habilidades": habilidades,
            "resumo": "Resultado inteiramente fictício para demonstrar o fluxo do sistema.",
            "confianca": 100,
            "simulado": True,
            "modo": "demonstração sem chave de IA",
        }

    def _avaliar_experiencia_fallback(self, bloco_experiencia: str, habilidades_nomes: list, titulo_da_vaga: str):
        """Avaliação heurística de proficiência para execução offline ou sem chave de API."""
        texto = bloco_experiencia.lower()
        habilidades_avaliadas = []

        for hab in habilidades_nomes:
            hab_lower = hab.lower().strip()
            if not hab_lower:
                continue

            ocorrencias = len(re.findall(rf"\b{re.escape(hab_lower)}\b", texto))
            if ocorrencias > 0:
                # Calcula proficiência de 2 a 5 com base na densidade de menções e contexto
                proficiencia = min(5, 2 + ocorrencias)
                habilidades_avaliadas.append({
                    "nome": hab.capitalize(),
                    "proficiencia": proficiencia,
                    "evidencia": f"Menção prática ({ocorrencias}x) identificada na experiência profissional.",
                    "confianca": min(95, 75 + ocorrencias * 5)
                })

        return {
            "habilidades": habilidades_avaliadas,
            "resumo": f"Perfil analisado com experiência prática alinhada a {titulo_da_vaga}.",
            "confianca": 88 if habilidades_avaliadas else 40,
            "simulado": True,
            "modo": "fallback heurístico",
        } 