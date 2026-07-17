import fitz  
import docx  
import os
import re   
import pytesseract
from pdf2image import convert_from_path

class CamadaZero:
    def __init__(self):
        self.minimo_caracteres = 50 
        self.limite_tamanho_bytes = 5242880
        # Processando o arquivo
    def processar_arquivo(self, caminho_arquivo,lista_termos_bloqueados=[]):
        if not os.path.exists(caminho_arquivo):
            raise FileNotFoundError("Arquivo não encontrado no servidor.")
        
        tamanho_arquivo = os.path.getsize(caminho_arquivo)
        if tamanho_arquivo > self.limite_tamanho_bytes: 
            raise ValueError("O currículo excede o limite de 5MB.")

        # Identificando a extensão do arquivo de forma segura E extraindo informações
        _, extensao = os.path.splitext(caminho_arquivo)
        extensao = extensao.lower()
        texto_bruto = ""

        if extensao == '.pdf':
            texto_bruto = self._extrair_pdf(caminho_arquivo)

            if len(texto_bruto.strip()) < self.minimo_caracteres:
                texto_bruto = self._extrair_texto_pdf_ocr(caminho_arquivo)
               
        elif extensao == '.docx':
            texto_bruto = self._extrair_docx(caminho_arquivo)

        elif extensao in ['.jpg', '.jpeg', '.png']:
            texto_bruto = self._extrair_texto_imagem_ocr(caminho_arquivo)

        else:
            raise ValueError(f"Formato {extensao} não suportado. Apenas PDF, DOCX e Imagens.")
        
        if len(texto_bruto.strip()) < self.minimo_caracteres:
           
            raise ValueError("Arquivo corrompido ou ilegível. Não foi possível extrair texto nem com o motor OCR.")
        
        texto_limpo = self._higienizar_texto(texto_bruto, lista_termos_bloqueados)
        return texto_limpo
    # Funções de extração de texto para diferentes formatos de arquivo, incluindo PDF, DOCX e imagens, com fallback para OCR quando necessário.
    def _extrair_pdf(self, caminho):
        try:    
            texto = ""
            with fitz.open(caminho) as pdf:
                if pdf.is_encrypted:
                    raise ValueError("Currículo protegido por senha!")
                
                for pagina in pdf:
                    texto += pagina.get_text() + "\n"
            return texto 
        except Exception as e:
            raise ValueError(f"Não foi possível ler o PDF. Arquivo corrompido. Detalhe: {e}")
            
    def _extrair_docx(self, caminho):
        try:
            texto = ""
            doc = docx.Document(caminho)
            for paragrafo in doc.paragraphs:
                texto += paragrafo.text +  "\n"
            return texto
        except Exception as e:
             raise ValueError(f"Não foi possível ler o DOCX. Arquivo corrompido. Detalhe: {e}")
    
    def _extrair_texto_pdf_ocr(self, caminho_pdf):
        try:
            imagens = convert_from_path(caminho_pdf)
            texto_ocr = ""
            for imagem in imagens:
                texto_ocr += pytesseract.image_to_string(imagem, lang='por') + "\n"
            return texto_ocr
        except Exception as e:
            raise ValueError(f"Erro ao tentar extrair texto via OCR: {e}")
        
    def _extrair_texto_imagem_ocr(self, caminho_imagem):
        try:
            texto_ocr = pytesseract.image_to_string(caminho_imagem, lang='por')
            return texto_ocr
        except Exception as e:
            raise ValueError(f"Erro ao tentar extrair texto via OCR: {e}")
        
    def _higienizar_texto(self, texto_sujo, lista_termos_bloqueados=[]):
            texto_limpo = texto_sujo.replace('\t', ' ')
            texto_limpo = texto_limpo.replace('\xa0', ' ')
            texto_limpo = re.sub(r'[•▪*]', ' ', texto_limpo)
            texto_limpo = re.sub(r'\n{3,}', '\n\n', texto_limpo)
            texto_limpo = re.sub(r' {2,}', ' ', texto_limpo)
            
           
            texto_limpo = texto_limpo.strip().lower()

           
            for termo in lista_termos_bloqueados:
                termo_lower = termo.lower()
                texto_limpo = texto_limpo.replace(termo_lower, '')
            return texto_limpo