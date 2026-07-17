import sys
import os
import time

pasta_atual = os.path.dirname(os.path.abspath(__file__))
raiz_do_projeto = os.path.dirname(pasta_atual)
sys.path.append(raiz_do_projeto)

from pprint import pprint
from database.database import DatabaseManager
from engine.camadazero import CamadaZero
from engine.camadaum import CamadaUm
from engine.camadadois import CamadaDois
from engine.camadatres import CamadaTres

def main() -> None :
    # Dependências 
    db_manager = DatabaseManager()
    camada_zero = CamadaZero()
    camada_um = CamadaUm()
    camada_dois = CamadaDois()
    camada_tres = CamadaTres()
    
    tempo_inicio = time.time()
  
    caminho_arquivo: str = r"caminhodoarquivo"
    titulo_da_vaga: str = "Desenvolvedor Full Stack"
    termos_bloqueados: list[str] = [
        "cnh",
        "disponibilidade",
    ]

    try:
         # 1) Buscar habilidades cadastradas no banco
        
        lista_habilidades_db = db_manager.listar_nomes_habilidades()
   
        # 2) Processar arquivo (Camada 0)
        
        texto_limpo = camada_zero.processar_arquivo(caminho_arquivo, termos_bloqueados)
           
        # 3) Extração heurística (Camada 1)
        dados_extraidos = camada_um.extrair_dados_frios(texto_limpo, lista_habilidades_db)
     
        # 4) Avaliação do LLM (Camada 2)
        print("[LOG] Acionando o Gemini (Camada 2)...")

        bloco_exp = dados_extraidos.get("bloco_experiencia")
        
        # Manda a IA avaliar e devolve o JSON estruturado
        avaliacao_ia = camada_dois.avaliar_experiencia(
            bloco_experiencia=bloco_exp, 
            habilidades_da_vaga=lista_habilidades_db, 
            titulo_da_vaga=titulo_da_vaga
        )
        
        dados_extraidos["analise_ia"] = avaliacao_ia
        print(" Camada 2 Concluída com Sucesso!")

        print("[LOG] Calculando Score (Camada 3)...")
        resultado_score = camada_tres.calcular_score(dados_extraidos.get("analise_ia"))
        
        # Injeta o veredito no dicionário final
        dados_extraidos["veredito_final"] = resultado_score
        print(" Camada 3 Concluída!")
       
        # 4) Resultado
       
        print("\n" + "=" * 70)
        print("DADOS EXTRAÍDOS")
        print("=" * 70)

        pprint(dados_extraidos, sort_dicts=False, width=120)

        print("=" * 70)

    except Exception as exc:
        print("\n[ERRO] Falha durante a execução do pipeline.\n")
        print(type(exc).__name__)
        print(exc)
        
    tempo_fim = time.time()
    tempo_total = tempo_fim - tempo_inicio
        
    print("\n" + "=" * 70)
    print(f" TEMPO DE EXECUÇÃO TOTAL: {tempo_total:.2f} segundos")
    print("=" * 70)

if __name__ == "__main__":
        main()