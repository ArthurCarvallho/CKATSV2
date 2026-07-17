import re

class CamadaUm:
    def __init__(self):
        # 1. As Regex Compiladas para economizar CPU
        self.regex_email = re.compile(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+')
        self.regex_telefone = re.compile(r'\(?\d{2}\)?\s?(?:9\s?)?\d{4}-?\d{4}')
        self.regex_cep = re.compile(r'\b\d{5}-?\d{3}\b')
        self.regex_linkedin = re.compile(r'(?:https?://)?(?:www\.)?linkedin\.com/in/[a-zA-Z0-9_-]+')
        self.ancoras_experiencia = ["experiência", "experiencias", "historico profissional", "trajetória"]
        self.regex_links_gerais = re.compile(r'(?:https?://)?(?:www\.)?[a-zA-Z0-9-]+\.[a-zA-Z]{2,}/[a-zA-Z0-9_.-]+')

    def extrair_dados_frios(self, texto_limpo, lista_habilidades_db):
        # 2. Pesca os dados brutos no texto
        emails = self.regex_email.findall(texto_limpo)
        telefones = self.regex_telefone.findall(texto_limpo)
        ceps = self.regex_cep.findall(texto_limpo)
        linkedins = self.regex_linkedin.findall(texto_limpo)
        todos_os_links = self.regex_links_gerais.findall(texto_limpo)

        # 3. Tratamento e Higienização 
        linkedin_oficial = linkedins[0] if linkedins else None
        
        # Lógica de Filtro: Tira duplicatas gerais e arranca o LinkedIn do bolo
        outros_portfolios = []
        if todos_os_links:
            links_unicos = set(todos_os_links) # O set() mata os repetidos
            # O loop abaixo guarda o link SOMENTE SE ele não for o LinkedIn oficial
            outros_portfolios = [link for link in links_unicos if link != linkedin_oficial]

        # 4. Monta o Dicionário B2B Final
        dados_extraidos = {
            "nome": self._extrair_nome(texto_limpo),
            "email": emails[0].lower() if emails else None,
            "telefone": re.sub(r'\D', '', telefones[0]) if telefones else None,
            "cep": ceps[0] if ceps else None,
            "linkedin": linkedin_oficial,
            "portfolios_e_links": outros_portfolios, # Retorna uma lista limpa
            "habilidades_locais": self._detectar_habilidades_locais(texto_limpo, lista_habilidades_db),
            "bloco_experiencia": self._fatiar_secao(texto_limpo,  self.ancoras_experiencia)
    
        }
        
        return dados_extraidos
    
    def _extrair_nome(self, texto_limpo):
       

        inicio_texto = texto_limpo[:500]

        linhas = inicio_texto.split("\n")

        for linha in linhas:

            linha = linha.strip()

            # Ignora linhas vazias
            if not linha:
                continue

            # Muito curta para ser um nome
            if len(linha) < 5:
                continue

            # Não aceita números
            if any(char.isdigit() for char in linha):
                continue

            # Não aceita e-mail
            if "@" in linha:
                continue


            sujeiras = [
            "currículo",
            "curriculo",
            "curriculum vitae",
            "curriculum",
            "cv",
            "-"
            ]
            linha_limpa = linha.lower()

            for sujeira in sujeiras:
                linha_limpa = linha_limpa.replace(sujeira, "")

            linha_limpa = " ".join(linha_limpa.split())

            if not linha_limpa:
                continue

            return linha_limpa.title()

        return None
    
    def _detectar_habilidades_locais(self, texto_limpo, lista_habilidades_db):
       
        palavras = set(
            re.findall(r"\b[\w\+\#\.]+\b", texto_limpo.lower())
        )

        habilidades = {
            habilidade.lower()
            for habilidade in lista_habilidades_db
        }

        encontradas = palavras & habilidades

        return sorted(encontradas)
    
    
    def _fatiar_secao(self, texto_limpo, ancoras):

        texto = texto_limpo.lower()

        for ancora in ancoras:

            inicio = texto.find(ancora.lower())

            if inicio != -1:
                return texto_limpo[inicio:inicio + 2000]

        return None