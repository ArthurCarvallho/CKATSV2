class CamadaTres:
    def __init__(self):
        # A nota máxima que o Gemini pode dar para uma habilidade (1 a 5)
        self.nota_maxima_por_habilidade = 5
        # O corte mínimo para ser aprovado para entrevista (60%)
        self.nota_corte_percentual = 60.0 

    def calcular_score(self, analise_ia: dict, habilidades_vaga: list | None = None):
        """
        Recebe a avaliação da IA (Camada 2) e as habilidades ponderadas da vaga (1 a 5).
        Executa a fórmula matemática da média ponderada:
        Score (%) = [ Somatório(Proficiência_i * Peso_i) / Somatório(5 * Peso_i) ] * 100
        """
        # Se a Camada 2 falhou completamente ou não retornou dados válidos
        if not analise_ia or not isinstance(analise_ia, dict):
            return {
                "score_final": 0.0,
                "status_ats": "REPROVADO_AUTOMATICO",
                "motivo": "Análise de IA indisponível ou incompleta.",
                "pontuacao_absoluta": "0/0",
                "detalhes_habilidades": []
            }

        habilidades_encontradas = analise_ia.get("habilidades") or analise_ia.get("habilidades_analisadas") or []
        
        # Mapeia as proficiências encontradas por nome normalizado
        mapa_proficiencias: dict[str, float] = {}
        for h in habilidades_encontradas:
            if isinstance(h, dict):
                nome = str(h.get("nome") or h.get("habilidade") or "").strip().lower()
                prof = h.get("proficiencia", 0)
                try:
                    mapa_proficiencias[nome] = max(0, min(5, float(prof)))
                except (ValueError, TypeError):
                    mapa_proficiencias[nome] = 0.0

        pontuacao_obtida_ponderada = 0.0
        pontuacao_maxima_ponderada = 0.0
        pontuacao_obtida = 0.0
        pontuacao_maxima = 0.0

        # Se a lista de habilidades da vaga foi fornecida, usa os pesos estratégicos
        if habilidades_vaga and len(habilidades_vaga) > 0:
            detalhes = []

            for item in habilidades_vaga:
                if isinstance(item, dict):
                    nome_hab = str(item.get("nome", "")).strip().lower()
                    peso = float(item.get("peso", 1))
                else:
                    nome_hab = str(item).strip().lower()
                    peso = 1.0

                peso = max(1.0, min(5.0, peso))
                proficiencia = mapa_proficiencias.get(nome_hab, 0.0)

                # Busca parcial caso não seja match exato
                if proficiencia == 0.0:
                    for k, v in mapa_proficiencias.items():
                        if nome_hab in k or k in nome_hab:
                            proficiencia = v
                            break

                pontuacao_obtida_ponderada += proficiencia * peso
                pontuacao_maxima_ponderada += self.nota_maxima_por_habilidade * peso

                detalhes.append({
                    "habilidade": nome_hab,
                    "peso": int(peso),
                    "proficiencia": proficiencia,
                    "atingido": proficiencia > 0
                })

            if pontuacao_maxima_ponderada > 0:
                score_percentual = (pontuacao_obtida_ponderada / pontuacao_maxima_ponderada) * 100.0
            else:
                score_percentual = 0.0

            pontos_str = f"{round(pontuacao_obtida_ponderada, 1)}/{round(pontuacao_maxima_ponderada, 1)}"
        else:
            # Fallback caso a vaga não tenha lista de habilidades estruturada
            if not habilidades_encontradas:
                return {
                    "score_final": 0.0,
                    "status_ats": "REPROVADO_AUTOMATICO",
                    "motivo": "Nenhuma evidência técnica detectada no perfil.",
                    "pontuacao_absoluta": "0/0",
                    "detalhes_habilidades": []
                }

            qtd = len(habilidades_encontradas)
            pontuacao_maxima = qtd * self.nota_maxima_por_habilidade
            pontuacao_obtida = sum(mapa_proficiencias.values())
            score_percentual = (pontuacao_obtida / pontuacao_maxima) * 100.0 if pontuacao_maxima > 0 else 0.0
            pontos_str = f"{round(pontuacao_obtida, 1)}/{pontuacao_maxima}"
            detalhes = [{"habilidade": k, "peso": 1, "proficiencia": v, "atingido": v > 0} for k, v in mapa_proficiencias.items()]

        score_arredondado = round(score_percentual, 2)

        # Regra de classificação de estágio no Kanban
        if score_arredondado >= 85.0:
            status = "APROVADO"
        elif score_arredondado >= self.nota_corte_percentual:
            status = "ENTREVISTA"
        elif score_arredondado >= 40.0:
            status = "EM_ANALISE"
        else:
            status = "REJEITADO"

        return {
            "score_final": score_arredondado,
            "status_ats": status,
            "motivo": f"Aderência técnica calculada em {score_arredondado}% com base nas competências da vaga.",
            "pontuacao_absoluta": pontuacao_obtida_ponderada if habilidades_vaga else pontuacao_obtida,
            "pontuacao_maxima_possivel": pontuacao_maxima_ponderada if habilidades_vaga else pontuacao_maxima,
            "pontos_formatados": pontos_str,
            "detalhes_habilidades": detalhes
        }