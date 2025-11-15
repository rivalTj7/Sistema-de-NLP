"""
Celery Tasks - Orquestador de procesamiento
Sistema COCOCYS
"""
import os
import sys
import logging
from datetime import datetime
from celery import Celery

# Agregar paths
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from shared.config import Config
from api.database import (
    get_db_session, DocumentRepository, AnalysisRepository
)
from worker.processors.ingestion import DocumentIngestion
from worker.processors.nlp_analyzer import NLPAnalyzer
from worker.processors.section_detector import SectionDetector
from worker.processors.evaluator import CococysEvaluator
from worker.processors.feedback_generator import FeedbackGenerator

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Inicializar Celery
celery_app = Celery(
    'cococys_worker',
    broker=Config.CELERY_BROKER_URL,
    backend=Config.CELERY_RESULT_BACKEND
)

# Configuración de Celery
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=600,  # 10 minutos máximo
    task_soft_time_limit=540,  # 9 minutos soft limit
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=50
)


@celery_app.task(name='worker.tasks.process_document', bind=True)
def process_document(self, document_id: int, job_id: str):
    """
    Tarea principal: procesar documento completo
    
    Pipeline:
    1. Ingestion - Extraer texto del documento
    2. NLP Analysis - Análisis lingüístico
    3. Section Detection - Detectar secciones
    4. Evaluation - Evaluar 3 niveles (completitud, pertinencia, profundidad)
    5. Feedback Generation - Generar retroalimentación con Gemini
    6. Report Generation - Crear reportes PDF/HTML
    """
    try:
        logger.info(f"[{job_id}] Iniciando procesamiento de documento {document_id}")
        
        with get_db_session() as session:
            # Actualizar status a processing
            AnalysisRepository.update_status(session, job_id, 'processing')
            DocumentRepository.update_status(session, document_id, 'processing')
            
            # Obtener documento
            document = DocumentRepository.get_by_id(session, document_id)
            if not document:
                raise ValueError(f"Document {document_id} not found")
            
            # FASE 1: INGESTION
            logger.info(f"[{job_id}] Fase 1: Ingestion")
            self.update_state(state='PROGRESS', meta={'step': 'ingestion', 'progress': 10})
            
            ingestion = DocumentIngestion()
            extracted_data = ingestion.extract_text(document.file_path, document.file_type)
            
            if not extracted_data or not extracted_data.get('text'):
                raise ValueError("Failed to extract text from document")
            
            full_text = extracted_data['text']
            word_count = extracted_data['word_count']
            page_count = extracted_data.get('page_count', 0)
            
            # Actualizar documento
            document.word_count = word_count
            document.page_count = page_count
            document.requires_ocr = extracted_data.get('required_ocr', False)
            session.flush()
            
            logger.info(f"[{job_id}] Texto extraído: {word_count} palabras, {page_count} páginas")
            
            # FASE 2: NLP ANALYSIS
            logger.info(f"[{job_id}] Fase 2: NLP Analysis")
            self.update_state(state='PROGRESS', meta={'step': 'nlp_analysis', 'progress': 25})
            
            nlp_analyzer = NLPAnalyzer()
            nlp_results = nlp_analyzer.analyze(full_text)
            
            logger.info(f"[{job_id}] NLP completado: {len(nlp_results['sentences'])} oraciones")
            
            # FASE 3: SECTION DETECTION
            logger.info(f"[{job_id}] Fase 3: Section Detection")
            self.update_state(state='PROGRESS', meta={'step': 'section_detection', 'progress': 40})
            
            section_detector = SectionDetector()
            sections = section_detector.detect_sections(full_text, nlp_results)
            
            if not sections:
                logger.warning(f"[{job_id}] No se detectaron secciones estructuradas")
            else:
                logger.info(f"[{job_id}] Detectadas {len(sections)} secciones")
            
            # FASE 4: EVALUATION (3 niveles)
            logger.info(f"[{job_id}] Fase 4: Evaluation")
            self.update_state(state='PROGRESS', meta={'step': 'evaluation', 'progress': 60})
            
            evaluator = CococysEvaluator(session)
            evaluation_results = evaluator.evaluate(
                full_text=full_text,
                sections=sections,
                nlp_results=nlp_results
            )
            
            logger.info(f"[{job_id}] Evaluación completada:")
            logger.info(f"  - Completitud: {evaluation_results['scores']['completeness']:.2f}")
            logger.info(f"  - Pertinencia: {evaluation_results['scores']['relevance']:.2f}")
            logger.info(f"  - Profundidad: {evaluation_results['scores']['depth']:.2f}")
            logger.info(f"  - Global: {evaluation_results['scores']['global']:.2f}")
            
            # FASE 5: FEEDBACK GENERATION
            logger.info(f"[{job_id}] Fase 5: Feedback Generation")
            self.update_state(state='PROGRESS', meta={'step': 'feedback_generation', 'progress': 80})
            
            feedback_gen = FeedbackGenerator()
            feedback_results = feedback_gen.generate_feedback(
                sections=sections,
                evaluation_results=evaluation_results,
                full_text=full_text
            )
            
            logger.info(f"[{job_id}] Feedback generado: {len(feedback_results['observations'])} observaciones")
            
            # FASE 6: GUARDAR RESULTADOS
            logger.info(f"[{job_id}] Fase 6: Guardando resultados")
            self.update_state(state='PROGRESS', meta={'step': 'saving_results', 'progress': 95})
            
            # Actualizar análisis con resultados
            AnalysisRepository.update_status(
                session, job_id, 'completed',
                score_completeness=evaluation_results['scores']['completeness'],
                score_relevance=evaluation_results['scores']['relevance'],
                score_depth=evaluation_results['scores']['depth'],
                score_global=evaluation_results['scores']['global'],
                sections_detected={
                    'count': len(sections),
                    'sections': [
                        {
                            'name': s['name'],
                            'word_count': s['word_count'],
                            'start_index': s['start_index'],
                            'end_index': s['end_index']
                        }
                        for s in sections
                    ]
                },
                sections_scores=evaluation_results.get('section_scores', {}),
                feedback_text=feedback_results.get('feedback_text', ''),
                recommendations=feedback_results.get('recommendations', [])
            )
            
            # Actualizar documento a completed
            DocumentRepository.update_status(session, document_id, 'completed')
            
            logger.info(f"[{job_id}] ✅ Procesamiento completado exitosamente")
            
            return {
                'status': 'completed',
                'document_id': document_id,
                'job_id': job_id,
                'word_count': word_count,
                'sections_detected': len(sections),
                'scores': evaluation_results['scores'],
                'processing_time': evaluation_results.get('processing_time')
            }
            
    except Exception as e:
        logger.error(f"[{job_id}] ❌ Error en procesamiento: {str(e)}", exc_info=True)
        
        try:
            with get_db_session() as session:
                # Actualizar status a failed
                AnalysisRepository.update_status(
                    session, job_id, 'failed',
                    error_message=str(e)
                )
                DocumentRepository.update_status(session, document_id, 'failed')
        except:
            pass
        
        # Re-raise para que Celery lo marque como failed
        raise


