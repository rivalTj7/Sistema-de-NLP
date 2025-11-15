"""
Reports Routes - Descarga de reportes generados
"""
import os
import sys
from flask import Blueprint, request, jsonify, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from api.database import (
    get_db_session, AnalysisRepository, DocumentRepository, Report
)
from shared.config import Config

reports_bp = Blueprint('reports', __name__)


@reports_bp.route('/<int:analysis_id>', methods=['GET'])
@jwt_required()
def download_report(analysis_id):
    """
    Descarga reporte generado
    
    Query params:
        format: pdf, html, docx (default: pdf)
    """
    try:
        user_id = get_jwt_identity()
        format = request.args.get('format', 'pdf').lower()
        
        if format not in ['pdf', 'html', 'docx']:
            return jsonify({'error': 'Invalid format. Use: pdf, html, or docx'}), 400
        
        with get_db_session() as session:
            # Obtener análisis
            analysis = AnalysisRepository.get_by_id(session, analysis_id)
            
            if not analysis:
                return jsonify({'error': 'Analysis not found'}), 404
            
            # Verificar pertenencia
            document = DocumentRepository.get_by_id(session, analysis.document_id)
            if document.user_id != user_id:
                return jsonify({'error': 'Unauthorized'}), 403
            
            # Verificar que análisis esté completado
            if analysis.status != 'completed':
                return jsonify({
                    'error': 'Analysis not completed yet',
                    'status': analysis.status
                }), 400
            
            # Buscar reporte existente
            report = session.query(Report)\
                .filter(Report.analysis_id == analysis_id, Report.format == format)\
                .first()
            
            # Si no existe, generar
            if not report:
                from worker.tasks import generate_report
                
                # Encolar generación de reporte
                task = generate_report.delay(analysis_id, format)
                
                return jsonify({
                    'message': 'Report generation in progress',
                    'task_id': task.id
                }), 202
            
            # Enviar archivo
            if os.path.exists(report.file_path):
                return send_file(
                    report.file_path,
                    as_attachment=True,
                    download_name=f"reporte_{analysis_id}.{format}"
                )
            else:
                return jsonify({'error': 'Report file not found'}), 404
                
    except Exception as e:
        return jsonify({'error': 'Failed to download report', 'message': str(e)}), 500


@reports_bp.route('/<int:analysis_id>/preview', methods=['GET'])
@jwt_required()
def preview_report(analysis_id):
    """Vista previa de reporte en formato JSON"""
    try:
        user_id = get_jwt_identity()
        
        with get_db_session() as session:
            analysis = AnalysisRepository.get_by_id(session, analysis_id)
            
            if not analysis:
                return jsonify({'error': 'Analysis not found'}), 404
            
            document = DocumentRepository.get_by_id(session, analysis.document_id)
            if document.user_id != user_id:
                return jsonify({'error': 'Unauthorized'}), 403
            
            if analysis.status != 'completed':
                return jsonify({
                    'error': 'Analysis not completed',
                    'status': analysis.status
                }), 400
            
            # Retornar datos del análisis para preview
            return jsonify({
                'analysis_id': analysis.id,
                'document': document.to_dict(),
                'scores': {
                    'completeness': analysis.score_completeness,
                    'relevance': analysis.score_relevance,
                    'depth': analysis.score_depth,
                    'global': analysis.score_global
                },
                'sections': analysis.sections_detected,
                'feedback': analysis.feedback_text,
                'recommendations': analysis.recommendations,
                'completed_at': analysis.completed_at.isoformat() if analysis.completed_at else None
            }), 200
            
    except Exception as e:
        return jsonify({'error': 'Failed to preview report', 'message': str(e)}), 500
