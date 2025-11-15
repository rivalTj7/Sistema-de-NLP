"""
Authentication Routes
Sistema COCOCYS - Manejo de login, registro, JWT
"""
import os
import sys
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token, jwt_required, get_jwt_identity, get_jwt
)
import bcrypt

# Agregar shared al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from api.database import (
    get_db_session, UserRepository, AuditLogRepository, User
)
from shared.config import Config

# Crear blueprint
auth_bp = Blueprint('auth', __name__)


def hash_password(password: str) -> str:
    """Genera hash de password con bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def verify_password(password: str, hashed: str) -> bool:
    """Verifica password contra hash"""
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Login de usuario
    ---
    POST /api/auth/login
    Body: {"username": "admin", "password": "admin123"}
    Returns: {"access_token": "...", "user": {...}}
    """
    try:
        data = request.get_json()
        
        # Validar datos
        if not data or not data.get('username') or not data.get('password'):
            return jsonify({'error': 'Username and password required'}), 400
        
        username = data['username']
        password = data['password']
        
        with get_db_session() as session:
            # Buscar usuario
            user = UserRepository.get_by_username(session, username)
            
            if not user:
                # Log intento fallido
                AuditLogRepository.create_log(
                    session, None, 'login_failed',
                    details={'username': username, 'reason': 'user_not_found'},
                    ip_address=request.remote_addr,
                    user_agent=request.user_agent.string
                )
                return jsonify({'error': 'Invalid credentials'}), 401
            
            # Verificar password
            if not verify_password(password, user.password_hash):
                # Log intento fallido
                AuditLogRepository.create_log(
                    session, user.id, 'login_failed',
                    details={'reason': 'invalid_password'},
                    ip_address=request.remote_addr,
                    user_agent=request.user_agent.string
                )
                return jsonify({'error': 'Invalid credentials'}), 401
            
            # Verificar que usuario esté activo
            if not user.is_active:
                return jsonify({'error': 'Account is disabled'}), 403
            
            # Generar token JWT
            access_token = create_access_token(
                identity=user.id,
                additional_claims={
                    'username': user.username,
                    'role': user.role
                }
            )
            
            # Actualizar last_login
            UserRepository.update_last_login(session, user.id)
            
            # Log login exitoso
            AuditLogRepository.create_log(
                session, user.id, 'login_success',
                ip_address=request.remote_addr,
                user_agent=request.user_agent.string
            )
            
            return jsonify({
                'access_token': access_token,
                'token_type': 'Bearer',
                'user': user.to_dict()
            }), 200
            
    except Exception as e:
        return jsonify({'error': 'Login failed', 'message': str(e)}), 500


@auth_bp.route('/register', methods=['POST'])
def register():
    """
    Registro de nuevo usuario
    ---
    POST /api/auth/register
    Body: {
        "username": "estudiante1",
        "email": "estudiante1@usac.edu.gt",
        "password": "password123",
        "full_name": "Juan Pérez",
        "role": "student"
    }
    Returns: {"user": {...}, "message": "User created successfully"}
    """
    try:
        data = request.get_json()
        
        # Validar datos requeridos
        required_fields = ['username', 'email', 'password']
        for field in required_fields:
            if not data or not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400
        
        username = data['username']
        email = data['email']
        password = data['password']
        full_name = data.get('full_name')
        role = data.get('role', 'student')
        
        # Validar role
        if role not in ['student', 'teacher', 'admin']:
            return jsonify({'error': 'Invalid role'}), 400
        
        # Validar longitud de password
        if len(password) < 6:
            return jsonify({'error': 'Password must be at least 6 characters'}), 400
        
        with get_db_session() as session:
            # Verificar que username no exista
            existing_user = UserRepository.get_by_username(session, username)
            if existing_user:
                return jsonify({'error': 'Username already exists'}), 409
            
            # Verificar que email no exista
            existing_email = UserRepository.get_by_email(session, email)
            if existing_email:
                return jsonify({'error': 'Email already exists'}), 409
            
            # Crear usuario
            user_data = {
                'username': username,
                'email': email,
                'password_hash': hash_password(password),
                'full_name': full_name,
                'role': role,
                'is_active': True
            }
            
            user = UserRepository.create(session, user_data)
            
            # Log registro
            AuditLogRepository.create_log(
                session, user.id, 'user_registered',
                entity_type='user', entity_id=user.id,
                ip_address=request.remote_addr,
                user_agent=request.user_agent.string
            )
            
            return jsonify({
                'user': user.to_dict(),
                'message': 'User created successfully'
            }), 201
            
    except Exception as e:
        return jsonify({'error': 'Registration failed', 'message': str(e)}), 500