@celery_app.task(name='worker.tasks.generate_report')
def generate_report(analysis_id: int, format: str = 'pdf'):
    """
    Tarea: Generar reporte en formato específico
    
    Args:
        analysis_id: ID del análisis
        format: 'pdf', 'html' o 'docx'
    """
    try:
        logger.info(f"Generando reporte {format} para análisis {analysis_id}")
        
        from worker.processors.report_generator import ReportGenerator
        
        with get_db_session() as session:
            analysis = AnalysisRepository.get_by_id(session, analysis_id)
            
            if not analysis:
                raise ValueError(f"Analysis {analysis_id} not found")
            
            if analysis.status != 'completed':
                raise ValueError(f"Analysis not completed yet: {analysis.status}")
            
            # Generar reporte
            report_gen = ReportGenerator()
            report_path = report_gen.generate(analysis, format)
            
            logger.info(f"✅ Reporte generado: {report_path}")
            
            return {
                'status': 'success',
                'report_path': report_path,
                'format': format
            }
            
    except Exception as e:
        logger.error(f"❌ Error generando reporte: {str(e)}", exc_info=True)
        raise


@celery_app.task(name='worker.tasks.batch_process')
def batch_process(document_ids: list):
    """
    Tarea: Procesar múltiples documentos en batch
    
    Args:
        document_ids: Lista de IDs de documentos
    """
    results = []
    
    for doc_id in document_ids:
        try:
            import uuid
            job_id = str(uuid.uuid4())
            
            with get_db_session() as session:
                # Crear análisis
                analysis_data = {
                    'document_id': doc_id,
                    'job_id': job_id,
                    'status': 'queued'
                }
                AnalysisRepository.create(session, analysis_data)
            
            # Encolar procesamiento
            result = process_document.delay(doc_id, job_id)
            results.append({
                'document_id': doc_id,
                'job_id': job_id,
                'task_id': result.id
            })
            
        except Exception as e:
            logger.error(f"Error encolando documento {doc_id}: {str(e)}")
            results.append({
                'document_id': doc_id,
                'error': str(e)
            })
    
    return results


@celery_app.task(name='worker.tasks.cleanup_old_files')
def cleanup_old_files(days: int = 30):
    """
    Tarea de mantenimiento: Limpiar archivos antiguos
    
    Args:
        days: Eliminar archivos más antiguos que X días
    """
    try:
        from datetime import timedelta
        import glob
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        deleted_count = 0
        
        # Limpiar uploads
        for filepath in glob.glob(os.path.join(Config.UPLOAD_FOLDER, '*')):
            if os.path.isfile(filepath):
                file_time = datetime.fromtimestamp(os.path.getmtime(filepath))
                if file_time < cutoff_date:
                    os.remove(filepath)
                    deleted_count += 1
        
        # Limpiar outputs
        for filepath in glob.glob(os.path.join(Config.OUTPUT_FOLDER, '*')):
            if os.path.isfile(filepath):
                file_time = datetime.fromtimestamp(os.path.getmtime(filepath))
                if file_time < cutoff_date:
                    os.remove(filepath)
                    deleted_count += 1
        
        logger.info(f"✅ Limpieza completada: {deleted_count} archivos eliminados")
        
        return {
            'status': 'success',
            'files_deleted': deleted_count
        }
        
    except Exception as e:
        logger.error(f"❌ Error en limpieza: {str(e)}", exc_info=True)
        raise


# Tareas periódicas (opcional - requiere celery beat)
celery_app.conf.beat_schedule = {
    'cleanup-every-week': {
        'task': 'worker.tasks.cleanup_old_files',
        'schedule': 604800.0,  # 1 semana en segundos
        'args': (30,)
    },
}


if __name__ == '__main__':
    celery_app.start()
