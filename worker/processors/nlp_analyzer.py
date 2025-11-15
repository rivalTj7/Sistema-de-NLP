"""
NLP Analyzer Processor
Análisis lingüístico con spaCy
"""
import logging
from typing import Dict, List, Any
import spacy
from collections import Counter

logger = logging.getLogger(__name__)


class NLPAnalyzer:
    """Clase para análisis NLP de documentos"""
    
    def __init__(self, model_name: str = 'es_core_news_lg'):
        """
        Inicializa analyzer con modelo de spaCy
        
        Args:
            model_name: Nombre del modelo spaCy (español)
        """
        try:
            self.nlp = spacy.load(model_name)
            logger.info(f"Modelo spaCy cargado: {model_name}")
        except Exception as e:
            logger.error(f"Error cargando modelo spaCy: {str(e)}")
            raise
    
    def analyze(self, text: str) -> Dict[str, Any]:
        """
        Analiza texto con spaCy
        
        Args:
            text: Texto a analizar
            
        Returns:
            {
                'sentences': List[str],
                'tokens': List[str],
                'lemmas': List[str],
                'pos_tags': Dict[str, int],
                'entities': List[Dict],
                'noun_chunks': List[str],
                'statistics': Dict
            }
        """
        try:
            # Procesar con spaCy (limitando tamaño para no saturar memoria)
            max_length = 1000000  # 1M caracteres
            if len(text) > max_length:
                logger.warning(f"Texto muy largo ({len(text)} chars), truncando a {max_length}")
                text = text[:max_length]
            
            doc = self.nlp(text)
            
            # Extraer oraciones
            sentences = [sent.text.strip() for sent in doc.sents]
            
            # Extraer tokens y lemas
            tokens = [token.text for token in doc if not token.is_space]
            lemmas = [token.lemma_ for token in doc if not token.is_space and not token.is_punct]
            
            # POS tags (conteo)
            pos_tags = Counter([token.pos_ for token in doc if not token.is_space])
            
            # Entidades nombradas
            entities = [
                {
                    'text': ent.text,
                    'label': ent.label_,
                    'start': ent.start_char,
                    'end': ent.end_char
                }
                for ent in doc.ents
            ]
            
            # Noun chunks (sintagmas nominales)
            noun_chunks = [chunk.text for chunk in doc.noun_chunks]
            
            # Estadísticas
            statistics = self._calculate_statistics(doc, sentences, tokens, lemmas)
            
            return {
                'sentences': sentences,
                'tokens': tokens,
                'lemmas': lemmas,
                'pos_tags': dict(pos_tags),
                'entities': entities,
                'noun_chunks': noun_chunks,
                'statistics': statistics
            }
            
        except Exception as e:
            logger.error(f"Error in NLP analysis: {str(e)}")
            raise
    
    def _calculate_statistics(self, doc, sentences: List[str], 
                             tokens: List[str], lemmas: List[str]) -> Dict[str, Any]:
        """Calcula estadísticas lingüísticas"""
        
        # Palabras únicas (vocabulario)
        unique_words = len(set([lemma.lower() for lemma in lemmas]))
        
        # Promedio de palabras por oración
        avg_words_per_sentence = len(tokens) / len(sentences) if sentences else 0
        
        # Promedio de caracteres por palabra
        word_lengths = [len(token) for token in tokens if token.isalpha()]
        avg_chars_per_word = sum(word_lengths) / len(word_lengths) if word_lengths else 0
        
        # Conteo de verbos, sustantivos, adjetivos
        verb_count = sum(1 for token in doc if token.pos_ == 'VERB')
        noun_count = sum(1 for token in doc if token.pos_ == 'NOUN')
        adj_count = sum(1 for token in doc if token.pos_ == 'ADJ')
        
        return {
            'total_sentences': len(sentences),
            'total_tokens': len(tokens),
            'total_words': len([t for t in tokens if t.isalpha()]),
            'unique_words': unique_words,
            'lexical_diversity': unique_words / len(lemmas) if lemmas else 0,
            'avg_words_per_sentence': round(avg_words_per_sentence, 2),
            'avg_chars_per_word': round(avg_chars_per_word, 2),
            'verb_count': verb_count,
            'noun_count': noun_count,
            'adj_count': adj_count,
            'entity_count': len(doc.ents)
        }
    
    def extract_keywords(self, text: str, top_n: int = 20) -> List[tuple]:
        """
        Extrae keywords más relevantes (usando frecuencia de lemas)
        
        Args:
            text: Texto a analizar
            top_n: Número de keywords a retornar
            
        Returns:
            Lista de (keyword, frecuencia) ordenada
        """
        try:
            doc = self.nlp(text[:500000])  # Limitar para performance
            
            # Filtrar stopwords y puntuación
            lemmas = [
                token.lemma_.lower()
                for token in doc
                if not token.is_stop
                and not token.is_punct
                and not token.is_space
                and token.is_alpha
                and len(token.text) > 3
            ]
            
            # Contar frecuencias
            lemma_freq = Counter(lemmas)
            
            # Retornar top N
            return lemma_freq.most_common(top_n)
            
        except Exception as e:
            logger.error(f"Error extracting keywords: {str(e)}")
            return []
    
    def get_sentence_embeddings(self, sentences: List[str]) -> List[List[float]]:
        """
        Obtiene embeddings de oraciones usando spaCy
        
        Args:
            sentences: Lista de oraciones
            
        Returns:
            Lista de vectores (embeddings)
        """
        embeddings = []
        
        for sent in sentences:
            doc = self.nlp(sent)
            # Usar vector promedio del documento
            embeddings.append(doc.vector.tolist())
        
        return embeddings
    
    def calculate_readability(self, text: str) -> Dict[str, float]:
        """
        Calcula métricas de legibilidad
        
        Args:
            text: Texto a analizar
            
        Returns:
            Métricas de legibilidad (Flesch, etc.)
        """
        doc = self.nlp(text[:100000])
        
        sentences = list(doc.sents)
        words = [token for token in doc if token.is_alpha]
        
        if not sentences or not words:
            return {'flesch_reading_ease': 0, 'avg_sentence_length': 0}
        
        # Número de sílabas (aproximación simple para español)
        syllable_count = sum(self._count_syllables(token.text) for token in words)
        
        # Fórmula de Flesch adaptada para español
        # Flesch = 206.835 - 1.015 * (palabras/oraciones) - 84.6 * (sílabas/palabras)
        avg_sentence_length = len(words) / len(sentences)
        avg_syllables_per_word = syllable_count / len(words)
        
        flesch = 206.835 - (1.015 * avg_sentence_length) - (84.6 * avg_syllables_per_word)
        flesch = max(0, min(100, flesch))  # Limitar entre 0-100
        
        return {
            'flesch_reading_ease': round(flesch, 2),
            'avg_sentence_length': round(avg_sentence_length, 2),
            'avg_syllables_per_word': round(avg_syllables_per_word, 2)
        }
    
    def _count_syllables(self, word: str) -> int:
        """Cuenta sílabas en una palabra (aproximación para español)"""
        word = word.lower()
        vowels = 'aeiouáéíóúü'
        syllable_count = 0
        previous_was_vowel = False
        
        for char in word:
            is_vowel = char in vowels
            if is_vowel and not previous_was_vowel:
                syllable_count += 1
            previous_was_vowel = is_vowel
        
        return max(1, syllable_count)