@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """
    Obtener información del usuario actual
    ---
    GET /api/auth/me
    Headers: Authorization: Bearer <token>
    Returns: {"user": {...}}
    """
    try:
        user_id = get_jwt_identity()
        
        with get_db_session() as session:
            user = UserRepository.get_by_id(session, user_id)
            
            if not user:
                return jsonify({'error': 'User not found'}), 404
            
            return jsonify({'user': user.to_dict()}), 200
            
    except Exception as e:
        return jsonify({'error': 'Failed to get user info', 'message': str(e)}), 500


@auth_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    """
    Cambiar password del usuario actual
    ---
    POST /api/auth/change-password
    Headers: Authorization: Bearer <token>
    Body: {"current_password": "...", "new_password": "..."}
    Returns: {"message": "Password changed successfully"}
    """
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        # Validar datos
        if not data or not data.get('current_password') or not data.get('new_password'):
            return jsonify({'error': 'Current and new password required'}), 400
        
        current_password = data['current_password']
        new_password = data['new_password']
        
        # Validar longitud de nuevo password
        if len(new_password) < 6:
            return jsonify({'error': 'New password must be at least 6 characters'}), 400
        
        with get_db_session() as session:
            user = UserRepository.get_by_id(session, user_id)
            
            if not user:
                return jsonify({'error': 'User not found'}), 404
            
            # Verificar password actual
            if not verify_password(current_password, user.password_hash):
                return jsonify({'error': 'Current password is incorrect'}), 401
            
            # Actualizar password
            user.password_hash = hash_password(new_password)
            session.flush()
            
            # Log cambio de password
            AuditLogRepository.create_log(
                session, user.id, 'password_changed',
                ip_address=request.remote_addr,
                user_agent=request.user_agent.string
            )
            
            return jsonify({'message': 'Password changed successfully'}), 200
            
    except Exception as e:
        return jsonify({'error': 'Failed to change password', 'message': str(e)}), 500


@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """
    Logout (invalidar token - requiere implementación de blacklist en producción)
    ---
    POST /api/auth/logout
    Headers: Authorization: Bearer <token>
    Returns: {"message": "Logged out successfully"}
    """
    try:
        user_id = get_jwt_identity()
        
        with get_db_session() as session:
            # Log logout
            AuditLogRepository.create_log(
                session, user_id, 'logout',
                ip_address=request.remote_addr,
                user_agent=request.user_agent.string
            )
        
        # En producción, agregar token a blacklist en Redis
        # jti = get_jwt()['jti']
        # redis_client.setex(f"blacklist:{jti}", Config.JWT_ACCESS_TOKEN_EXPIRES, "true")
        
        return jsonify({'message': 'Logged out successfully'}), 200
        
    except Exception as e:
        return jsonify({'error': 'Logout failed', 'message': str(e)}), 500


@auth_bp.route('/validate', methods=['GET'])
@jwt_required()
def validate_token():
    """
    Validar que el token JWT sea válido
    ---
    GET /api/auth/validate
    Headers: Authorization: Bearer <token>
    Returns: {"valid": true, "user_id": 123}
    """
    try:
        user_id = get_jwt_identity()
        jwt_data = get_jwt()
        
        return jsonify({
            'valid': True,
            'user_id': user_id,
            'username': jwt_data.get('username'),
            'role': jwt_data.get('role')
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Token validation failed', 'message': str(e)}), 500
