"""
Rutas de análisis - Sistema COCOCYS
Endpoints para consultar estado y resultados de análisis
"""
import os
import logging
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from api.database import get_db_session, AnalysisRepository, DocumentRepository
from worker.tasks import celery_app

logger = logging.getLogger(__name__)

# Blueprint
analyses_bp = Blueprint('analyses', __name__)


@analyses_bp.route('/<job_id>', methods=['GET'])
@jwt_required()
def get_analysis_status(job_id):
    """
    Consultar estado de un análisis

    Args:
        job_id: UUID del job

    Returns:
        {
            "job_id": str,
            "status": "queued" | "processing" | "completed" | "failed",
            "progress": int (0-100),
            "message": str,
            "started_at": str,
            "completed_at": str,
            "processing_time": float,
            "results": {...} si completed
        }
    """
    try:
        user_id = get_jwt_identity()

        with get_db_session() as session:
            analysis = AnalysisRepository.get_by_job_id(session, job_id)

            if not analysis:
                return jsonify({'error': 'Analysis not found'}), 404

            # Verificar que el análisis pertenezca al usuario
            document = DocumentRepository.get_by_id(session, analysis.document_id)
            if not document or document.user_id != user_id:
                return jsonify({'error': 'Unauthorized access'}), 403

            # Información básica
            response = {
                'job_id': analysis.job_id,
                'status': analysis.status,
                'document_id': analysis.document_id,
                'started_at': analysis.started_at.isoformat() if analysis.started_at else None,
                'completed_at': analysis.completed_at.isoformat() if analysis.completed_at else None,
                'processing_time_seconds': analysis.processing_time_seconds
            }

            # Si está en progreso, obtener estado de Celery
            if analysis.status == 'processing' or analysis.status == 'queued':
                try:
                    # Buscar task en Celery
                    # Nota: necesitamos el task_id, que no está almacenado actualmente
                    # Por ahora devolvemos estado basado en DB
                    response['progress'] = 50 if analysis.status == 'processing' else 0
                    response['message'] = 'Processing document...' if analysis.status == 'processing' else 'Queued for processing'
                except Exception as e:
                    logger.warning(f"Could not get Celery task status: {str(e)}")
                    response['progress'] = 0
                    response['message'] = f'Status: {analysis.status}'

            # Si completado, incluir resultados
            elif analysis.status == 'completed':
                response['progress'] = 100
                response['message'] = 'Analysis completed successfully'
                response['results'] = {
                    'scores': {
                        'completeness': analysis.score_completeness,
                        'relevance': analysis.score_relevance,
                        'depth': analysis.score_depth,
                        'global': analysis.score_global
                    },
                    'interpretation': _get_score_interpretation(analysis.score_global),
                    'sections_detected': analysis.sections_detected,
                    'sections_scores': analysis.sections_scores,
                    'feedback_text': analysis.feedback_text,
                    'recommendations': analysis.recommendations
                }

            # Si falló, incluir error
            elif analysis.status == 'failed':
                response['progress'] = 0
                response['message'] = 'Analysis failed'
                response['error_message'] = analysis.error_message

            return jsonify(response), 200

    except Exception as e:
        logger.error(f"Error getting analysis status: {str(e)}")
        return jsonify({'error': 'Failed to get analysis status', 'message': str(e)}), 500


