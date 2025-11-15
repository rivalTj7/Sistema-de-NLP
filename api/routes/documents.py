"""
Rutas de documentos - Sistema COCOCYS
Endpoints para gestión de documentos
"""
import os
import uuid
import logging
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from shared.config import Config, allowed_file
from api.database import get_db_session, DocumentRepository, AnalysisRepository, AuditLogRepository
from worker.tasks import process_document

logger = logging.getLogger(__name__)

# Blueprint
documents_bp = Blueprint('documents', __name__)


@documents_bp.route('', methods=['POST'])
@jwt_required()
def upload_document():
    """
    Subir documento para análisis

    Multipart/form-data con:
    - file: archivo PDF o DOCX

    Returns:
        {
            "document_id": int,
            "job_id": str,
            "status": "queued",
            "message": "Document uploaded successfully"
        }
    """
    try:
        # Obtener usuario autenticado
        user_id = get_jwt_identity()

        # Validar que se envió un archivo
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400

        file = request.files['file']

        # Validar que tiene nombre
        if file.filename == '':
            return jsonify({'error': 'Empty filename'}), 400

        # Validar extensión
        if not allowed_file(file.filename):
            return jsonify({
                'error': 'Invalid file type',
                'message': f'Allowed types: {", ".join(Config.ALLOWED_EXTENSIONS)}'
            }), 400

        # Generar nombre único
        original_filename = secure_filename(file.filename)
        file_extension = original_filename.rsplit('.', 1)[1].lower()
        unique_filename = f"{uuid.uuid4()}.{file_extension}"

        # Guardar archivo
        file_path = os.path.join(Config.UPLOAD_FOLDER, unique_filename)
        file.save(file_path)

        # Obtener tamaño
        file_size = os.path.getsize(file_path)

        # Guardar en base de datos
        with get_db_session() as session:
            # Crear documento
            document_data = {
                'user_id': user_id,
                'filename': unique_filename,
                'original_filename': original_filename,
                'file_type': file_extension,
                'file_size': file_size,
                'file_path': file_path,
                'status': 'uploaded',
                'metadata': {
                    'upload_ip': request.remote_addr,
                    'upload_user_agent': request.user_agent.string
                }
            }

            document = DocumentRepository.create(session, document_data)
            document_id = document.id

            # Crear job de análisis
            job_id = str(uuid.uuid4())
            analysis_data = {
                'document_id': document_id,
                'job_id': job_id,
                'status': 'queued'
            }

            AnalysisRepository.create(session, analysis_data)

            # Audit log
            AuditLogRepository.create_log(
                session,
                user_id=user_id,
                action='document_upload',
                entity_type='document',
                entity_id=document_id,
                details={'filename': original_filename, 'size': file_size},
                ip_address=request.remote_addr,
                user_agent=request.user_agent.string
            )

            session.commit()

        # Encolar procesamiento asíncrono
        process_document.delay(document_id, job_id)

        logger.info(f"Document uploaded: {document_id} by user {user_id}")

        return jsonify({
            'document_id': document_id,
            'job_id': job_id,
            'status': 'queued',
            'message': 'Document uploaded successfully'
        }), 201

    except Exception as e:
        logger.error(f"Error uploading document: {str(e)}", exc_info=True)

        # Intentar eliminar archivo si falló
        try:
            if 'file_path' in locals() and os.path.exists(file_path):
                os.remove(file_path)
        except:
            pass

        return jsonify({'error': 'Upload failed', 'message': str(e)}), 500


@documents_bp.route('', methods=['GET'])
@jwt_required()
def list_documents():
    """
    Listar documentos del usuario actual

    Query params:
    - page: número de página (default: 1)
    - per_page: documentos por página (default: 10)
    - status: filtrar por estado (opcional)

    Returns:
        {
            "documents": [...],
            "total": int,
            "page": int,
            "per_page": int,
            "total_pages": int
        }
    """
    try:
        user_id = get_jwt_identity()

        # Parámetros de paginación
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 10, type=int), 100)
        status = request.args.get('status', None, type=str)

        with get_db_session() as session:
            # Obtener documentos del usuario
            documents = DocumentRepository.get_by_user(session, user_id)

            # Filtrar por status si se especifica
            if status:
                documents = [d for d in documents if d.status == status]

            # Paginación manual
            total = len(documents)
            total_pages = (total + per_page - 1) // per_page
            start = (page - 1) * per_page
            end = start + per_page

            documents_page = documents[start:end]

            # Convertir a dict
            documents_dict = []
            for doc in documents_page:
                doc_dict = {
                    'id': doc.id,
                    'uuid': str(doc.uuid),
                    'original_filename': doc.original_filename,
                    'file_type': doc.file_type,
                    'file_size': doc.file_size,
                    'upload_date': doc.upload_date.isoformat() if doc.upload_date else None,
                    'status': doc.status,
                    'word_count': doc.word_count,
                    'page_count': doc.page_count,
                    'requires_ocr': doc.requires_ocr
                }
                documents_dict.append(doc_dict)

            return jsonify({
                'documents': documents_dict,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': total_pages
            }), 200

    except Exception as e:
        logger.error(f"Error listing documents: {str(e)}")
        return jsonify({'error': 'Failed to list documents', 'message': str(e)}), 500


