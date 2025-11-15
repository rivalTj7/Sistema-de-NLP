"""
Section Detector Processor
Detección automática de secciones en informes de laboratorio
"""
import logging
import re
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class SectionDetector:
    """Clase para detectar secciones en informes académicos"""
    
    # Secciones esperadas en informes COCOCYS
    EXPECTED_SECTIONS = [
        'Introducción',
        'Objetivos',
        'Marco Teórico',
        'Metodología',
        'Materiales',
        'Procedimiento',
        'Resultados',
        'Análisis',
        'Discusión',
        'Conclusiones',
        'Recomendaciones',
        'Bibliografía',
        'Referencias',
        'Anexos'
    ]
    
    # Patrones de títulos de sección (con variaciones)
    SECTION_PATTERNS = {
        'Introducción': [
            r'^\s*INTRODUCCIÓN',
            r'^\s*Introducción',
            r'^\s*1\.\s*INTRODUCCIÓN',
            r'^\s*I\.\s*INTRODUCCIÓN',
            r'^\s*MARCO\s+INTRODUCTORIO'
        ],
        'Objetivos': [
            r'^\s*OBJETIVOS?',
            r'^\s*Objetivos?',
            r'^\s*\d+\.\s*OBJETIVOS?',
            r'^\s*[IVXLCDM]+\.\s*OBJETIVOS?'
        ],
        'Marco Teórico': [
            r'^\s*MARCO\s+TEÓRICO',
            r'^\s*Marco\s+Teórico',
            r'^\s*FUNDAMENTO\s+TEÓRICO',
            r'^\s*BASE\s+TEÓRICA'
        ],
        'Metodología': [
            r'^\s*METODOLOGÍA',
            r'^\s*Metodología',
            r'^\s*MÉTODO',
            r'^\s*PROCEDIMIENTO\s+EXPERIMENTAL'
        ],
        'Materiales': [
            r'^\s*MATERIALES?\s+Y\s+EQUIPOS?',
            r'^\s*MATERIALES?',
            r'^\s*REACTIVOS\s+Y\s+MATERIALES?'
        ],
        'Procedimiento': [
            r'^\s*PROCEDIMIENTO',
            r'^\s*Procedimiento',
            r'^\s*DESARROLLO\s+EXPERIMENTAL'
        ],
        'Resultados': [
            r'^\s*RESULTADOS?',
            r'^\s*Resultados?',
            r'^\s*DATOS\s+Y\s+RESULTADOS?'
        ],
        'Análisis': [
            r'^\s*ANÁLISIS',
            r'^\s*Análisis',
            r'^\s*ANÁLISIS\s+DE\s+RESULTADOS?'
        ],
        'Discusión': [
            r'^\s*DISCUSIÓN',
            r'^\s*Discusión',
            r'^\s*ANÁLISIS\s+Y\s+DISCUSIÓN'
        ],
        'Conclusiones': [
            r'^\s*CONCLUSIONES?',
            r'^\s*Conclusiones?'
        ],
        'Recomendaciones': [
            r'^\s*RECOMENDACIONES?',
            r'^\s*Recomendaciones?'
        ],
        'Bibliografía': [
            r'^\s*BIBLIOGRAFÍA',
            r'^\s*Bibliografía',
            r'^\s*REFERENCIAS?\s+BIBLIOGRÁFICAS?',
            r'^\s*REFERENCIAS?'
        ],
        'Anexos': [
            r'^\s*ANEXOS?',
            r'^\s*Anexos?',
            r'^\s*APÉNDICES?'
        ]
    }
    
    def __init__(self):
        """Inicializa detector de secciones"""
        self.compiled_patterns = {}
        
        # Compilar patrones regex para eficiencia
        for section, patterns in self.SECTION_PATTERNS.items():
            self.compiled_patterns[section] = [
                re.compile(pattern, re.IGNORECASE | re.MULTILINE)
                for pattern in patterns
            ]
    
    def detect_sections(self, full_text: str, nlp_results: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """
        Detecta secciones en el texto
        
        Args:
            full_text: Texto completo del documento
            nlp_results: Resultados opcionales de NLP (para mejorar detección)
            
        Returns:
            Lista de secciones detectadas:
            [
                {
                    'name': str,
                    'content': str,
                    'start_index': int,
                    'end_index': int,
                    'word_count': int,
                    'confidence': float
                },
                ...
            ]
        """
        try:
            # Encontrar todos los encabezados de sección
            section_markers = self._find_section_markers(full_text)
            
            if not section_markers:
                logger.warning("No se detectaron secciones con patrones. Intentando heurística...")
                return self._detect_sections_heuristic(full_text, nlp_results)
            
            # Ordenar marcadores por posición
            section_markers.sort(key=lambda x: x['start'])
            
            # Extraer contenido de cada sección
            sections = []
            for i, marker in enumerate(section_markers):
                # Determinar fin de sección
                if i < len(section_markers) - 1:
                    end_pos = section_markers[i + 1]['start']
                else:
                    end_pos = len(full_text)
                
                # Extraer contenido (sin el encabezado)
                content_start = marker['end']
                content = full_text[content_start:end_pos].strip()
                
                # Contar palabras
                word_count = len(content.split())
                
                sections.append({
                    'name': marker['name'],
                    'content': content,
                    'start_index': content_start,
                    'end_index': end_pos,
                    'word_count': word_count,
                    'confidence': marker['confidence']
                })
            
            logger.info(f"Detectadas {len(sections)} secciones")
            return sections
            
        except Exception as e:
            logger.error(f"Error detecting sections: {str(e)}")
            return []
    
    def _find_section_markers(self, text: str) -> List[Dict[str, Any]]:
        """Encuentra marcadores de inicio de sección en el texto"""
        markers = []
        
        for section_name, patterns in self.compiled_patterns.items():
            for pattern in patterns:
                for match in pattern.finditer(text):
                    markers.append({
                        'name': section_name,
                        'start': match.start(),
                        'end': match.end(),
                        'matched_text': match.group(0),
                        'confidence': 0.9  # Alta confianza para matches de patrón
                    })
        
        # Eliminar duplicados (misma sección detectada múltiples veces)
        markers = self._deduplicate_markers(markers)
        
        return markers
    
    def _deduplicate_markers(self, markers: List[Dict]) -> List[Dict]:
        """Elimina marcadores duplicados (misma sección cerca)"""
        if not markers:
            return []
        
        # Ordenar por posición
        markers.sort(key=lambda x: x['start'])
        
        deduplicated = [markers[0]]
        
        for marker in markers[1:]:
            last = deduplicated[-1]
            
            # Si es la misma sección y está muy cerca (< 50 caracteres), ignorar
            if marker['name'] == last['name'] and (marker['start'] - last['start']) < 50:
                # Mantener el que tiene mayor confidence
                if marker['confidence'] > last['confidence']:
                    deduplicated[-1] = marker
            else:
                deduplicated.append(marker)
        
        return deduplicated
    
    def _detect_sections_heuristic(self, text: str, nlp_results: Optional[Dict]) -> List[Dict[str, Any]]:
        """
        Detección heurística cuando no se encuentran patrones exactos
        (busca líneas en mayúsculas, centradas, etc.)
        """
        sections = []
        lines = text.split('\n')
        
        potential_headers = []
        
        for i, line in enumerate(lines):
            line_stripped = line.strip()
            
            # Heurísticas de encabezado:
            # 1. Línea corta (< 50 chars)
            # 2. Mayoría en mayúsculas
            # 3. No termina en punto
            if (len(line_stripped) > 5 and 
                len(line_stripped) < 50 and
                sum(1 for c in line_stripped if c.isupper()) / len(line_stripped) > 0.5 and
                not line_stripped.endswith('.')):
                
                # Verificar si contiene palabras clave
                line_lower = line_stripped.lower()
                for section_name in self.EXPECTED_SECTIONS:
                    if section_name.lower() in line_lower:
                        potential_headers.append({
                            'name': section_name,
                            'line_num': i,
                            'text': line_stripped,
                            'confidence': 0.6  # Menor confianza para heurística
                        })
                        break
        
        # Convertir headers a secciones
        if potential_headers:
            for i, header in enumerate(potential_headers):
                start_line = header['line_num'] + 1
                end_line = potential_headers[i + 1]['line_num'] if i < len(potential_headers) - 1 else len(lines)
                
                content_lines = lines[start_line:end_line]
                content = '\n'.join(content_lines).strip()
                
                sections.append({
                    'name': header['name'],
                    'content': content,
                    'start_index': 0,  # Aproximado
                    'end_index': 0,    # Aproximado
                    'word_count': len(content.split()),
                    'confidence': header['confidence']
                })
        
        return sections
    
    def validate_structure(self, sections: List[Dict]) -> Dict[str, Any]:
        """
        Valida que el documento tenga estructura mínima requerida
        
        Args:
            sections: Secciones detectadas
            
        Returns:
            {
                'is_valid': bool,
                'missing_sections': List[str],
                'present_sections': List[str],
                'completeness_score': float
            }
        """
        # Secciones críticas que DEBEN estar presentes
        critical_sections = ['Introducción', 'Objetivos', 'Metodología', 'Resultados', 'Conclusiones']
        
        present = [s['name'] for s in sections]
        missing = [s for s in critical_sections if s not in present]
        
        completeness_score = (len(critical_sections) - len(missing)) / len(critical_sections)
        
        return {
            'is_valid': len(missing) == 0,
            'missing_sections': missing,
            'present_sections': present,
            'completeness_score': completeness_score,
            'total_sections': len(sections)
        }
