"""
Admin Routes - Gestión de criterios COCOCYS y administración
"""
import os
import sys
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from functools import wraps

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from api.database import (
    get_db_session, CriterionRepository, UserRepository,
    get_system_statistics, get_user_statistics
)

admin_bp = Blueprint('admin', __name__)


def admin_required(fn):
    """Decorator para verificar que usuario es admin"""
    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        jwt_data = get_jwt()
        if jwt_data.get('role') != 'admin':
            return jsonify({'error': 'Admin access required'}), 403
        return fn(*args, **kwargs)
    return wrapper


@admin_bp.route('/criteria', methods=['GET'])
@jwt_required()
def list_criteria():
    """Listar todos los criterios COCOCYS"""
    try:
        level = request.args.get('level', type=int)
        
        with get_db_session() as session:
            if level:
                criteria = CriterionRepository.get_by_level(session, level)
            else:
                from api.database import CococysCriterion
                criteria = session.query(CococysCriterion)\
                    .filter(CococysCriterion.is_active == True)\
                    .all()
            
            return jsonify({
                'criteria': [c.to_dict() for c in criteria],
                'total': len(criteria)
            }), 200
            
    except Exception as e:
        return jsonify({'error': 'Failed to list criteria', 'message': str(e)}), 500


@admin_bp.route('/criteria', methods=['POST'])
@admin_required
def create_criterion():
    """Crear nuevo criterio COCOCYS (solo admin)"""
    try:
        data = request.get_json()
        
        required_fields = ['category', 'level', 'code', 'title', 'description']
        for field in required_fields:
            if not data or not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400
        
        # Validar level
        if data['level'] not in [1, 2, 3]:
            return jsonify({'error': 'Level must be 1, 2, or 3'}), 400
        
        with get_db_session() as session:
            # Verificar que code no exista
            existing = CriterionRepository.get_by_code(session, data['code'])
            if existing:
                return jsonify({'error': 'Code already exists'}), 409
            
            # Crear criterio (embedding se generará después con worker)
            criterion_data = {
                'category': data['category'],
                'level': data['level'],
                'code': data['code'],
                'title': data['title'],
                'description': data['description'],
                'weight': data.get('weight', 1.0),
                'is_active': data.get('is_active', True)
            }
            
            criterion = CriterionRepository.create(session, criterion_data)
            
            return jsonify({
                'message': 'Criterion created successfully',
                'criterion': criterion.to_dict()
            }), 201
            
    except Exception as e:
        return jsonify({'error': 'Failed to create criterion', 'message': str(e)}), 500


@admin_bp.route('/criteria/<int:criterion_id>', methods=['PUT'])
@admin_required
def update_criterion(criterion_id):
    """Actualizar criterio existente (solo admin)"""
    try:
        data = request.get_json()
        
        with get_db_session() as session:
            criterion = CriterionRepository.get_by_id(session, criterion_id)
            
            if not criterion:
                return jsonify({'error': 'Criterion not found'}), 404
            
            # Actualizar campos
            if 'category' in data:
                criterion.category = data['category']
            if 'title' in data:
                criterion.title = data['title']
            if 'description' in data:
                criterion.description = data['description']
            if 'weight' in data:
                criterion.weight = data['weight']
            if 'is_active' in data:
                criterion.is_active = data['is_active']
            
            session.flush()
            
            return jsonify({
                'message': 'Criterion updated successfully',
                'criterion': criterion.to_dict()
            }), 200
            
    except Exception as e:
        return jsonify({'error': 'Failed to update criterion', 'message': str(e)}), 500


@admin_bp.route('/criteria/<int:criterion_id>', methods=['DELETE'])
@admin_required
def delete_criterion(criterion_id):
    """Eliminar criterio (solo admin)"""
    try:
        with get_db_session() as session:
            criterion = CriterionRepository.get_by_id(session, criterion_id)
            
            if not criterion:
                return jsonify({'error': 'Criterion not found'}), 404
            
            # Soft delete (marcar como inactivo)
            criterion.is_active = False
            session.flush()
            
            return jsonify({'message': 'Criterion deleted successfully'}), 200
            
    except Exception as e:
        return jsonify({'error': 'Failed to delete criterion', 'message': str(e)}), 500


@admin_bp.route('/statistics', methods=['GET'])
@admin_required
def get_statistics():
    """Obtener estadísticas del sistema (solo admin)"""
    try:
        with get_db_session() as session:
            stats = get_system_statistics(session)
            
            return jsonify(stats), 200
            
    except Exception as e:
        return jsonify({'error': 'Failed to get statistics', 'message': str(e)}), 500


@admin_bp.route('/users', methods=['GET'])
@admin_required
def list_users():
    """Listar todos los usuarios (solo admin)"""
    try:
        with get_db_session() as session:
            from api.database import User
            users = session.query(User).all()
            
            return jsonify({
                'users': [u.to_dict() for u in users],
                'total': len(users)
            }), 200
            
    except Exception as e:
        return jsonify({'error': 'Failed to list users', 'message': str(e)}), 500


@admin_bp.route('/users/<int:user_id>/statistics', methods=['GET'])
@admin_required
def get_user_statistics(user_id):
    """Obtener estadísticas de un usuario específico (solo admin)"""
    try:
        with get_db_session() as session:
            stats = get_user_statistics(session, user_id)
            
            if not stats:
                return jsonify({'error': 'User not found'}), 404
            
            return jsonify(stats), 200
            
    except Exception as e:
        return jsonify({'error': 'Failed to get user statistics', 'message': str(e)}), 500
