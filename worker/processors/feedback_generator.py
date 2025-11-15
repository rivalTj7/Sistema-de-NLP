"""
Feedback Generator - Integración con Gemini AI
Generación de retroalimentación pedagógica usando LLM
"""
import logging
import os
from typing import Dict, List, Any
import google.generativeai as genai
from shared.config import Config

logger = logging.getLogger(__name__)


class FeedbackGenerator:
    """Generador de retroalimentación pedagógica con Gemini"""
    
    def __init__(self):
        """Inicializa generador con Gemini API"""
        try:
            # Configurar Gemini
            genai.configure(api_key=Config.GEMINI_API_KEY)
            
            # Configuración del modelo
            self.generation_config = {
                'temperature': Config.GEMINI_TEMPERATURE,
                'top_p': 0.95,
                'top_k': 40,
                'max_output_tokens': Config.GEMINI_MAX_OUTPUT_TOKENS,
            }
            
            self.model = genai.GenerativeModel(
                model_name=Config.GEMINI_MODEL,
                generation_config=self.generation_config
            )
            
            logger.info(f"Gemini configurado: {Config.GEMINI_MODEL}")
            
        except Exception as e:
            logger.error(f"Error configurando Gemini: {str(e)}")
            raise
    
    def generate_feedback(self, sections: List[Dict], 
                         evaluation_results: Dict,
                         full_text: str = None) -> Dict[str, Any]:
        """
        Genera retroalimentación pedagógica completa
        
        Args:
            sections: Secciones detectadas del documento
            evaluation_results: Resultados de evaluación (3 niveles)
            full_text: Texto completo (opcional, para contexto)
            
        Returns:
            {
                'feedback_text': str,
                'observations': List[Dict],
                'recommendations': List[str],
                'strengths': List[str],
                'areas_for_improvement': List[str]
            }
        """
        try:
            scores = evaluation_results['scores']
            level_details = evaluation_results['level_details']
            
            # Construir prompt estructurado para Gemini
            prompt = self._build_feedback_prompt(sections, scores, level_details)
            
            # Generar retroalimentación
            response = self.model.generate_content(prompt)
            
            # Parsear respuesta
            feedback_data = self._parse_gemini_response(response.text)
            
            # Agregar observaciones específicas de cada nivel
            feedback_data['observations'].extend(
                self._generate_level_observations(level_details)
            )
            
            return feedback_data
            
        except Exception as e:
            logger.error(f"Error generating feedback: {str(e)}")
            # Fallback a feedback básico
            return self._generate_basic_feedback(sections, evaluation_results)
    
    def _build_feedback_prompt(self, sections: List[Dict], 
                               scores: Dict, level_details: Dict) -> str:
        """Construye prompt estructurado para Gemini"""
        
        # Información del documento
        section_summary = "\n".join([
            f"- {s['name']}: {s['word_count']} palabras"
            for s in sections
        ])
        
        # Puntajes
        score_text = f"""
Puntajes de Evaluación:
- Completitud Estructural: {scores['completeness']}/100
- Pertinencia Pedagógica: {scores['relevance']}/100
- Profundidad de Análisis: {scores['depth']}/100
- Puntaje Global: {scores['global']}/100
"""
        
        # Detalles de completitud
        level1 = level_details['level1']['details']
        missing = level1.get('missing_sections', [])
        insufficient = level1.get('insufficient_sections', [])
        
        structure_issues = ""
        if missing:
            structure_issues += f"\nSecciones faltantes: {', '.join(missing)}"
        if insufficient:
            insufficient_text = "\n".join([
                f"- {item['name']}: {item['actual']} palabras (mínimo {item['required']})"
                for item in insufficient
            ])
            structure_issues += f"\n\nSecciones con extensión insuficiente:\n{insufficient_text}"
        
        # Construir prompt completo
        prompt = f"""Eres un asistente pedagógico experto en evaluación de informes de laboratorio de química. Tu tarea es generar retroalimentación constructiva y específica para un estudiante universitario.

DOCUMENTO ANALIZADO:
{section_summary}

{score_text}

{structure_issues}

INSTRUCCIONES:
Genera retroalimentación pedagógica siguiendo EXACTAMENTE este formato:

### FORTALEZAS
[Lista 2-3 fortalezas específicas del documento]

### ÁREAS DE MEJORA
[Lista 3-4 áreas específicas que necesitan mejora]

### RECOMENDACIONES
[Proporciona 3-5 recomendaciones concretas y accionables]

### OBSERVACIONES GENERALES
[Párrafo de 3-5 oraciones con comentarios constructivos generales]

IMPORTANTE:
- Sé específico y constructivo
- Usa tono profesional pero amigable
- Proporciona ejemplos concretos cuando sea posible
- Evita ser demasiado crítico o desalentador
- Enfócate en cómo mejorar
"""
        
        return prompt
    
    def _parse_gemini_response(self, response_text: str) -> Dict[str, Any]:
        """Parsea respuesta estructurada de Gemini"""
        result = {
            'feedback_text': response_text,
            'observations': [],
            'recommendations': [],
            'strengths': [],
            'areas_for_improvement': []
        }
        
        try:
            # Extraer secciones del texto
            import re
            
            # Fortalezas
            strengths_match = re.search(r'### FORTALEZAS\s*(.*?)(?=###|$)', response_text, re.DOTALL)
            if strengths_match:
                strengths_text = strengths_match.group(1).strip()
                result['strengths'] = [
                    line.strip('- ').strip()
                    for line in strengths_text.split('\n')
                    if line.strip() and line.strip().startswith('-')
                ]
            
            # Áreas de mejora
            areas_match = re.search(r'### ÁREAS DE MEJORA\s*(.*?)(?=###|$)', response_text, re.DOTALL)
            if areas_match:
                areas_text = areas_match.group(1).strip()
                result['areas_for_improvement'] = [
                    line.strip('- ').strip()
                    for line in areas_text.split('\n')
                    if line.strip() and line.strip().startswith('-')
                ]
            
            # Recomendaciones
            rec_match = re.search(r'### RECOMENDACIONES\s*(.*?)(?=###|$)', response_text, re.DOTALL)
            if rec_match:
                rec_text = rec_match.group(1).strip()
                result['recommendations'] = [
                    line.strip('- ').strip()
                    for line in rec_text.split('\n')
                    if line.strip() and line.strip().startswith('-')
                ]
            
        except Exception as e:
            logger.warning(f"Error parsing Gemini response: {str(e)}")
        
        return result
    
    def _generate_level_observations(self, level_details: Dict) -> List[Dict]:
        """Genera observaciones específicas basadas en evaluación por niveles"""
        observations = []
        
        # Observaciones de Nivel 1 (Completitud)
        level1 = level_details['level1']['details']
        
        if level1.get('missing_sections'):
            observations.append({
                'type': 'improvement',
                'level': 1,
                'category': 'Estructura',
                'text': f"El documento no incluye las siguientes secciones requeridas: {', '.join(level1['missing_sections'])}. Es fundamental incluirlas para cumplir con el formato de informe científico."
            })
        
        if level1.get('insufficient_sections'):
            for item in level1['insufficient_sections']:
                observations.append({
                    'type': 'improvement',
                    'level': 1,
                    'category': 'Extensión',
                    'text': f"La sección '{item['name']}' tiene solo {item['actual']} palabras, cuando el mínimo recomendado es {item['required']}. Desarrolla más esta sección con mayor detalle."
                })
        
        # Observaciones de Nivel 2 (Pertinencia)
        level2 = level_details['level2']['details']
        avg_similarity = level2.get('avg_similarity', 0)
        
        if avg_similarity < 0.7:
            observations.append({
                'type': 'improvement',
                'level': 2,
                'category': 'Pertinencia',
                'text': "El contenido podría estar más alineado con los criterios pedagógicos esperados. Asegúrate de abordar los conceptos clave del laboratorio y relacionarlos con la teoría."
            })
        elif avg_similarity > 0.85:
            observations.append({
                'type': 'strength',
                'level': 2,
                'category': 'Pertinencia',
                'text': "El documento demuestra excelente alineación con los criterios pedagógicos. El contenido es relevante y bien enfocado."
            })
        
        # Observaciones de Nivel 3 (Profundidad)
        level3 = level_details['level3']['details']
        
        if not level3.get('has_analysis_section'):
            observations.append({
                'type': 'improvement',
                'level': 3,
                'category': 'Análisis',
                'text': "Falta una sección de Análisis o Discusión de resultados. Es crucial interpretar los datos obtenidos y relacionarlos con la teoría."
            })
        
        lexical_diversity = level3.get('lexical_diversity', 0)
        if lexical_diversity < 0.4:
            observations.append({
                'type': 'improvement',
                'level': 3,
                'category': 'Vocabulario',
                'text': "El vocabulario utilizado es algo repetitivo. Intenta usar sinónimos y variedad de términos técnicos para enriquecer el texto."
            })
        
        return observations
    
    def _generate_basic_feedback(self, sections: List[Dict], 
                                 evaluation_results: Dict) -> Dict[str, Any]:
        """Genera feedback básico si Gemini falla"""
        scores = evaluation_results['scores']
        
        # Interpretación del puntaje
        if scores['global'] >= 85:
            interpretation = "Excelente"
            comment = "El informe es de muy alta calidad."
        elif scores['global'] >= 70:
            interpretation = "Bueno"
            comment = "El informe es sólido con algunos aspectos a mejorar."
        elif scores['global'] >= 55:
            interpretation = "Aceptable"
            comment = "El informe cumple requisitos básicos pero necesita mejoras significativas."
        else:
            interpretation = "Insuficiente"
            comment = "El informe requiere trabajo considerable en múltiples aspectos."
        
        feedback_text = f"""
RETROALIMENTACIÓN AUTOMÁTICA

Puntaje Global: {scores['global']}/100 ({interpretation})

{comment}

Desglose de Evaluación:
- Completitud Estructural: {scores['completeness']}/100
- Pertinencia Pedagógica: {scores['relevance']}/100
- Profundidad de Análisis: {scores['depth']}/100

Revisa las observaciones detalladas para mejorar tu informe.
"""
        
        return {
            'feedback_text': feedback_text.strip(),
            'observations': [],
            'recommendations': [
                "Revisa la estructura del documento",
                "Asegúrate de incluir todas las secciones requeridas",
                "Desarrolla más el análisis de resultados"
            ],
            'strengths': ["Documento entregado a tiempo"],
            'areas_for_improvement': ["Estructura", "Contenido", "Análisis"]
        }
