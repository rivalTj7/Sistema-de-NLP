"""
Document Ingestion Processor
Extracción de texto de PDF y DOCX
"""
import os
import logging
from typing import Dict, Any, Optional
import pdfplumber
from docx import Document
import pytesseract
from pdf2image import convert_from_path
from PIL import Image

logger = logging.getLogger(__name__)


class DocumentIngestion:
    """Clase para extraer texto de documentos PDF y DOCX"""
    
    def __init__(self):
        self.ocr_lang = 'spa'  # Idioma para OCR (español)
    
    def extract_text(self, file_path: str, file_type: str) -> Dict[str, Any]:
        """
        Extrae texto de documento
        
        Args:
            file_path: Ruta al archivo
            file_type: 'pdf' o 'docx'
            
        Returns:
            {
                'text': str,
                'word_count': int,
                'page_count': int,
                'required_ocr': bool,
                'metadata': dict
            }
        """
        try:
            if file_type == 'pdf':
                return self._extract_from_pdf(file_path)
            elif file_type == 'docx':
                return self._extract_from_docx(file_path)
            else:
                raise ValueError(f"Unsupported file type: {file_type}")
                
        except Exception as e:
            logger.error(f"Error extracting text: {str(e)}")
            raise
    
    def _extract_from_pdf(self, file_path: str) -> Dict[str, Any]:
        """Extrae texto de PDF (con fallback a OCR si es necesario)"""
        try:
            text_parts = []
            page_count = 0
            required_ocr = False
            
            with pdfplumber.open(file_path) as pdf:
                page_count = len(pdf.pages)
                
                for page_num, page in enumerate(pdf.pages, 1):
                    # Intentar extracción directa
                    page_text = page.extract_text()
                    
                    if page_text and len(page_text.strip()) > 50:
                        # Texto extraído exitosamente
                        text_parts.append(page_text)
                    else:
                        # Página probablemente es imagen escaneada - usar OCR
                        logger.info(f"Página {page_num} requiere OCR")
                        required_ocr = True
                        ocr_text = self._extract_with_ocr(file_path, page_num)
                        if ocr_text:
                            text_parts.append(ocr_text)
            
            # Unir todo el texto
            full_text = '\n\n'.join(text_parts)
            
            # Contar palabras
            word_count = len(full_text.split())
            
            return {
                'text': full_text,
                'word_count': word_count,
                'page_count': page_count,
                'required_ocr': required_ocr,
                'metadata': {
                    'source': 'pdf',
                    'extraction_method': 'ocr' if required_ocr else 'direct'
                }
            }
            
        except Exception as e:
            logger.error(f"Error extracting PDF: {str(e)}")
            raise
    
    def _extract_from_docx(self, file_path: str) -> Dict[str, Any]:
        """Extrae texto de DOCX"""
        try:
            doc = Document(file_path)
            
            # Extraer texto de párrafos
            text_parts = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text)
            
            # Extraer texto de tablas
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        if cell.text.strip():
                            text_parts.append(cell.text)
            
            # Unir todo
            full_text = '\n\n'.join(text_parts)
            
            # Contar palabras y páginas (aproximado)
            word_count = len(full_text.split())
            page_count = max(1, word_count // 250)  # ~250 palabras por página
            
            return {
                'text': full_text,
                'word_count': word_count,
                'page_count': page_count,
                'required_ocr': False,
                'metadata': {
                    'source': 'docx',
                    'paragraph_count': len(doc.paragraphs),
                    'table_count': len(doc.tables)
                }
            }
            
        except Exception as e:
            logger.error(f"Error extracting DOCX: {str(e)}")
            raise
    
    def _extract_with_ocr(self, pdf_path: str, page_num: int) -> Optional[str]:
        """
        Extrae texto usando OCR (Tesseract)
        
        Args:
            pdf_path: Ruta al PDF
            page_num: Número de página (1-indexed)
            
        Returns:
            Texto extraído o None si falla
        """
        try:
            # Convertir página PDF a imagen
            images = convert_from_path(
                pdf_path,
                first_page=page_num,
                last_page=page_num,
                dpi=300
            )
            
            if not images:
                return None
            
            # Aplicar OCR
            text = pytesseract.image_to_string(
                images[0],
                lang=self.ocr_lang,
                config='--psm 3'  # PSM 3 = Automatic page segmentation
            )
            
            return text.strip()
            
        except Exception as e:
            logger.warning(f"OCR failed for page {page_num}: {str(e)}")
            return None
    
    def clean_text(self, text: str) -> str:
        """
        Limpia texto extraído (elimina espacios extra, etc.)
        
        Args:
            text: Texto a limpiar
            
        Returns:
            Texto limpio
        """
        # Eliminar líneas vacías múltiples
        lines = text.split('\n')
        cleaned_lines = []
        
        prev_empty = False
        for line in lines:
            line_stripped = line.strip()
            
            if line_stripped:
                cleaned_lines.append(line_stripped)
                prev_empty = False
            elif not prev_empty:
                cleaned_lines.append('')
                prev_empty = True
        
        # Unir líneas
        cleaned_text = '\n'.join(cleaned_lines)
        
        # Normalizar espacios
        import re
        cleaned_text = re.sub(r' +', ' ', cleaned_text)
        
        return cleaned_text.strip()
