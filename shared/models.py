"""
Modelos de datos compartidos entre API y Workers
"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from datetime import datetime
from enum import Enum


class DocumentStatus(str, Enum):
    """Estados posibles de un documento"""
    UPLOADED = "uploaded"
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class AnalysisStatus(str, Enum):
    """Estados posibles de un análisis"""
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class UserRole(str, Enum):
    """Roles de usuario"""
    STUDENT = "student"
    TEACHER = "teacher"
    ADMIN = "admin"


@dataclass
class Document:
    """Modelo de documento"""
    id: Optional[int] = None
    uuid: Optional[str] = None
    user_id: int = 0
    filename: str = ""
    original_filename: str = ""
    file_type: str = ""
    file_size: int = 0
    file_path: str = ""
    upload_date: Optional[datetime] = None
    status: DocumentStatus = DocumentStatus.UPLOADED
    word_count: Optional[int] = None
    page_count: Optional[int] = None
    requires_ocr: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Section:
    """Modelo de sección detectada en documento"""
    name: str
    content: str
    start_index: int
    end_index: int
    word_count: int
    confidence: float = 1.0


@dataclass
class EvaluationScore:
    """Modelo de puntajes de evaluación"""
    completeness: float = 0.0
    relevance: float = 0.0
    depth: float = 0.0
    global_score: float = 0.0
    
    def calculate_global(self, weights: Dict[str, float] = None):
        """Calcula puntaje global con pesos personalizados"""
        if weights is None:
            weights = {'completeness': 0.25, 'relevance': 0.45, 'depth': 0.30}
        
        self.global_score = (
            self.completeness * weights['completeness'] +
            self.relevance * weights['relevance'] +
            self.depth * weights['depth']
        )
        return self.global_score


@dataclass
class Observation:
    """Modelo de observación pedagógica"""
    type: str  # 'strength' o 'improvement'
    section: str
    text: str
    criterion_code: Optional[str] = None
    example_fragment: Optional[str] = None
    recommendation: Optional[str] = None


@dataclass
class Analysis:
    """Modelo completo de análisis"""
    id: Optional[int] = None
    document_id: int = 0
    job_id: str = ""
    status: AnalysisStatus = AnalysisStatus.QUEUED
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    processing_time_seconds: Optional[float] = None
    error_message: Optional[str] = None
    
    # Resultados
    scores: Optional[EvaluationScore] = None
    sections_detected: List[Section] = field(default_factory=list)
    observations: List[Observation] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    feedback_text: Optional[str] = None
    
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


@dataclass
class CococysCriterion:
    """Modelo de criterio COCOCYS"""
    id: Optional[int] = None
    category: str = ""
    level: int = 1
    code: str = ""
    title: str = ""
    description: str = ""
    weight: float = 1.0
    embedding: Optional[List[float]] = None
    is_active: bool = True


@dataclass
class User:
    """Modelo de usuario"""
    id: Optional[int] = None
    username: str = ""
    email: str = ""
    password_hash: str = ""
    full_name: Optional[str] = None
    role: UserRole = UserRole.STUDENT
    created_at: Optional[datetime] = None
    last_login: Optional[datetime] = None
    is_active: bool = True


# Constantes del sistema
REQUIRED_SECTIONS = [
    'Introducción',
    'Objetivos',
    'Marco Teórico',
    'Metodología',
    'Resultados',
    'Conclusiones',
    'Bibliografía'
]

SECTION_MIN_WORDS = {
    'Introducción': 150,
    'Objetivos': 50,
    'Marco Teórico': 300,
    'Metodología': 200,
    'Resultados': 250,
    'Conclusiones': 150,
    'Bibliografía': 0  # Se valida por número de referencias
}

SECTION_WEIGHTS = {
    'Introducción': 0.10,
    'Objetivos': 0.15,
    'Marco Teórico': 0.15,
    'Metodología': 0.20,
    'Resultados': 0.20,
    'Conclusiones': 0.15,
    'Bibliografía': 0.05
}

SCORE_INTERPRETATION = {
    (85, 100): "Excelente",
    (70, 84): "Bueno",
    (55, 69): "Aceptable",
    (0, 54): "Insuficiente"
}


def get_score_interpretation(score: float) -> str:
    """Obtiene interpretación textual de un puntaje"""
    for (min_score, max_score), interpretation in SCORE_INTERPRETATION.items():
        if min_score <= score <= max_score:
            return interpretation
    return "Indefinido"
