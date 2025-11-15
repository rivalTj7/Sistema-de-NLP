# 🎓 Sistema COCOCYS - Evaluación Automática de Informes de Laboratorio

Sistema de evaluación automática basado en procesamiento de lenguaje natural (NLP) y LLMs para analizar informes de laboratorio según la metodología COCOCYS (Conocimiento, Comprensión, Síntesis).

## 📋 Tabla de Contenidos

- [Características](#características)
- [Arquitectura](#arquitectura)
- [Requisitos Previos](#requisitos-previos)
- [Instalación](#instalación)
- [Configuración](#configuración)
- [Deployment](#deployment)
- [Uso](#uso)
- [API Endpoints](#api-endpoints)
- [Desarrollo](#desarrollo)
- [Troubleshooting](#troubleshooting)

## ✨ Características

### Funcionalidades Principales
- ✅ **Ingesta Inteligente**: Extracción de texto de PDF y DOCX, incluyendo PDFs escaneados con OCR
- ✅ **Detección de Secciones**: Identificación automática de secciones del informe (Introducción, Metodología, etc.)
- ✅ **Evaluación en 3 Niveles**:
  - Nivel 1: Completitud estructural
  - Nivel 2: Pertinencia pedagógica (búsqueda semántica)
  - Nivel 3: Profundidad de análisis
- ✅ **Retroalimentación Pedagógica**: Generación de observaciones constructivas usando Gemini AI
- ✅ **Reportes Multi-formato**: Exportación en HTML, PDF y DOCX
- ✅ **API REST**: Interface programática completa
- ✅ **Procesamiento Asíncrono**: Workers Celery para análisis paralelo
- ✅ **Escalable**: Arquitectura de microservicios con Docker

### Tecnologías Utilizadas
- **Backend**: Python 3.11, Flask, Celery
- **Base de Datos**: PostgreSQL 16 + pgvector
- **NLP**: spaCy, sentence-transformers, Tesseract OCR
- **LLM**: Google Gemini API
- **Procesamiento**: pdfplumber, python-docx
- **Infraestructura**: Docker, Redis

## 🏗️ Arquitectura

```
┌─────────────┐     ┌─────────────┐
│   Frontend  │────▶│   API REST  │
│  (Angular)  │◀────│   (Flask)   │
└─────────────┘     └──────┬──────┘
                           │
                    ┌──────┴──────┐
                    │             │
              ┌─────▼─────┐ ┌────▼──────┐
              │   Redis   │ │PostgreSQL │
              │  (Queue)  │ │ + pgvector│
              └─────┬─────┘ └───────────┘
                    │
              ┌─────▼─────┐
              │  Workers  │
              │  (Celery) │
              └───────────┘
                    │
              ┌─────▼─────┐
              │  Gemini   │
              │    API    │
              └───────────┘
```

## 📦 Requisitos Previos

### Software Necesario
- Docker 24.0+ y Docker Compose 2.20+
- Git
- 4GB RAM mínimo (8GB recomendado)
- 10GB espacio en disco

### API Keys Necesarias
- **Google Gemini API Key**: Obtener en [https://makersuite.google.com/app/apikey](https://makersuite.google.com/app/apikey)
  - Tier gratuito: 60 peticiones/minuto
  - Suficiente para uso académico

## 🚀 Instalación

### 1. Clonar el Repositorio

```bash
git clone https://github.com/your-repo/cococys-system.git
cd cococys-system
```

### 2. Configurar Variables de Entorno

```bash
cp .env.example .env
nano .env  # o usar tu editor preferido
```

**Variables OBLIGATORIAS a configurar:**
```bash
GEMINI_API_KEY=your_actual_api_key_here
SECRET_KEY=generate_random_string_here
```

**Para generar SECRET_KEY segura:**
```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

### 3. Construir e Iniciar Contenedores

```bash
# Construir imágenes
docker-compose build

# Iniciar servicios
docker-compose up -d

# Ver logs
docker-compose logs -f
```

### 4. Verificar Instalación

```bash
# Health check del API
curl http://localhost:5000/health

# Verificar base de datos
docker-compose exec db psql -U cococys_user -d cococys -c "SELECT version();"

# Verificar workers
docker-compose ps
```

## ⚙️ Configuración

### Estructura de Archivos

```
cococys-system/
├── api/                    # API REST con Flask
│   ├── app.py
│   ├── routes/
│   ├── database.py
│   └── Dockerfile
├── worker/                 # Workers de Celery
│   ├── tasks.py
│   ├── processors/
│   └── Dockerfile
├── database/               # Esquemas y migraciones
│   └── init.sql
├── frontend/               # Interface web
├── shared/                 # Código compartido
│   ├── models.py
│   └── config.py
├── data/                   # Datos persistentes
│   ├── uploads/
│   ├── outputs/
│   └── models/
├── docker-compose.yml
├── .env.example
└── README.md
```

### Configuración Avanzada

#### Ajustar Número de Workers

En `docker-compose.yml`:
```yaml
worker:
  deploy:
    replicas: 5  # Cambiar según capacidad del servidor
```

#### Límites de Upload

En `.env`:
```bash
MAX_UPLOAD_SIZE_MB=100  # Tamaño máximo de archivo
```

#### Rate Limits de Gemini

En `.env`:
```bash
RATE_LIMIT_PER_MINUTE=50  # Ajustar según tu plan de Gemini
```

## 📡 API Endpoints

### Autenticación

#### POST `/api/auth/login`
```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}'
```

**Respuesta:**
```json
{
  "access_token": "eyJ0eXAiOiJKV1...",
  "user": {
    "id": 1,
    "username": "admin",
    "role": "admin"
  }
}
```

### Documentos

#### POST `/api/documents`
Subir documento para análisis

```bash
curl -X POST http://localhost:5000/api/documents \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@informe.pdf"
```

**Respuesta:**
```json
{
  "document_id": 123,
  "job_id": "abc-def-123",
  "status": "queued",
  "message": "Document uploaded successfully"
}
```

#### GET `/api/documents/{id}`
Obtener información del documento

```bash
curl http://localhost:5000/api/documents/123 \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Análisis

#### GET `/api/analyses/{job_id}`
Consultar estado del análisis

```bash
curl http://localhost:5000/api/analyses/abc-def-123 \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Respuesta (en progreso):**
```json
{
  "job_id": "abc-def-123",
  "status": "processing",
  "progress": 45,
  "message": "Analyzing document sections..."
}
```

**Respuesta (completado):**
```json
{
  "job_id": "abc-def-123",
  "status": "completed",
  "results": {
    "scores": {
      "completeness": 87.5,
      "relevance": 81.3,
      "depth": 76.8,
      "global": 81.7
    },
    "interpretation": "Bueno",
    "sections_detected": 7,
    "processing_time": 142.3
  }
}
```

### Reportes

#### GET `/api/reports/{analysis_id}?format=pdf`
Descargar reporte generado

```bash
curl -o reporte.pdf \
  "http://localhost:5000/api/reports/123?format=pdf" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

Formatos soportados: `html`, `pdf`, `docx`

## 🔧 Desarrollo

### Ejecutar en Modo Desarrollo

```bash
# API en modo debug
cd api
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
FLASK_DEBUG=1 python app.py

# Worker en modo desarrollo
cd worker
celery -A tasks worker --loglevel=info
```

### Ejecutar Tests

```bash
# Tests del API
docker-compose exec api pytest

# Tests de workers
docker-compose exec worker pytest

# Coverage report
docker-compose exec api pytest --cov=. --cov-report=html
```

### Poblar Base de Datos con Criterios COCOCYS

```bash
python scripts/populate_criteria.py
```

### Ver Logs

```bash
# Todos los servicios
docker-compose logs -f

# Solo API
docker-compose logs -f api

# Solo workers
docker-compose logs -f worker

# Logs de la base de datos
docker-compose exec db tail -f /var/log/postgresql/postgresql-*.log
```

## 🐛 Troubleshooting

### Problema: Worker no inicia

**Síntoma:** `docker-compose ps` muestra worker en estado "Exit 1"

**Solución:**
```bash
# Ver logs detallados
docker-compose logs worker

# Verificar que Gemini API key esté configurada
docker-compose exec worker env | grep GEMINI

# Reiniciar worker
docker-compose restart worker
```

### Problema: Error "No module named 'shared'"

**Causa:** El módulo compartido no se copia correctamente

**Solución:**
```bash
# Reconstruir imágenes
docker-compose build --no-cache

# Verificar que shared/ existe
ls -la shared/
```

### Problema: PDFs escaneados no se procesan

**Síntoma:** Error "Text extraction failed"

**Solución:**
```bash
# Instalar Tesseract en worker
docker-compose exec worker apt-get update
docker-compose exec worker apt-get install -y tesseract-ocr tesseract-ocr-spa

# O reconstruir imagen con Tesseract incluido
```

### Problema: Rate limit de Gemini API

**Síntoma:** Error 429 "Too Many Requests"

**Solución:**
1. Reducir número de workers en `docker-compose.yml`
2. Ajustar `RATE_LIMIT_PER_MINUTE` en `.env`
3. Implementar cola de prioridad para peticiones

### Problema: Uso alto de RAM

**Síntoma:** Sistema lento, workers crashean con OOM

**Solución:**
```bash
# Reducir workers concurrentes
# En docker-compose.yml, cambiar replicas de 3 a 2

# Monitorear uso de memoria
docker stats

# Limpiar caché de modelos
docker-compose exec worker rm -rf /app/data/models/cache
```

## 📊 Monitoreo y Métricas

### Métricas Expuestas

- `/health`: Health check del API
- `/metrics`: Métricas Prometheus (si está habilitado)

### Dashboard Recomendado

- Grafana para visualización
- Prometheus para métricas
- ELK Stack para logs centralizados

## 🔐 Seguridad

### Recomendaciones para Producción

1. ✅ Cambiar todas las contraseñas por defecto
2. ✅ Usar HTTPS con certificados SSL (nginx + Let's Encrypt)
3. ✅ Habilitar firewall (solo puertos necesarios)
4. ✅ Configurar backups automáticos de PostgreSQL
5. ✅ Implementar rate limiting en API
6. ✅ Rotar API keys periódicamente
7. ✅ Monitorear logs de acceso

### Backups

```bash
# Backup de base de datos
docker-compose exec db pg_dump -U cococys_user cococys > backup_$(date +%Y%m%d).sql

# Restaurar backup
docker-compose exec -T db psql -U cococys_user cococys < backup_20240101.sql
```

## 📝 Licencia

Este proyecto fue desarrollado como trabajo de graduación en la Facultad de Ingeniería, USAC.

## 👥 Autores

- **Rivaldo** - Desarrollo e implementación
- **Asesores USAC** - Supervisión académica

## 🙏 Agradecimientos

- Facultad de Ingeniería, USAC
- Coordinación de Química General
- Google por Gemini API
- Comunidad open source de Python/NLP

---

## 📞 Soporte

Para reportar bugs o solicitar features:
- Email: soporte@cococys.edu.gt
- Issues: GitHub Issues

**¡Sistema listo para deployment!** 🚀
