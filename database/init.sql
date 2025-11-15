-- =============================================
-- ESQUEMA DE BASE DE DATOS - SISTEMA COCOCYS
-- =============================================

-- Habilitar extensión pgvector para embeddings
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Tabla de usuarios
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    role VARCHAR(50) DEFAULT 'student' CHECK (role IN ('student', 'teacher', 'admin')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);

CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email);

-- Tabla de documentos
CREATE TABLE IF NOT EXISTS documents (
    id SERIAL PRIMARY KEY,
    uuid UUID DEFAULT uuid_generate_v4() UNIQUE NOT NULL,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    filename VARCHAR(500) NOT NULL,
    original_filename VARCHAR(500) NOT NULL,
    file_type VARCHAR(10) NOT NULL CHECK (file_type IN ('pdf', 'docx')),
    file_size INTEGER NOT NULL,
    file_path TEXT NOT NULL,
    upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(50) DEFAULT 'uploaded' CHECK (
        status IN ('uploaded', 'queued', 'processing', 'completed', 'failed')
    ),
    word_count INTEGER,
    page_count INTEGER,
    requires_ocr BOOLEAN DEFAULT FALSE,
    metadata JSONB
);

CREATE INDEX idx_documents_user ON documents(user_id);
CREATE INDEX idx_documents_status ON documents(status);
CREATE INDEX idx_documents_uuid ON documents(uuid);

-- Tabla de análisis/jobs
CREATE TABLE IF NOT EXISTS analyses (
    id SERIAL PRIMARY KEY,
    document_id INTEGER REFERENCES documents(id) ON DELETE CASCADE,
    job_id VARCHAR(100) UNIQUE NOT NULL,
    status VARCHAR(50) DEFAULT 'queued' CHECK (
        status IN ('queued', 'processing', 'completed', 'failed')
    ),
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    processing_time_seconds FLOAT,
    error_message TEXT,
    
    -- Resultados de evaluación
    score_completeness FLOAT,
    score_relevance FLOAT,
    score_depth FLOAT,
    score_global FLOAT,
    
    -- Detalles por sección
    sections_detected JSONB,
    sections_scores JSONB,
    
    -- Retroalimentación generada
    feedback_text TEXT,
    recommendations JSONB,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_analyses_document ON analyses(document_id);
CREATE INDEX idx_analyses_job ON analyses(job_id);
CREATE INDEX idx_analyses_status ON analyses(status);

-- Tabla de criterios COCOCYS
CREATE TABLE IF NOT EXISTS cococys_criteria (
    id SERIAL PRIMARY KEY,
    category VARCHAR(100) NOT NULL,
    level INTEGER NOT NULL CHECK (level IN (1, 2, 3)),
    code VARCHAR(50) UNIQUE NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    weight FLOAT DEFAULT 1.0,
    
    -- Embedding semántico del criterio
    embedding vector(384),
    
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_criteria_level ON cococys_criteria(level);
CREATE INDEX idx_criteria_category ON cococys_criteria(category);
CREATE INDEX idx_criteria_code ON cococys_criteria(code);

-- Índice vectorial para búsqueda semántica (IVFFlat)
CREATE INDEX ON cococys_criteria USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);

-- Tabla de reportes generados
CREATE TABLE IF NOT EXISTS reports (
    id SERIAL PRIMARY KEY,
    analysis_id INTEGER REFERENCES analyses(id) ON DELETE CASCADE,
    format VARCHAR(10) NOT NULL CHECK (format IN ('html', 'pdf', 'docx')),
    file_path TEXT NOT NULL,
    file_size INTEGER,
    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_reports_analysis ON reports(analysis_id);

-- Tabla de logs/auditoría
CREATE TABLE IF NOT EXISTS audit_logs (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    entity_type VARCHAR(50),
    entity_id INTEGER,
    details JSONB,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_logs_user ON audit_logs(user_id);
CREATE INDEX idx_logs_created ON audit_logs(created_at);

-- Tabla de configuración del sistema
CREATE TABLE IF NOT EXISTS system_config (
    key VARCHAR(100) PRIMARY KEY,
    value TEXT NOT NULL,
    description TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- =============================================
-- DATOS INICIALES
-- =============================================

-- Usuario admin por defecto (password: admin123)
INSERT INTO users (username, email, password_hash, full_name, role)
VALUES (
    'admin',
    'admin@usac.edu.gt',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5/6fF/7D8Zw6e',
    'Administrador Sistema',
    'admin'
) ON CONFLICT (username) DO NOTHING;

-- Usuario docente de prueba (password: teacher123)
INSERT INTO users (username, email, password_hash, full_name, role)
VALUES (
    'docente1',
    'docente1@usac.edu.gt',
    '$2b$12$rGP9p2K1QjH3W8LxKZFQjO9vwJ5p.3N5F.5JQxGZQVZqN3F5FqK8e',
    'Juan Pérez',
    'teacher'
) ON CONFLICT (username) DO NOTHING;

-- Configuración inicial del sistema
INSERT INTO system_config (key, value, description) VALUES
    ('version', '1.0.0', 'Versión del sistema'),
    ('max_upload_size_mb', '50', 'Tamaño máximo de archivo en MB'),
    ('default_language', 'es', 'Idioma por defecto'),
    ('enable_ocr', 'true', 'Habilitar OCR para PDFs escaneados'),
    ('gemini_rate_limit', '55', 'Límite de peticiones por minuto a Gemini')
ON CONFLICT (key) DO NOTHING;

-- =============================================
-- FUNCIONES ÚTILES
-- =============================================

-- Función para actualizar timestamp automáticamente
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers para actualizar updated_at
CREATE TRIGGER update_analyses_updated_at
    BEFORE UPDATE ON analyses
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_criteria_updated_at
    BEFORE UPDATE ON cococys_criteria
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Función para buscar criterios similares
CREATE OR REPLACE FUNCTION search_similar_criteria(
    query_embedding vector(384),
    similarity_threshold FLOAT DEFAULT 0.7,
    max_results INTEGER DEFAULT 5
)
RETURNS TABLE (
    id INTEGER,
    code VARCHAR(50),
    title VARCHAR(255),
    description TEXT,
    weight FLOAT,
    similarity FLOAT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        c.id,
        c.code,
        c.title,
        c.description,
        c.weight,
        1 - (c.embedding <=> query_embedding) AS similarity
    FROM cococys_criteria c
    WHERE c.is_active = TRUE
        AND (1 - (c.embedding <=> query_embedding)) >= similarity_threshold
    ORDER BY c.embedding <=> query_embedding
    LIMIT max_results;
END;
$$ LANGUAGE plpgsql;

-- Vista para estadísticas de documentos
CREATE OR REPLACE VIEW document_statistics AS
SELECT
    u.username,
    u.full_name,
    COUNT(d.id) AS total_documents,
    COUNT(CASE WHEN a.status = 'completed' THEN 1 END) AS completed_analyses,
    AVG(CASE WHEN a.status = 'completed' THEN a.score_global END) AS avg_score,
    MAX(d.upload_date) AS last_upload
FROM users u
LEFT JOIN documents d ON u.id = d.user_id
LEFT JOIN analyses a ON d.id = a.document_id
WHERE u.role = 'student'
GROUP BY u.id, u.username, u.full_name;

-- =============================================
-- PERMISOS
-- =============================================

GRANT ALL PRIVILEGES ON DATABASE cococys TO cococys_user;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO cococys_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO cococys_user;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO cococys_user;