@documents_bp.route('/<int:document_id>', methods=['GET'])
@jwt_required()
def get_document(document_id):
    """
    Obtener detalles de un documento específico

    Returns:
        {
            "id": int,
            "uuid": str,
            "original_filename": str,
            "status": str,
            "upload_date": str,
            "word_count": int,
            "page_count": int,
            "analysis": {...} o null
        }
    """
    try:
        user_id = get_jwt_identity()

        with get_db_session() as session:
            document = DocumentRepository.get_by_id(session, document_id)

            if not document:
                return jsonify({'error': 'Document not found'}), 404

            # Verificar que el documento pertenezca al usuario
            if document.user_id != user_id:
                return jsonify({'error': 'Unauthorized access'}), 403

            # Obtener análisis asociado
            analysis = session.query(AnalysisRepository.model).filter_by(
                document_id=document_id
            ).first()

            analysis_dict = None
            if analysis:
                analysis_dict = {
                    'id': analysis.id,
                    'job_id': analysis.job_id,
                    'status': analysis.status,
                    'started_at': analysis.started_at.isoformat() if analysis.started_at else None,
                    'completed_at': analysis.completed_at.isoformat() if analysis.completed_at else None,
                    'processing_time_seconds': analysis.processing_time_seconds,
                    'scores': {
                        'completeness': analysis.score_completeness,
                        'relevance': analysis.score_relevance,
                        'depth': analysis.score_depth,
                        'global': analysis.score_global
                    } if analysis.score_global else None,
                    'error_message': analysis.error_message
                }

            document_dict = {
                'id': document.id,
                'uuid': str(document.uuid),
                'original_filename': document.original_filename,
                'file_type': document.file_type,
                'file_size': document.file_size,
                'upload_date': document.upload_date.isoformat() if document.upload_date else None,
                'status': document.status,
                'word_count': document.word_count,
                'page_count': document.page_count,
                'requires_ocr': document.requires_ocr,
                'analysis': analysis_dict
            }

            return jsonify(document_dict), 200

    except Exception as e:
        logger.error(f"Error getting document: {str(e)}")
        return jsonify({'error': 'Failed to get document', 'message': str(e)}), 500


@documents_bp.route('/<int:document_id>', methods=['DELETE'])
@jwt_required()
def delete_document(document_id):
    """
    Eliminar documento (y análisis asociados)

    Returns:
        {"message": "Document deleted successfully"}
    """
    try:
        user_id = get_jwt_identity()

        with get_db_session() as session:
            document = DocumentRepository.get_by_id(session, document_id)

            if not document:
                return jsonify({'error': 'Document not found'}), 404

            # Verificar que el documento pertenezca al usuario
            if document.user_id != user_id:
                return jsonify({'error': 'Unauthorized access'}), 403

            # Eliminar archivo físico
            try:
                if os.path.exists(document.file_path):
                    os.remove(document.file_path)
            except Exception as e:
                logger.warning(f"Failed to delete file {document.file_path}: {str(e)}")

            # Eliminar de BD (cascade eliminará analyses y reports)
            session.delete(document)

            # Audit log
            AuditLogRepository.create_log(
                session,
                user_id=user_id,
                action='document_delete',
                entity_type='document',
                entity_id=document_id,
                details={'filename': document.original_filename},
                ip_address=request.remote_addr,
                user_agent=request.user_agent.string
            )

            session.commit()

            logger.info(f"Document deleted: {document_id} by user {user_id}")

            return jsonify({'message': 'Document deleted successfully'}), 200

    except Exception as e:
        logger.error(f"Error deleting document: {str(e)}")
        return jsonify({'error': 'Failed to delete document', 'message': str(e)}), 500


@documents_bp.route('/<int:document_id>/reprocess', methods=['POST'])
@jwt_required()
def reprocess_document(document_id):
    """
    Re-procesar documento (crear nuevo análisis)

    Returns:
        {
            "job_id": str,
            "status": "queued",
            "message": "Document queued for reprocessing"
        }
    """
    try:
        user_id = get_jwt_identity()

        with get_db_session() as session:
            document = DocumentRepository.get_by_id(session, document_id)

            if not document:
                return jsonify({'error': 'Document not found'}), 404

            # Verificar que el documento pertenezca al usuario
            if document.user_id != user_id:
                return jsonify({'error': 'Unauthorized access'}), 403

            # Crear nuevo job de análisis
            job_id = str(uuid.uuid4())
            analysis_data = {
                'document_id': document_id,
                'job_id': job_id,
                'status': 'queued'
            }

            AnalysisRepository.create(session, analysis_data)

            # Actualizar status del documento
            document.status = 'queued'

            # Audit log
            AuditLogRepository.create_log(
                session,
                user_id=user_id,
                action='document_reprocess',
                entity_type='document',
                entity_id=document_id,
                details={'job_id': job_id},
                ip_address=request.remote_addr,
                user_agent=request.user_agent.string
            )

            session.commit()

        # Encolar procesamiento
        process_document.delay(document_id, job_id)

        logger.info(f"Document queued for reprocessing: {document_id}")

        return jsonify({
            'job_id': job_id,
            'status': 'queued',
            'message': 'Document queued for reprocessing'
        }), 201

    except Exception as e:
        logger.error(f"Error reprocessing document: {str(e)}")
        return jsonify({'error': 'Failed to reprocess document', 'message': str(e)}), 500
