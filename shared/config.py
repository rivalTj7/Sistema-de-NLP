"""
Configuración compartida del sistema COCOCYS
"""
import os
from pathlib import Path


class Config:
    """Configuración base del sistema"""
    
    # Paths
    BASE_DIR = Path(__file__).parent.parent
    UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER', './data/uploads')
    OUTPUT_FOLDER = os.getenv('OUTPUT_FOLDER', './data/outputs')
    MODEL_CACHE = os.getenv('MODEL_CACHE', './data/models')
    
    # Base de datos
    DATABASE_URL = os.getenv(
        'DATABASE_URL',
        'postgresql://cococys_user:cococys_pass_2024@localhost:5432/cococys'
    )
    
    # Redis
    REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    
    # Celery
    CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', REDIS_URL)
    CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', REDIS_URL)
    
    # API Keys
    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
    
    # Seguridad
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', SECRET_KEY)
    JWT_ACCESS_TOKEN_EXPIRES = 86400  # 24 horas en segundos
    
    # Límites
    MAX_UPLOAD_SIZE_MB = int(os.getenv('MAX_UPLOAD_SIZE_MB', 50))
    MAX_UPLOAD_SIZE_BYTES = MAX_UPLOAD_SIZE_MB * 1024 * 1024
    MAX_CONCURRENT_JOBS = int(os.getenv('MAX_CONCURRENT_JOBS', 10))
    RATE_LIMIT_PER_MINUTE = int(os.getenv('RATE_LIMIT_PER_MINUTE', 60))
    
    # Formatos soportados
    ALLOWED_EXTENSIONS = {'pdf', 'docx'}
    
    # Modelos NLP
    EMBEDDING_MODEL = os.getenv(
        'EMBEDDING_MODEL',
        'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
    )
    SPACY_MODEL = os.getenv('SPACY_MODEL', 'es_core_news_lg')
    
    # Configuración Gemini
    GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-1.5-pro')
    GEMINI_TEMPERATURE = float(os.getenv('GEMINI_TEMPERATURE', 0.3))
    GEMINI_MAX_OUTPUT_TOKENS = int(os.getenv('GEMINI_MAX_OUTPUT_TOKENS', 2048))
    
    # Procesamiento de texto
    TEXT_CHUNK_SIZE = 200  # palabras
    TEXT_CHUNK_OVERLAP = 50  # palabras
    SIMILARITY_THRESHOLD = 0.70
    TOP_K_CRITERIA = 5
    
    # OCR
    TESSERACT_LANG = 'spa'
    OCR_DPI = 300
    
    # Logs
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', './logs/cococys.log')
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # Flask
    FLASK_ENV = os.getenv('FLASK_ENV', 'production')
    FLASK_DEBUG = os.getenv('FLASK_DEBUG', '0') == '1'
    
    @staticmethod
    def init_app(app=None):
        """Inicializa directorios necesarios"""
        os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
        os.makedirs(Config.OUTPUT_FOLDER, exist_ok=True)
        os.makedirs(Config.MODEL_CACHE, exist_ok=True)
        os.makedirs(os.path.dirname(Config.LOG_FILE), exist_ok=True)


def get_database_connection():
    """Retorna string de conexión a la base de datos"""
    return Config.DATABASE_URL


def get_redis_connection():
    """Retorna string de conexión a Redis"""
    return Config.REDIS_URL


def allowed_file(filename: str) -> bool:
    """Verifica si un archivo tiene extensión permitida"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS


# Inicializar directorios al importar el módulo
Config.init_app()
