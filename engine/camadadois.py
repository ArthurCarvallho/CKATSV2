import os
import json
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

class CamadaDois:
    def __init__(self):
        # 1. O Motor da IA é instanciado internamente.
        self.client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        self.modelo = "gemini-3.5-flash"

    def avaliar_experiencia(self, bloco_experiencia, habilidades_da_vaga, titulo_da_vaga):
        """
        Envia APENAS o bloco de experiência para o LLM.
        Retorna um dicionário (Explainable AI) avaliando o fit com a vaga.
        """
        if not bloco_experiencia:
            return {
                "habilidades": [],
                "resumo": "Nenhuma experiência encontrada pelo fatiador.",
                "confianca": 0
            }

        # 2. PROMPT: Adapta-se a qualquer área de atuação
        prompt = f"""
Você é um recrutador sênior especializado em contratar profissionais para o cargo de: {titulo_da_vaga}.

Analise APENAS o bloco de experiência profissional abaixo.

========================
{bloco_experiencia}
========================

As habilidades exigidas pela vaga são: {", ".join(habilidades_da_vaga)}

Sua tarefa é identificar evidências práticas de utilização dessas tecnologias.

Responda SOMENTE em JSON válido.

Formato obrigatório:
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

Regras:
- Não escreva markdown.
- Não escreva comentários.
- Não explique sua resposta.
- Não utilize blocos de código (```json).
- Retorne exclusivamente um JSON estruturado.
"""

        try:
            # 3. CHAMADA COM A SDK (Forçando o Schema de Dados)
            resposta = self.client.models.generate_content(
                model=self.modelo,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.1 # Temperatura fria: Sem alucinação, apenas extração técnica.
                )
            )

            # 4. PARSER (String para Dicionário Python)
            return json.loads(resposta.text)

        except json.JSONDecodeError:
            return {
                "erro": "A IA engasgou e não retornou um JSON válido.",
                "resposta_bruta": resposta.text if 'resposta' in locals() else "Falha de comunicação."
            }
        except Exception as e:
            print(f"\n [CRASH API GEMINI]: {e}")
            return None 