@analyses_bp.route('/<int:analysis_id>', methods=['GET'])
@jwt_required()
def get_analysis_by_id(analysis_id):
    """
    Obtener análisis completo por ID

    Returns:
        {
            "id": int,
            "job_id": str,
            "document_id": int,
            "status": str,
            "results": {...}
        }
    """
    try:
        user_id = get_jwt_identity()

        with get_db_session() as session:
            analysis = AnalysisRepository.get_by_id(session, analysis_id)

            if not analysis:
                return jsonify({'error': 'Analysis not found'}), 404

            # Verificar que el análisis pertenezca al usuario
            document = DocumentRepository.get_by_id(session, analysis.document_id)
            if not document or document.user_id != user_id:
                return jsonify({'error': 'Unauthorized access'}), 403

            response = {
                'id': analysis.id,
                'job_id': analysis.job_id,
                'document_id': analysis.document_id,
                'document_filename': document.original_filename,
                'status': analysis.status,
                'started_at': analysis.started_at.isoformat() if analysis.started_at else None,
                'completed_at': analysis.completed_at.isoformat() if analysis.completed_at else None,
                'processing_time_seconds': analysis.processing_time_seconds,
                'created_at': analysis.created_at.isoformat() if analysis.created_at else None
            }

            if analysis.status == 'completed':
                response['results'] = {
                    'scores': {
                        'completeness': analysis.score_completeness,
                        'relevance': analysis.score_relevance,
                        'depth': analysis.score_depth,
                        'global': analysis.score_global
                    },
                    'interpretation': _get_score_interpretation(analysis.score_global),
                    'sections_detected': analysis.sections_detected,
                    'sections_scores': analysis.sections_scores,
                    'feedback_text': analysis.feedback_text,
                    'recommendations': analysis.recommendations
                }
            elif analysis.status == 'failed':
                response['error_message'] = analysis.error_message

            return jsonify(response), 200

    except Exception as e:
        logger.error(f"Error getting analysis: {str(e)}")
        return jsonify({'error': 'Failed to get analysis', 'message': str(e)}), 500


@analyses_bp.route('/document/<int:document_id>', methods=['GET'])
@jwt_required()
def get_document_analyses(document_id):
    """
    Obtener todos los análisis de un documento

    Returns:
        {
            "document_id": int,
            "analyses": [...]
        }
    """
    try:
        user_id = get_jwt_identity()

        with get_db_session() as session:
            # Verificar que el documento pertenezca al usuario
            document = DocumentRepository.get_by_id(session, document_id)
            if not document:
                return jsonify({'error': 'Document not found'}), 404

            if document.user_id != user_id:
                return jsonify({'error': 'Unauthorized access'}), 403

            # Obtener todos los análisis del documento
            from api.database import Analysis
            analyses = session.query(Analysis).filter_by(document_id=document_id).order_by(
                Analysis.created_at.desc()
            ).all()

            analyses_list = []
            for analysis in analyses:
                analysis_dict = {
                    'id': analysis.id,
                    'job_id': analysis.job_id,
                    'status': analysis.status,
                    'started_at': analysis.started_at.isoformat() if analysis.started_at else None,
                    'completed_at': analysis.completed_at.isoformat() if analysis.completed_at else None,
                    'processing_time_seconds': analysis.processing_time_seconds,
                    'created_at': analysis.created_at.isoformat() if analysis.created_at else None
                }

                if analysis.status == 'completed':
                    analysis_dict['scores'] = {
                        'completeness': analysis.score_completeness,
                        'relevance': analysis.score_relevance,
                        'depth': analysis.score_depth,
                        'global': analysis.score_global
                    }
                    analysis_dict['interpretation'] = _get_score_interpretation(analysis.score_global)

                analyses_list.append(analysis_dict)

            return jsonify({
                'document_id': document_id,
                'document_filename': document.original_filename,
                'total_analyses': len(analyses_list),
                'analyses': analyses_list
            }), 200

    except Exception as e:
        logger.error(f"Error getting document analyses: {str(e)}")
        return jsonify({'error': 'Failed to get analyses', 'message': str(e)}), 500


