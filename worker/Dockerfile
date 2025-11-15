FROM python:3.11-slim

LABEL maintainer="COCOCYS Team"
LABEL description="Worker de procesamiento para Sistema COCOCYS"

# Variables de entorno
ENV PYTHONUNBUFFERED=1
ENV DEBIAN_FRONTEND=noninteractive

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    postgresql-client \
    tesseract-ocr \
    tesseract-ocr-spa \
    poppler-utils \
    libmagic1 \
    libpq-dev \
    libcairo2 \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf2.0-0 \
    libffi-dev \
    shared-mime-info \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Crear directorio de trabajo
WORKDIR /app

# Copiar requirements e instalar dependencias Python
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Descargar modelo de spaCy
RUN python -m spacy download es_core_news_lg

# Copiar código del worker
COPY . /app/worker/

# Nota: el módulo shared se monta como volumen en docker-compose.yml

# Crear directorios de datos
RUN mkdir -p /app/data/uploads /app/data/outputs /app/data/models /app/logs

# Variables de entorno por defecto
ENV CELERY_BROKER_URL=redis://redis:6379/0
ENV CELERY_RESULT_BACKEND=redis://redis:6379/0

# Comando para ejecutar Celery worker
CMD ["celery", "-A", "worker.tasks", "worker", "--loglevel=info", "--concurrency=2"]
