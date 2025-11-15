"""
Database Layer - SQLAlchemy ORM
Sistema COCOCYS
"""
import os
import sys
from contextlib import contextmanager
from datetime import datetime
from typing import List, Optional, Dict, Any

from sqlalchemy import (
    create_engine, Column, Integer, String, Text, Float, Boolean, 
    DateTime, ForeignKey, JSON, CheckConstraint, UniqueConstraint,
    Index, func
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker, Session
from sqlalchemy.dialects.postgresql import UUID, INET, ARRAY
from pgvector.sqlalchemy import Vector
import uuid

# Agregar shared al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from shared.config import Config

# Base para modelos
Base = declarative_base()

# Engine y session factory
engine = create_engine(
    Config.DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    echo=False  # True para debug SQL
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# ==========================================
# MODELOS ORM
# ==========================================

class User(Base):
    """Modelo de Usuario"""
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255))
    role = Column(
        String(50), 
        nullable=False, 
        default='student',
        server_default='student'
    )
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime)
    is_active = Column(Boolean, default=True)
    
    # Relaciones
    documents = relationship('Document', back_populates='user', cascade='all, delete-orphan')
    audit_logs = relationship('AuditLog', back_populates='user')
    
    __table_args__ = (
        CheckConstraint("role IN ('student', 'teacher', 'admin')", name='valid_role'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'full_name': self.full_name,
            'role': self.role,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'is_active': self.is_active
        }


class Document(Base):
    """Modelo de Documento"""
    __tablename__ = 'documents'
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(UUID(as_uuid=True), default=uuid.uuid4, unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    filename = Column(String(500), nullable=False)
    original_filename = Column(String(500), nullable=False)
    file_type = Column(String(10), nullable=False)
    file_size = Column(Integer, nullable=False)
    file_path = Column(Text, nullable=False)
    upload_date = Column(DateTime, default=datetime.utcnow)
    status = Column(String(50), default='uploaded', index=True)
    word_count = Column(Integer)
    page_count = Column(Integer)
    requires_ocr = Column(Boolean, default=False)
    metadata = Column(JSON)
    
    # Relaciones
    user = relationship('User', back_populates='documents')
    analyses = relationship('Analysis', back_populates='document', cascade='all, delete-orphan')
    
    __table_args__ = (
        CheckConstraint("file_type IN ('pdf', 'docx')", name='valid_file_type'),
        CheckConstraint(
            "status IN ('uploaded', 'queued', 'processing', 'completed', 'failed')",
            name='valid_document_status'
        ),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'uuid': str(self.uuid),
            'user_id': self.user_id,
            'filename': self.filename,
            'original_filename': self.original_filename,
            'file_type': self.file_type,
            'file_size': self.file_size,
            'upload_date': self.upload_date.isoformat() if self.upload_date else None,
            'status': self.status,
            'word_count': self.word_count,
            'page_count': self.page_count,
            'requires_ocr': self.requires_ocr,
            'metadata': self.metadata
        }


class Analysis(Base):
    """Modelo de Análisis"""
    __tablename__ = 'analyses'
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey('documents.id', ondelete='CASCADE'), nullable=False, index=True)
    job_id = Column(String(100), unique=True, nullable=False, index=True)
    status = Column(String(50), default='queued', index=True)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    processing_time_seconds = Column(Float)
    error_message = Column(Text)
    
    # Resultados de evaluación
    score_completeness = Column(Float)
    score_relevance = Column(Float)
    score_depth = Column(Float)
    score_global = Column(Float)
    
    # Detalles por sección
    sections_detected = Column(JSON)
    sections_scores = Column(JSON)
    
    # Retroalimentación
    feedback_text = Column(Text)
    recommendations = Column(JSON)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relaciones
    document = relationship('Document', back_populates='analyses')
    reports = relationship('Report', back_populates='analysis', cascade='all, delete-orphan')
    
    __table_args__ = (
        CheckConstraint(
            "status IN ('queued', 'processing', 'completed', 'failed')",
            name='valid_analysis_status'
        ),
    )
    
    def to_dict(self, include_feedback=True):
        result = {
            'id': self.id,
            'document_id': self.document_id,
            'job_id': self.job_id,
            'status': self.status,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'processing_time_seconds': self.processing_time_seconds,
            'error_message': self.error_message,
            'scores': {
                'completeness': self.score_completeness,
                'relevance': self.score_relevance,
                'depth': self.score_depth,
                'global': self.score_global
            } if self.score_global is not None else None,
            'sections_detected': self.sections_detected,
            'sections_scores': self.sections_scores,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        
        if include_feedback:
            result['feedback_text'] = self.feedback_text
            result['recommendations'] = self.recommendations
        
        return result


class CococysCriterion(Base):
    """Modelo de Criterio COCOCYS"""
    __tablename__ = 'cococys_criteria'
    
    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(100), nullable=False, index=True)
    level = Column(Integer, nullable=False, index=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    weight = Column(Float, default=1.0)
    
    # Embedding semántico
    embedding = Column(Vector(384))
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        CheckConstraint("level IN (1, 2, 3)", name='valid_level'),
        Index('idx_embedding_cosine', 'embedding', postgresql_using='ivfflat', 
              postgresql_ops={'embedding': 'vector_cosine_ops'}),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'category': self.category,
            'level': self.level,
            'code': self.code,
            'title': self.title,
            'description': self.description,
            'weight': self.weight,
            'is_active': self.is_active
        }


class Report(Base):
    """Modelo de Reporte Generado"""
    __tablename__ = 'reports'
    
    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey('analyses.id', ondelete='CASCADE'), nullable=False, index=True)
    format = Column(String(10), nullable=False)
    file_path = Column(Text, nullable=False)
    file_size = Column(Integer)
    generated_at = Column(DateTime, default=datetime.utcnow)
    
    # Relaciones
    analysis = relationship('Analysis', back_populates='reports')
    
    __table_args__ = (
        CheckConstraint("format IN ('html', 'pdf', 'docx')", name='valid_format'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'analysis_id': self.analysis_id,
            'format': self.format,
            'file_size': self.file_size,
            'generated_at': self.generated_at.isoformat() if self.generated_at else None
        }


class AuditLog(Base):
    """Modelo de Log de Auditoría"""
    __tablename__ = 'audit_logs'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'), index=True)
    action = Column(String(100), nullable=False)
    entity_type = Column(String(50))
    entity_id = Column(Integer)
    details = Column(JSON)
    ip_address = Column(INET)
    user_agent = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relaciones
    user = relationship('User', back_populates='audit_logs')
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'action': self.action,
            'entity_type': self.entity_type,
            'entity_id': self.entity_id,
            'details': self.details,
            'ip_address': str(self.ip_address) if self.ip_address else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class SystemConfig(Base):
    """Modelo de Configuración del Sistema"""
    __tablename__ = 'system_config'
    
    key = Column(String(100), primary_key=True)
    value = Column(Text, nullable=False)
    description = Column(Text)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'key': self.key,
            'value': self.value,
            'description': self.description,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


# ==========================================
# FUNCIONES DE ACCESO A DATOS (DAO)
# ==========================================

@contextmanager
def get_db_session():
    """Context manager para obtener sesión de BD"""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db():
    """Inicializa la base de datos (crea tablas si no existen)"""
    Base.metadata.create_all(bind=engine)


# ==========================================
# QUERIES COMUNES (Repository Pattern)
# ==========================================

class UserRepository:
    """Repositorio para operaciones con usuarios"""
    
    @staticmethod
    def get_by_id(session: Session, user_id: int) -> Optional[User]:
        return session.query(User).filter(User.id == user_id).first()
    
    @staticmethod
    def get_by_username(session: Session, username: str) -> Optional[User]:
        return session.query(User).filter(User.username == username).first()
    
    @staticmethod
    def get_by_email(session: Session, email: str) -> Optional[User]:
        return session.query(User).filter(User.email == email).first()
    
    @staticmethod
    def create(session: Session, user_data: dict) -> User:
        user = User(**user_data)
        session.add(user)
        session.flush()
        return user
    
    @staticmethod
    def update_last_login(session: Session, user_id: int):
        user = UserRepository.get_by_id(session, user_id)
        if user:
            user.last_login = datetime.utcnow()
            session.flush()


class DocumentRepository:
    """Repositorio para operaciones con documentos"""
    
    @staticmethod
    def get_by_id(session: Session, doc_id: int) -> Optional[Document]:
        return session.query(Document).filter(Document.id == doc_id).first()
    
    @staticmethod
    def get_by_uuid(session: Session, doc_uuid: str) -> Optional[Document]:
        return session.query(Document).filter(Document.uuid == doc_uuid).first()
    
    @staticmethod
    def get_by_user(session: Session, user_id: int, limit: int = 50) -> List[Document]:
        return session.query(Document)\
            .filter(Document.user_id == user_id)\
            .order_by(Document.upload_date.desc())\
            .limit(limit)\
            .all()
    
    @staticmethod
    def create(session: Session, doc_data: dict) -> Document:
        doc = Document(**doc_data)
        session.add(doc)
        session.flush()
        return doc
    
    @staticmethod
    def update_status(session: Session, doc_id: int, status: str):
        doc = DocumentRepository.get_by_id(session, doc_id)
        if doc:
            doc.status = status
            session.flush()


class AnalysisRepository:
    """Repositorio para operaciones con análisis"""
    
    @staticmethod
    def get_by_id(session: Session, analysis_id: int) -> Optional[Analysis]:
        return session.query(Analysis).filter(Analysis.id == analysis_id).first()
    
    @staticmethod
    def get_by_job_id(session: Session, job_id: str) -> Optional[Analysis]:
        return session.query(Analysis).filter(Analysis.job_id == job_id).first()
    
    @staticmethod
    def get_by_document(session: Session, doc_id: int) -> Optional[Analysis]:
        return session.query(Analysis)\
            .filter(Analysis.document_id == doc_id)\
            .order_by(Analysis.created_at.desc())\
            .first()
    
    @staticmethod
    def create(session: Session, analysis_data: dict) -> Analysis:
        analysis = Analysis(**analysis_data)
        session.add(analysis)
        session.flush()
        return analysis
    
    @staticmethod
    def update_status(session: Session, job_id: str, status: str, **kwargs):
        analysis = AnalysisRepository.get_by_job_id(session, job_id)
        if analysis:
            analysis.status = status
            analysis.updated_at = datetime.utcnow()
            
            if status == 'processing' and not analysis.started_at:
                analysis.started_at = datetime.utcnow()
            elif status in ['completed', 'failed']:
                analysis.completed_at = datetime.utcnow()
                if analysis.started_at:
                    delta = analysis.completed_at - analysis.started_at
                    analysis.processing_time_seconds = delta.total_seconds()
            
            for key, value in kwargs.items():
                if hasattr(analysis, key):
                    setattr(analysis, key, value)
            
            session.flush()
            return analysis


class CriterionRepository:
    """Repositorio para criterios COCOCYS"""
    
    @staticmethod
    def get_by_id(session: Session, criterion_id: int) -> Optional[CococysCriterion]:
        return session.query(CococysCriterion).filter(CococysCriterion.id == criterion_id).first()
    
    @staticmethod
    def get_by_code(session: Session, code: str) -> Optional[CococysCriterion]:
        return session.query(CococysCriterion).filter(CococysCriterion.code == code).first()
    
    @staticmethod
    def get_by_level(session: Session, level: int) -> List[CococysCriterion]:
        return session.query(CococysCriterion)\
            .filter(CococysCriterion.level == level, CococysCriterion.is_active == True)\
            .all()
    
    @staticmethod
    def search_similar(session: Session, embedding: List[float], threshold: float = 0.7, limit: int = 5) -> List[tuple]:
        """Búsqueda de criterios similares usando distancia coseno"""
        # Convertir lista a string para SQL
        embedding_str = f"[{','.join(map(str, embedding))}]"
        
        query = f"""
        SELECT 
            id, code, title, description, weight,
            1 - (embedding <=> '{embedding_str}') AS similarity
        FROM cococys_criteria
        WHERE is_active = TRUE
            AND (1 - (embedding <=> '{embedding_str}')) >= {threshold}
        ORDER BY embedding <=> '{embedding_str}'
        LIMIT {limit}
        """
        
        result = session.execute(query)
        return result.fetchall()
    
    @staticmethod
    def create(session: Session, criterion_data: dict) -> CococysCriterion:
        criterion = CococysCriterion(**criterion_data)
        session.add(criterion)
        session.flush()
        return criterion


class AuditLogRepository:
    """Repositorio para logs de auditoría"""
    
    @staticmethod
    def create_log(session: Session, user_id: Optional[int], action: str, 
                   entity_type: Optional[str] = None, entity_id: Optional[int] = None,
                   details: Optional[dict] = None, ip_address: Optional[str] = None,
                   user_agent: Optional[str] = None):
        log = AuditLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent
        )
        session.add(log)
        session.flush()
        return log


