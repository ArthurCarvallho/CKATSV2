# Usar imagem oficial do Python 3.12 leve (slim)
FROM python:3.12-slim

# Definir diretório de trabalho
WORKDIR /app

# Variáveis de ambiente para o Python
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=5000

# Instalar dependências de sistema necessárias para a Camada 0 (OCR e extração de PDF)
# tesseract-ocr: Extração de texto de imagens
# poppler-utils: Conversão de PDF para imagem (pdf2image)
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    tesseract-ocr-por \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

# Copiar os arquivos de dependência primeiro para aproveitar o cache do Docker
COPY requirements.txt .

# Instalar as dependências do Python
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copiar todo o código fonte para dentro do container
COPY . .

# Garantir que a pasta de uploads exista e tenha permissões
RUN mkdir -p uploads && chmod 777 uploads

# Expor a porta que o Gunicorn vai rodar
EXPOSE 5000

# Comando para rodar a aplicação em produção via Gunicorn
# Bind na porta 5000, escutando todas as interfaces (0.0.0.0)
CMD ["sh", "-c", "gunicorn --bind 0.0.0.0:${PORT:-5000} --workers 3 --timeout 120 app:app"]
