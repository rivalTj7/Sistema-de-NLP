"""
API REST Principal - Sistema COCOCYS
"""
import os
import sys
import logging
from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager

# Agregar shared al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from shared.config import Config
from api.routes import auth_bp, documents_bp, analyses_bp, reports_bp, admin_bp
from api.database import init_db, get_db_session


# Configurar logging
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format=Config.LOG_FORMAT,
    handlers=[
        logging.FileHandler(Config.LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def create_app():
    """Factory para crear la aplicación Flask"""
    app = Flask(__name__)
    
    # Configuración
    app.config['SECRET_KEY'] = Config.SECRET_KEY
    app.config['JWT_SECRET_KEY'] = Config.JWT_SECRET_KEY
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = Config.JWT_ACCESS_TOKEN_EXPIRES
    app.config['MAX_CONTENT_LENGTH'] = Config.MAX_UPLOAD_SIZE_BYTES
    app.config['UPLOAD_FOLDER'] = Config.UPLOAD_FOLDER
    app.config['OUTPUT_FOLDER'] = Config.OUTPUT_FOLDER
    
    # Habilitar CORS
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    
    # Inicializar JWT
    jwt = JWTManager(app)
    
    # Inicializar base de datos
    init_db()
    
    # Registrar blueprints
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(documents_bp, url_prefix='/api/documents')
    app.register_blueprint(analyses_bp, url_prefix='/api/analyses')
    app.register_blueprint(reports_bp, url_prefix='/api/reports')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')
    
    # Ruta raíz
    @app.route('/')
    def index():
        return jsonify({
            'name': 'Sistema COCOCYS API',
            'version': '1.0.0',
            'status': 'running',
            'endpoints': {
                'auth': '/api/auth',
                'documents': '/api/documents',
                'analyses': '/api/analyses',
                'reports': '/api/reports',
                'admin': '/api/admin'
            }
        })
    
    # Health check
    @app.route('/health')
    def health():
        try:
            # Verificar conexión a BD
            with get_db_session() as session:
                session.execute('SELECT 1')
            
            return jsonify({
                'status': 'healthy',
                'database': 'connected',
                'timestamp': datetime.utcnow().isoformat()
            }), 200
        except Exception as e:
            logger.error(f"Health check failed: {str(e)}")
            return jsonify({
                'status': 'unhealthy',
                'error': str(e)
            }), 500
    
    # Manejadores de errores
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({'error': 'Bad Request', 'message': str(error)}), 400
    
    @app.errorhandler(401)
    def unauthorized(error):
        return jsonify({'error': 'Unauthorized', 'message': 'Authentication required'}), 401
    
    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({'error': 'Forbidden', 'message': 'Insufficient permissions'}), 403
    
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Not Found', 'message': 'Resource not found'}), 404
    
    @app.errorhandler(413)
    def file_too_large(error):
        return jsonify({
            'error': 'File Too Large',
            'message': f'Maximum file size is {Config.MAX_UPLOAD_SIZE_MB}MB'
        }), 413
    
    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal server error: {str(error)}")
        return jsonify({'error': 'Internal Server Error', 'message': 'An unexpected error occurred'}), 500
    
    # JWT error handlers
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({'error': 'Token Expired', 'message': 'The token has expired'}), 401
    
    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return jsonify({'error': 'Invalid Token', 'message': 'Signature verification failed'}), 401
    
    @jwt.unauthorized_loader
    def unauthorized_callback(error):
        return jsonify({'error': 'Missing Token', 'message': 'Request does not contain an access token'}), 401
    
    logger.info("Flask application created successfully")
    return app


if __name__ == '__main__':
    from datetime import datetime
    
    app = create_app()
    
    # Ejecutar en modo desarrollo o producción
    if Config.FLASK_DEBUG:
        logger.info("Starting Flask app in DEBUG mode")
        app.run(host='0.0.0.0', port=5000, debug=True)
    else:
        logger.info("Starting Flask app in PRODUCTION mode")
        # En producción se debe usar gunicorn o similar
        app.run(host='0.0.0.0', port=5000, debug=False)
