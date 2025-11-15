"""
COCOCYS Evaluator - Evaluación en 3 Niveles
Sistema de evaluación basado en metodología COCOCYS
"""
import logging
from typing import Dict, List, Any
from datetime import datetime
from sentence_transformers import SentenceTransformer
from sqlalchemy.orm import Session

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from api.database import CriterionRepository
from shared.models import REQUIRED_SECTIONS, SECTION_MIN_WORDS, SECTION_WEIGHTS

logger = logging.getLogger(__name__)


class CococysEvaluator:
    """Evaluador de documentos según metodología COCOCYS"""
    
    def __init__(self, db_session: Session, embedding_model: str = 'paraphrase-multilingual-MiniLM-L12-v2'):
        """
        Inicializa evaluador
        
        Args:
            db_session: Sesión de base de datos
            embedding_model: Modelo para embeddings semánticos
        """
        self.session = db_session
        
        # Cargar modelo de embeddings
        try:
            self.embedding_model = SentenceTransformer(embedding_model)
            logger.info(f"Modelo de embeddings cargado: {embedding_model}")
        except Exception as e:
            logger.error(f"Error cargando modelo de embeddings: {str(e)}")
            raise
    
    def evaluate(self, full_text: str, sections: List[Dict], 
                 nlp_results: Dict) -> Dict[str, Any]:
        """
        Evaluación completa en 3 niveles
        
        Args:
            full_text: Texto completo del documento
            sections: Secciones detectadas
            nlp_results: Resultados del análisis NLP
            
        Returns:
            {
                'scores': {
                    'completeness': float,
                    'relevance': float,
                    'depth': float,
                    'global': float
                },
                'level_details': {
                    'level1': dict,
                    'level2': dict,
                    'level3': dict
                },
                'section_scores': dict,
                'observations': list
            }
        """
        start_time = datetime.now()
        
        try:
            # NIVEL 1: COMPLETITUD ESTRUCTURAL
            logger.info("Evaluando Nivel 1: Completitud")
            level1_results = self._evaluate_level1_completeness(sections, nlp_results)
            
            # NIVEL 2: PERTINENCIA PEDAGÓGICA
            logger.info("Evaluando Nivel 2: Pertinencia")
            level2_results = self._evaluate_level2_relevance(full_text, sections)
            
            # NIVEL 3: PROFUNDIDAD DE ANÁLISIS
            logger.info("Evaluando Nivel 3: Profundidad")
            level3_results = self._evaluate_level3_depth(full_text, sections, nlp_results)
            
            # Calcular puntaje global ponderado
            weights = {'completeness': 0.25, 'relevance': 0.45, 'depth': 0.30}
            
            global_score = (
                level1_results['score'] * weights['completeness'] +
                level2_results['score'] * weights['relevance'] +
                level3_results['score'] * weights['depth']
            )
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            return {
                'scores': {
                    'completeness': round(level1_results['score'], 2),
                    'relevance': round(level2_results['score'], 2),
                    'depth': round(level3_results['score'], 2),
                    'global': round(global_score, 2)
                },
                'level_details': {
                    'level1': level1_results,
                    'level2': level2_results,
                    'level3': level3_results
                },
                'section_scores': self._calculate_section_scores(sections, level1_results, level2_results, level3_results),
                'observations': [],
                'processing_time': round(processing_time, 2)
            }
            
        except Exception as e:
            logger.error(f"Error in evaluation: {str(e)}")
            raise
    
    def _evaluate_level1_completeness(self, sections: List[Dict], 
                                     nlp_results: Dict) -> Dict[str, Any]:
        """
        NIVEL 1: Evalúa completitud estructural
        - Presencia de secciones requeridas
        - Extensión mínima de cada sección
        - Estructura general del documento
        """
        score = 0
        max_score = 100
        details = {
            'present_sections': [],
            'missing_sections': [],
            'insufficient_sections': [],
            'section_completeness': {}
        }
        
        section_names = [s['name'] for s in sections]
        
        # 1. Verificar presencia de secciones (60% del nivel)
        presence_score = 0
        for required in REQUIRED_SECTIONS:
            if required in section_names:
                presence_score += 60 / len(REQUIRED_SECTIONS)
                details['present_sections'].append(required)
            else:
                details['missing_sections'].append(required)
        
        # 2. Verificar extensión mínima de secciones (30% del nivel)
        length_score = 0
        for section in sections:
            section_name = section['name']
            word_count = section['word_count']
            
            if section_name in SECTION_MIN_WORDS:
                min_words = SECTION_MIN_WORDS[section_name]
                
                if word_count >= min_words:
                    section_completeness = 100
                elif word_count >= min_words * 0.7:
                    section_completeness = 70
                elif word_count >= min_words * 0.5:
                    section_completeness = 50
                else:
                    section_completeness = 30
                    details['insufficient_sections'].append({
                        'name': section_name,
                        'required': min_words,
                        'actual': word_count
                    })
                
                details['section_completeness'][section_name] = section_completeness
                length_score += (section_completeness / 100) * (30 / len(SECTION_MIN_WORDS))
        
        # 3. Estructura general (10% del nivel)
        structure_score = 10 if len(sections) >= 5 else 5
        
        score = presence_score + length_score + structure_score
        
        return {
            'score': min(100, score),
            'max_score': max_score,
            'details': details
        }
    
    def _evaluate_level2_relevance(self, full_text: str, 
                                   sections: List[Dict]) -> Dict[str, Any]:
        """
        NIVEL 2: Evalúa pertinencia pedagógica
        - Alineación con criterios COCOCYS usando búsqueda semántica
        - Relevancia del contenido a los objetivos del laboratorio
        """
        score = 0
        max_score = 100
        details = {
            'relevant_criteria': [],
            'avg_similarity': 0,
            'section_relevance': {}
        }
        
        try:
            # Dividir texto en chunks para análisis
            chunks = self._create_text_chunks(full_text, chunk_size=200)
            
            # Generar embeddings de los chunks
            chunk_embeddings = self.embedding_model.encode(chunks)
            
            # Buscar criterios COCOCYS relevantes
            all_similarities = []
            
            for i, embedding in enumerate(chunk_embeddings):
                # Buscar criterios similares en nivel 2 (pertinencia)
                similar_criteria = CriterionRepository.search_similar(
                    self.session,
                    embedding.tolist(),
                    threshold=0.65,
                    limit=3
                )
                
                for criterion in similar_criteria:
                    all_similarities.append(criterion[5])  # similarity score
                    
                    if criterion not in [c['code'] for c in details['relevant_criteria']]:
                        details['relevant_criteria'].append({
                            'code': criterion[1],
                            'title': criterion[2],
                            'similarity': round(criterion[5], 3)
                        })
            
            # Calcular puntaje basado en similitudes
            if all_similarities:
                avg_similarity = sum(all_similarities) / len(all_similarities)
                details['avg_similarity'] = round(avg_similarity, 3)
                
                # Convertir similitud promedio a puntaje (0.65-1.0 → 0-100)
                score = min(100, max(0, (avg_similarity - 0.65) / 0.35 * 100))
            else:
                score = 50  # Puntaje medio si no hay matches
            
            return {
                'score': round(score, 2),
                'max_score': max_score,
                'details': details
            }
            
        except Exception as e:
            logger.error(f"Error in level 2 evaluation: {str(e)}")
            # Puntaje por defecto en caso de error
            return {
                'score': 65.0,
                'max_score': max_score,
                'details': {'error': str(e)}
            }
    
    def _evaluate_level3_depth(self, full_text: str, sections: List[Dict],
                               nlp_results: Dict) -> Dict[str, Any]:
        """
        NIVEL 3: Evalúa profundidad de análisis
        - Complejidad lingüística
        - Uso de terminología técnica
        - Desarrollo de argumentación
        """
        score = 0
        max_score = 100
        details = {}
        
        try:
            stats = nlp_results.get('statistics', {})
            
            # 1. Diversidad léxica (20%)
            lexical_diversity = stats.get('lexical_diversity', 0)
            diversity_score = min(20, lexical_diversity * 40)
            
            # 2. Longitud promedio de oraciones (15%)
            avg_sentence_length = stats.get('avg_words_per_sentence', 0)
            if avg_sentence_length >= 15:
                length_score = 15
            elif avg_sentence_length >= 12:
                length_score = 12
            elif avg_sentence_length >= 10:
                length_score = 8
            else:
                length_score = 5
            
            # 3. Uso de entidades (15%)
            entity_count = stats.get('entity_count', 0)
            entity_score = min(15, (entity_count / max(1, stats.get('total_sentences', 1))) * 15)
            
            # 4. Proporción de sustantivos (refleja concreción) (15%)
            noun_count = stats.get('noun_count', 0)
            total_words = stats.get('total_words', 1)
            noun_ratio = noun_count / total_words
            noun_score = min(15, noun_ratio * 30)
            
            # 5. Proporción de verbos (refleja dinamismo) (10%)
            verb_count = stats.get('verb_count', 0)
            verb_ratio = verb_count / total_words
            verb_score = min(10, verb_ratio * 25)
            
            # 6. Presencia de sección de análisis (25%)
            has_analysis = any(s['name'] in ['Análisis', 'Discusión'] for s in sections)
            analysis_score = 25 if has_analysis else 10
            
            score = diversity_score + length_score + entity_score + noun_score + verb_score + analysis_score
            
            details = {
                'lexical_diversity': round(lexical_diversity, 3),
                'avg_sentence_length': round(avg_sentence_length, 2),
                'entity_density': round(entity_count / max(1, stats.get('total_sentences', 1)), 3),
                'noun_ratio': round(noun_ratio, 3),
                'verb_ratio': round(verb_ratio, 3),
                'has_analysis_section': has_analysis,
                'component_scores': {
                    'diversity': round(diversity_score, 2),
                    'length': round(length_score, 2),
                    'entities': round(entity_score, 2),
                    'nouns': round(noun_score, 2),
                    'verbs': round(verb_score, 2),
                    'analysis': round(analysis_score, 2)
                }
            }
            
            return {
                'score': min(100, score),
                'max_score': max_score,
                'details': details
            }
            
        except Exception as e:
            logger.error(f"Error in level 3 evaluation: {str(e)}")
            return {
                'score': 60.0,
                'max_score': max_score,
                'details': {'error': str(e)}
            }
    
    def _create_text_chunks(self, text: str, chunk_size: int = 200, 
                           overlap: int = 50) -> List[str]:
        """Divide texto en chunks para análisis"""
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), chunk_size - overlap):
            chunk = ' '.join(words[i:i + chunk_size])
            if len(chunk.strip()) > 50:  # Mínimo 50 caracteres
                chunks.append(chunk)
        
        return chunks
    
    def _calculate_section_scores(self, sections: List[Dict], 
                                  level1: Dict, level2: Dict, 
                                  level3: Dict) -> Dict[str, float]:
        """Calcula puntaje individual por sección"""
        section_scores = {}
        
        for section in sections:
            section_name = section['name']
            
            # Combinar scores de los 3 niveles
            completeness = level1['details']['section_completeness'].get(section_name, 50)
            
            # Puntaje simple por sección
            section_scores[section_name] = round((completeness + level2['score'] + level3['score']) / 3, 2)
        
        return section_scores