@analyses_bp.route('/recent', methods=['GET'])
@jwt_required()
def get_recent_analyses():
    """
    Obtener análisis recientes del usuario

    Query params:
    - limit: número máximo de análisis (default: 10, max: 50)
    - status: filtrar por estado (opcional)

    Returns:
        {
            "analyses": [...],
            "total": int
        }
    """
    try:
        user_id = get_jwt_identity()
        limit = min(request.args.get('limit', 10, type=int), 50)
        status_filter = request.args.get('status', None, type=str)

        with get_db_session() as session:
            # Obtener documentos del usuario
            from api.database import Analysis, Document

            query = session.query(Analysis).join(Document).filter(
                Document.user_id == user_id
            )

            if status_filter:
                query = query.filter(Analysis.status == status_filter)

            analyses = query.order_by(Analysis.created_at.desc()).limit(limit).all()

            analyses_list = []
            for analysis in analyses:
                document = DocumentRepository.get_by_id(session, analysis.document_id)

                analysis_dict = {
                    'id': analysis.id,
                    'job_id': analysis.job_id,
                    'document_id': analysis.document_id,
                    'document_filename': document.original_filename if document else 'Unknown',
                    'status': analysis.status,
                    'started_at': analysis.started_at.isoformat() if analysis.started_at else None,
                    'completed_at': analysis.completed_at.isoformat() if analysis.completed_at else None,
                    'processing_time_seconds': analysis.processing_time_seconds,
                    'created_at': analysis.created_at.isoformat() if analysis.created_at else None
                }

                if analysis.status == 'completed':
                    analysis_dict['scores'] = {
                        'global': analysis.score_global
                    }
                    analysis_dict['interpretation'] = _get_score_interpretation(analysis.score_global)

                analyses_list.append(analysis_dict)

            return jsonify({
                'analyses': analyses_list,
                'total': len(analyses_list)
            }), 200

    except Exception as e:
        logger.error(f"Error getting recent analyses: {str(e)}")
        return jsonify({'error': 'Failed to get recent analyses', 'message': str(e)}), 500


@analyses_bp.route('/statistics', methods=['GET'])
@jwt_required()
def get_user_statistics():
    """
    Obtener estadísticas de análisis del usuario

    Returns:
        {
            "total_documents": int,
            "total_analyses": int,
            "completed_analyses": int,
            "failed_analyses": int,
            "average_score": float,
            "score_distribution": {...}
        }
    """
    try:
        user_id = get_jwt_identity()

        with get_db_session() as session:
            from api.database import Analysis, Document

            # Total de documentos
            total_documents = session.query(Document).filter_by(user_id=user_id).count()

            # Análisis del usuario
            analyses = session.query(Analysis).join(Document).filter(
                Document.user_id == user_id
            ).all()

            total_analyses = len(analyses)
            completed_analyses = len([a for a in analyses if a.status == 'completed'])
            failed_analyses = len([a for a in analyses if a.status == 'failed'])

            # Calcular promedio de scores
            scores = [a.score_global for a in analyses if a.status == 'completed' and a.score_global]
            average_score = sum(scores) / len(scores) if scores else 0

            # Distribución de scores
            score_distribution = {
                'excellent': len([s for s in scores if 85 <= s <= 100]),
                'good': len([s for s in scores if 70 <= s < 85]),
                'acceptable': len([s for s in scores if 55 <= s < 70]),
                'insufficient': len([s for s in scores if s < 55])
            }

            return jsonify({
                'total_documents': total_documents,
                'total_analyses': total_analyses,
                'completed_analyses': completed_analyses,
                'failed_analyses': failed_analyses,
                'processing_analyses': total_analyses - completed_analyses - failed_analyses,
                'average_score': round(average_score, 2),
                'score_distribution': score_distribution
            }), 200

    except Exception as e:
        logger.error(f"Error getting statistics: {str(e)}")
        return jsonify({'error': 'Failed to get statistics', 'message': str(e)}), 500


def _get_score_interpretation(score):
    """Helper para interpretar puntaje"""
    if score is None:
        return 'Indefinido'
    if 85 <= score <= 100:
        return 'Excelente'
    elif 70 <= score < 85:
        return 'Bueno'
    elif 55 <= score < 70:
        return 'Aceptable'
    else:
        return 'Insuficiente'
