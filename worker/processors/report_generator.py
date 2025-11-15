"""
Report Generator - Sistema COCOCYS
Generación de reportes en múltiples formatos (HTML, PDF, DOCX)
"""
import os
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path
import json

# Para HTML/PDF
from jinja2 import Environment, FileSystemLoader, select_autoescape
from weasyprint import HTML, CSS

# Para DOCX
from docx import Document as DocxDocument
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from shared.config import Config

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Generador de reportes de análisis COCOCYS"""

    def __init__(self):
        """Inicializa generador de reportes"""
        self.output_folder = Config.OUTPUT_FOLDER

        # Directorio de plantillas
        template_dir = os.path.join(os.path.dirname(__file__), 'templates')

        # Crear directorio de templates si no existe
        os.makedirs(template_dir, exist_ok=True)

        # Configurar Jinja2
        self.jinja_env = Environment(
            loader=FileSystemLoader(template_dir),
            autoescape=select_autoescape(['html', 'xml'])
        )

        # Crear plantilla por defecto si no existe
        self._ensure_default_template(template_dir)

    def generate(self, analysis, format: str = 'pdf') -> str:
        """
        Genera reporte en formato especificado

        Args:
            analysis: Objeto Analysis de SQLAlchemy
            format: 'html', 'pdf' o 'docx'

        Returns:
            Ruta al archivo generado
        """
        try:
            logger.info(f"Generating {format} report for analysis {analysis.id}")

            # Preparar datos
            report_data = self._prepare_report_data(analysis)

            # Generar según formato
            if format == 'html':
                output_path = self._generate_html(report_data, analysis.id)
            elif format == 'pdf':
                output_path = self._generate_pdf(report_data, analysis.id)
            elif format == 'docx':
                output_path = self._generate_docx(report_data, analysis.id)
            else:
                raise ValueError(f"Unsupported format: {format}")

            logger.info(f"Report generated successfully: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Error generating report: {str(e)}", exc_info=True)
            raise

    def _prepare_report_data(self, analysis) -> Dict[str, Any]:
        """Prepara datos del análisis para el reporte"""
        from api.database import get_db_session, DocumentRepository

        with get_db_session() as session:
            document = DocumentRepository.get_by_id(session, analysis.document_id)

            # Obtener usuario si existe
            from api.database import UserRepository
            user = UserRepository.get_by_id(session, document.user_id) if document else None

            data = {
                'analysis_id': analysis.id,
                'job_id': analysis.job_id,
                'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),

                # Documento
                'document': {
                    'filename': document.original_filename if document else 'Unknown',
                    'upload_date': document.upload_date.strftime('%Y-%m-%d') if document and document.upload_date else 'N/A',
                    'word_count': document.word_count or 0,
                    'page_count': document.page_count or 0,
                    'requires_ocr': document.requires_ocr if document else False
                } if document else {},

                # Usuario
                'user': {
                    'full_name': user.full_name if user and user.full_name else 'N/A',
                    'username': user.username if user else 'N/A'
                } if user else {},

                # Tiempos
                'started_at': analysis.started_at.strftime('%Y-%m-%d %H:%M:%S') if analysis.started_at else 'N/A',
                'completed_at': analysis.completed_at.strftime('%Y-%m-%d %H:%M:%S') if analysis.completed_at else 'N/A',
                'processing_time': f"{analysis.processing_time_seconds:.2f}s" if analysis.processing_time_seconds else 'N/A',

                # Scores
                'scores': {
                    'completeness': round(analysis.score_completeness, 2) if analysis.score_completeness else 0,
                    'relevance': round(analysis.score_relevance, 2) if analysis.score_relevance else 0,
                    'depth': round(analysis.score_depth, 2) if analysis.score_depth else 0,
                    'global': round(analysis.score_global, 2) if analysis.score_global else 0
                },

                # Interpretación
                'interpretation': self._get_score_interpretation(analysis.score_global),
                'interpretation_color': self._get_interpretation_color(analysis.score_global),

                # Secciones detectadas
                'sections': analysis.sections_detected or {},
                'sections_scores': analysis.sections_scores or {},

                # Feedback
                'feedback_text': analysis.feedback_text or 'No se generó retroalimentación.',
                'recommendations': analysis.recommendations or [],

                # Status
                'status': analysis.status,
                'error_message': analysis.error_message
            }

            return data

    def _generate_html(self, data: Dict[str, Any], analysis_id: int) -> str:
        """Genera reporte HTML"""
        try:
            # Renderizar template
            template = self.jinja_env.get_template('report_template.html')
            html_content = template.render(**data)

            # Guardar archivo
            filename = f"reporte_analisis_{analysis_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            output_path = os.path.join(self.output_folder, filename)

            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(html_content)

            return output_path

        except Exception as e:
            logger.error(f"Error generating HTML: {str(e)}")
            raise

    def _generate_pdf(self, data: Dict[str, Any], analysis_id: int) -> str:
        """Genera reporte PDF desde HTML"""
        try:
            # Primero generar HTML
            template = self.jinja_env.get_template('report_template.html')
            html_content = template.render(**data)

            # Convertir a PDF con WeasyPrint
            filename = f"reporte_analisis_{analysis_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            output_path = os.path.join(self.output_folder, filename)

            # CSS adicional para PDF
            css_string = """
                @page {
                    size: Letter;
                    margin: 2cm;
                }
                body {
                    font-family: 'DejaVu Sans', Arial, sans-serif;
                }
            """

            HTML(string=html_content).write_pdf(
                output_path,
                stylesheets=[CSS(string=css_string)]
            )

            return output_path

        except Exception as e:
            logger.error(f"Error generating PDF: {str(e)}")
            raise

    def _generate_docx(self, data: Dict[str, Any], analysis_id: int) -> str:
        """Genera reporte DOCX"""
        try:
            doc = DocxDocument()

            # Configurar estilos
            style = doc.styles['Normal']
            style.font.name = 'Calibri'
            style.font.size = Pt(11)

            # TÍTULO
            title = doc.add_heading('Reporte de Evaluación COCOCYS', 0)
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER

            # INFORMACIÓN GENERAL
            doc.add_heading('Información General', 1)

            table = doc.add_table(rows=6, cols=2)
            table.style = 'Light Grid Accent 1'

            rows_data = [
                ('Documento:', data['document'].get('filename', 'N/A')),
                ('Estudiante:', data['user'].get('full_name', 'N/A')),
                ('Fecha de Subida:', data['document'].get('upload_date', 'N/A')),
                ('Palabras:', str(data['document'].get('word_count', 0))),
                ('Páginas:', str(data['document'].get('page_count', 0))),
                ('Fecha de Análisis:', data.get('completed_at', 'N/A'))
            ]

            for i, (label, value) in enumerate(rows_data):
                row = table.rows[i]
                row.cells[0].text = label
                row.cells[1].text = value
                row.cells[0].paragraphs[0].runs[0].bold = True

            doc.add_paragraph()

            # RESULTADOS DE EVALUACIÓN
            doc.add_heading('Resultados de Evaluación', 1)

            scores = data['scores']

            # Tabla de scores
            score_table = doc.add_table(rows=5, cols=2)
            score_table.style = 'Light Grid Accent 1'

            score_rows = [
                ('Completitud Estructural:', f"{scores['completeness']}%"),
                ('Pertinencia Pedagógica:', f"{scores['relevance']}%"),
                ('Profundidad de Análisis:', f"{scores['depth']}%"),
                ('Puntaje Global:', f"{scores['global']}%"),
                ('Interpretación:', data['interpretation'])
            ]

            for i, (label, value) in enumerate(score_rows):
                row = score_table.rows[i]
                row.cells[0].text = label
                row.cells[1].text = value
                row.cells[0].paragraphs[0].runs[0].bold = True

                # Color para última fila (interpretación)
                if i == 4:
                    cell = row.cells[1]
                    paragraph = cell.paragraphs[0]
                    run = paragraph.runs[0]
                    run.bold = True

                    # Color según interpretación
                    color = data['interpretation_color']
                    if color == 'green':
                        run.font.color.rgb = RGBColor(0, 128, 0)
                    elif color == 'blue':
                        run.font.color.rgb = RGBColor(0, 0, 255)
                    elif color == 'orange':
                        run.font.color.rgb = RGBColor(255, 140, 0)
                    else:
                        run.font.color.rgb = RGBColor(255, 0, 0)

            doc.add_paragraph()

            # SECCIONES DETECTADAS
            doc.add_heading('Secciones Detectadas', 1)

            sections = data['sections']
            if sections and isinstance(sections, dict) and 'sections' in sections:
                for section in sections['sections']:
                    p = doc.add_paragraph(style='List Bullet')
                    p.add_run(f"{section['name']}: ").bold = True
                    p.add_run(f"{section['word_count']} palabras")
            else:
                doc.add_paragraph('No se detectaron secciones estructuradas.')

            doc.add_paragraph()

            # RETROALIMENTACIÓN
            doc.add_heading('Retroalimentación Pedagógica', 1)

            feedback = data.get('feedback_text', '')
            if feedback:
                doc.add_paragraph(feedback)
            else:
                doc.add_paragraph('No se generó retroalimentación específica.')

            doc.add_paragraph()

            # RECOMENDACIONES
            recommendations = data.get('recommendations', [])
            if recommendations:
                doc.add_heading('Recomendaciones', 1)
                for rec in recommendations:
                    doc.add_paragraph(rec, style='List Bullet')

            # PIE DE PÁGINA
            doc.add_paragraph()
            doc.add_paragraph('_' * 60)
            footer = doc.add_paragraph()
            footer.add_run('Sistema COCOCYS - Evaluación Automática de Informes de Laboratorio\n').italic = True
            footer.add_run(f'Generado el: {data["generated_at"]}').italic = True
            footer.alignment = WD_ALIGN_PARAGRAPH.CENTER

            # Guardar
            filename = f"reporte_analisis_{analysis_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
            output_path = os.path.join(self.output_folder, filename)

            doc.save(output_path)

            return output_path

        except Exception as e:
            logger.error(f"Error generating DOCX: {str(e)}")
            raise

    def _ensure_default_template(self, template_dir: str):
        """Crea plantilla HTML por defecto si no existe"""
        template_path = os.path.join(template_dir, 'report_template.html')

        if not os.path.exists(template_path):
            template_content = """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Reporte de Evaluación COCOCYS</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; padding: 20px; background: #f4f4f4; }
        .container { max-width: 900px; margin: 0 auto; background: white; padding: 40px; box-shadow: 0 0 10px rgba(0,0,0,0.1); }
        h1 { color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; margin-bottom: 20px; }
        h2 { color: #34495e; margin-top: 30px; margin-bottom: 15px; border-left: 4px solid #3498db; padding-left: 10px; }
        .info-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 15px; margin: 20px 0; }
        .info-item { padding: 10px; background: #ecf0f1; border-radius: 5px; }
        .info-label { font-weight: bold; color: #2c3e50; }
        .scores { display: grid; grid-template-columns: repeat(2, 1fr); gap: 20px; margin: 20px 0; }
        .score-card { padding: 20px; border-radius: 8px; text-align: center; }
        .score-card.completeness { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; }
        .score-card.relevance { background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); color: white; }
        .score-card.depth { background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%); color: white; }
        .score-card.global { background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%); color: white; grid-column: span 2; }
        .score-value { font-size: 48px; font-weight: bold; margin: 10px 0; }
        .score-label { font-size: 14px; opacity: 0.9; }
        .interpretation { padding: 20px; border-radius: 8px; margin: 20px 0; text-align: center; font-size: 24px; font-weight: bold; }
        .interpretation.excellent { background: #2ecc71; color: white; }
        .interpretation.good { background: #3498db; color: white; }
        .interpretation.acceptable { background: #f39c12; color: white; }
        .interpretation.insufficient { background: #e74c3c; color: white; }
        .sections { margin: 20px 0; }
        .section-item { padding: 15px; margin: 10px 0; background: #ecf0f1; border-left: 4px solid #3498db; border-radius: 4px; }
        .feedback { margin: 20px 0; padding: 20px; background: #e8f4f8; border-radius: 8px; border-left: 4px solid #3498db; }
        .recommendations { margin: 20px 0; }
        .recommendation-item { padding: 12px; margin: 8px 0; background: #fff3cd; border-left: 4px solid #ffc107; border-radius: 4px; }
        .footer { margin-top: 40px; padding-top: 20px; border-top: 2px solid #ecf0f1; text-align: center; color: #7f8c8d; font-size: 12px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 Reporte de Evaluación COCOCYS</h1>

        <div class="info-grid">
            <div class="info-item">
                <div class="info-label">Documento:</div>
                <div>{{ document.filename }}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Estudiante:</div>
                <div>{{ user.full_name }}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Fecha de Subida:</div>
                <div>{{ document.upload_date }}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Fecha de Análisis:</div>
                <div>{{ completed_at }}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Palabras:</div>
                <div>{{ document.word_count }}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Páginas:</div>
                <div>{{ document.page_count }}</div>
            </div>
        </div>

        <h2>🎯 Resultados de Evaluación</h2>

        <div class="scores">
            <div class="score-card completeness">
                <div class="score-label">Completitud Estructural</div>
                <div class="score-value">{{ scores.completeness }}%</div>
            </div>
            <div class="score-card relevance">
                <div class="score-label">Pertinencia Pedagógica</div>
                <div class="score-value">{{ scores.relevance }}%</div>
            </div>
            <div class="score-card depth">
                <div class="score-label">Profundidad de Análisis</div>
                <div class="score-value">{{ scores.depth }}%</div>
            </div>
            <div class="score-card global">
                <div class="score-label">Puntaje Global</div>
                <div class="score-value">{{ scores.global }}%</div>
            </div>
        </div>

        <div class="interpretation {{ interpretation_color }}">
            Interpretación: {{ interpretation }}
        </div>

        <h2>📝 Secciones Detectadas</h2>
        <div class="sections">
            {% if sections and sections.sections %}
                {% for section in sections.sections %}
                <div class="section-item">
                    <strong>{{ section.name }}</strong>: {{ section.word_count }} palabras
                </div>
                {% endfor %}
            {% else %}
                <p>No se detectaron secciones estructuradas.</p>
            {% endif %}
        </div>

        <h2>💬 Retroalimentación Pedagógica</h2>
        <div class="feedback">
            {{ feedback_text }}
        </div>

        {% if recommendations %}
        <h2>✅ Recomendaciones</h2>
        <div class="recommendations">
            {% for rec in recommendations %}
            <div class="recommendation-item">{{ rec }}</div>
            {% endfor %}
        </div>
        {% endif %}

        <div class="footer">
            <p><strong>Sistema COCOCYS</strong> - Evaluación Automática de Informes de Laboratorio</p>
            <p>Generado el: {{ generated_at }}</p>
            <p>Job ID: {{ job_id }}</p>
        </div>
    </div>
</body>
</html>"""

            with open(template_path, 'w', encoding='utf-8') as f:
                f.write(template_content)

            logger.info(f"Created default HTML template: {template_path}")

    def _get_score_interpretation(self, score: Optional[float]) -> str:
        """Interpreta el puntaje"""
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

    def _get_interpretation_color(self, score: Optional[float]) -> str:
        """Retorna color CSS según interpretación"""
        if score is None:
            return 'gray'
        if 85 <= score <= 100:
            return 'excellent'
        elif 70 <= score < 85:
            return 'good'
        elif 55 <= score < 70:
            return 'acceptable'
        else:
            return 'insufficient'