# ==========================================
# FUNCIONES DE ESTADÍSTICAS
# ==========================================

def get_user_statistics(session: Session, user_id: int) -> dict:
    """Obtiene estadísticas de un usuario"""
    user = UserRepository.get_by_id(session, user_id)
    if not user:
        return {}
    
    docs = session.query(Document).filter(Document.user_id == user_id).all()
    analyses = session.query(Analysis)\
        .join(Document)\
        .filter(Document.user_id == user_id)\
        .all()
    
    completed = [a for a in analyses if a.status == 'completed']
    
    return {
        'total_documents': len(docs),
        'total_analyses': len(analyses),
        'completed_analyses': len(completed),
        'avg_score': sum(a.score_global for a in completed) / len(completed) if completed else 0,
        'total_words_analyzed': sum(d.word_count for d in docs if d.word_count),
    }


def get_system_statistics(session: Session) -> dict:
    """Obtiene estadísticas globales del sistema"""
    return {
        'total_users': session.query(User).count(),
        'total_documents': session.query(Document).count(),
        'total_analyses': session.query(Analysis).count(),
        'completed_today': session.query(Analysis)\
            .filter(
                Analysis.status == 'completed',
                func.date(Analysis.completed_at) == datetime.utcnow().date()
            ).count(),
        'avg_processing_time': session.query(func.avg(Analysis.processing_time_seconds))\
            .filter(Analysis.status == 'completed')\
            .scalar() or 0
    }
