"""
API Routes Package
"""
from .auth import auth_bp
from .documents import documents_bp
from .analyses import analyses_bp
from .reports import reports_bp
from .admin import admin_bp

__all__ = ['auth_bp', 'documents_bp', 'analyses_bp', 'reports_bp', 'admin_bp']
