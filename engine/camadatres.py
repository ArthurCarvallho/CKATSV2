class CamadaTres:
    def __init__(self):
        # A nota máxima que o Gemini pode dar para uma habilidade
        self.nota_maxima_por_habilidade = 5
        # O corte mínimo para não ser reprovado automaticamente pelo robô
        self.nota_corte_percentual = 60.0 

    def calcular_score(self, analise_ia):
        """
        Recebe o dicionário da Camada 2 e calcula a compatibilidade da vaga (0 a 100%).
        """
        # Se a Camada 2 falhou ou o candidato foi cortado no funil
        if not analise_ia or "habilidades" not in analise_ia or len(analise_ia["habilidades"]) == 0:
            return {
                "score_final": 0.0,
                "status_ats": "REPROVADO_AUTOMATICO",
                "motivo": "Não possui as habilidades mínimas rastreáveis."
            }

        habilidades = analise_ia["habilidades"]
        qtd_habilidades = len(habilidades)
        
        # Matemática Básica
        pontuacao_maxima_possivel = qtd_habilidades * self.nota_maxima_por_habilidade
        pontuacao_obtida = sum([hab.get("proficiencia", 0) for hab in habilidades])

        # Calcula a porcentagem
        if pontuacao_maxima_possivel > 0:
            score_percentual = (pontuacao_obtida / pontuacao_maxima_possivel) * 100
        else:
            score_percentual = 0.0

        # Define a régua do RH (O Status do Kanban)
        if score_percentual >= self.nota_corte_percentual:
            status = "APROVADO_PARA_ENTREVISTA"
        else:
            status = "BANCO_DE_TALENTOS"

        return {
            "score_final": round(score_percentual, 2), # Arredonda para 2 casas decimais (ex: 85.50)
            "status_ats": status,
            "pontuacao_absoluta": f"{pontuacao_obtida}/{pontuacao_maxima_possivel}"
        }