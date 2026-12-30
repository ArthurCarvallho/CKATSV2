import os
import re
import shutil

try:
    import fitz
except ImportError:
    fitz = None

try:
    import docx
except ImportError:
    docx = None

try:
    import pytesseract
except ImportError:
    pytesseract = None

try:
    from pdf2image import convert_from_path
except ImportError:
    convert_from_path = None

TESSERACT_BIN = shutil.which("tesseract")
POPPLER_BIN = shutil.which("pdftoppm") or shutil.which("pdftocairo")
OCR_IMAGEM_DISPONIVEL = pytesseract is not None and TESSERACT_BIN is not None
OCR_PDF_DISPONIVEL = (
    OCR_IMAGEM_DISPONIVEL
    and convert_from_path is not None
    and POPPLER_BIN is not None
)


class CamadaZero:
    def __init__(self):
        self.minimo_caracteres = 30 
        self.limite_tamanho_bytes = 16 * 1024 * 1024  # 16 MB max

    def processar_arquivo(self, caminho_arquivo: str, lista_termos_bloqueados: list | None = None):
        """
        Processa o arquivo recebido, extrai texto bruto (PDF, DOCX ou OCR) e higieniza.
        """
        if lista_termos_bloqueados is None:
            lista_termos_bloqueados = []

        if not os.path.exists(caminho_arquivo):
            raise FileNotFoundError(f"Arquivo não encontrado no servidor: {caminho_arquivo}")
        
        tamanho_arquivo = os.path.getsize(caminho_arquivo)
        if tamanho_arquivo > self.limite_tamanho_bytes: 
            raise ValueError("O currículo excede o limite máximo permitido de 16MB.")

        # Identifica extensão
        _, extensao = os.path.splitext(caminho_arquivo)
        extensao = extensao.lower()
        texto_bruto = ""

        if extensao == '.pdf':
            if fitz is None:
                raise ValueError("Leitura de PDF indisponível neste ambiente.")
            texto_bruto = self._extrair_pdf(caminho_arquivo)
            if len(texto_bruto.strip()) < self.minimo_caracteres:
                if not OCR_PDF_DISPONIVEL:
                    raise ValueError(
                        "PDF sem texto selecionável; OCR não está disponível neste ambiente."
                    )
                texto_bruto = self._extrair_texto_pdf_ocr(caminho_arquivo)
               
        elif extensao in ['.docx', '.doc']:
            if docx is None:
                raise ValueError("Leitura de documentos Word indisponível neste ambiente.")
            texto_bruto = self._extrair_docx(caminho_arquivo)

        elif extensao in ['.jpg', '.jpeg', '.png']:
            if not OCR_IMAGEM_DISPONIVEL:
                raise ValueError(
                    "OCR de imagem indisponível: binário tesseract não encontrado."
                )
            texto_bruto = self._extrair_texto_imagem_ocr(caminho_arquivo)

        elif extensao in ['.txt', '.text', '.rtf']:
            with open(caminho_arquivo, 'r', encoding='utf-8', errors='ignore') as f:
                texto_bruto = f.read()

        else:
            raise ValueError(f"Formato '{extensao}' não suportado. Apenas PDF, DOCX, TXT e Imagens.")
        
        if len(str(texto_bruto).strip()) < self.minimo_caracteres:
            raise ValueError("Arquivo ilegível ou vazio. Não foi possível extrair texto suficiente do documento.")
        
        texto_limpo = self._higienizar_texto(str(texto_bruto), lista_termos_bloqueados)
        return texto_limpo

    def _extrair_pdf(self, caminho):
        try:    
            texto = ""
            with fitz.open(caminho) as pdf:
                if pdf.is_encrypted:
                    raise ValueError("Currículo protegido por senha.")
                
                for pagina in pdf:
                    texto += str(pagina.get_text()) + "\n"
            return texto 
        except Exception as e:
            if "protegido" in str(e):
                raise
            return ""
            
    def _extrair_docx(self, caminho):
        try:
            texto = ""
            doc = docx.Document(caminho)
            for paragrafo in doc.paragraphs:
                texto += paragrafo.text + "\n"
            return texto
        except Exception as e:
            raise ValueError(f"Não foi possível ler o arquivo Word (DOCX): {e}")
    
    def _extrair_texto_pdf_ocr(self, caminho_pdf):
        if not OCR_PDF_DISPONIVEL:
            return ""
        try:
            imagens = convert_from_path(caminho_pdf)
            texto_ocr = ""
            for imagem in imagens:
                texto_ocr += str(pytesseract.image_to_string(imagem, lang='por')) + "\n"
            return texto_ocr
        except Exception as e:
            print(f"[OCR AVISO] Falha ao extrair texto do PDF via OCR: {e}")
            return ""
        
    def _extrair_texto_imagem_ocr(self, caminho_imagem):
        if not OCR_IMAGEM_DISPONIVEL:
            return ""
        try:
            texto_ocr = pytesseract.image_to_string(caminho_imagem, lang='por')
            return texto_ocr
        except Exception as e:
            print(f"[OCR AVISO] Falha ao extrair imagem via OCR: {e}")
            return ""
        
    def _higienizar_texto(self, texto_sujo: str, lista_termos_bloqueados: list | None = None):
        if lista_termos_bloqueados is None:
            lista_termos_bloqueados = []

        texto_limpo = texto_sujo.replace('\t', ' ')
        texto_limpo = texto_limpo.replace('\xa0', ' ')
        texto_limpo = re.sub(r'[•▪*]', ' ', texto_limpo)
        texto_limpo = re.sub(r'\n{3,}', '\n\n', texto_limpo)
        texto_limpo = re.sub(r' {2,}', ' ', texto_limpo)
        
        texto_limpo = texto_limpo.strip().lower()

        for termo in lista_termos_bloqueados:
            if termo and termo.strip():
                termo_lower = termo.lower().strip()
                texto_limpo = texto_limpo.replace(termo_lower, '')

        return texto_limpo