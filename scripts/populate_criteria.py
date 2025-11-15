#!/usr/bin/env python3
"""
Script para poblar la base de datos con criterios COCOCYS
Sistema COCOCYS - Evaluación de Informes de Laboratorio
"""
import os
import sys
import logging
from sentence_transformers import SentenceTransformer

# Agregar paths
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from shared.config import Config
from api.database import get_db_session, CriterionRepository

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Criterios COCOCYS para Química General
COCOCYS_CRITERIA = [
    # NIVEL 1: COMPLETITUD ESTRUCTURAL (Conocimiento)
    {
        'category': 'Estructura',
        'level': 1,
        'code': 'EST-01',
        'title': 'Presencia de Introducción',
        'description': 'El informe debe contener una sección de introducción que contextualice el experimento.',
        'weight': 1.0
    },
    {
        'category': 'Estructura',
        'level': 1,
        'code': 'EST-02',
        'title': 'Presencia de Objetivos',
        'description': 'El informe debe incluir objetivos claros y específicos del experimento.',
        'weight': 1.0
    },
    {
        'category': 'Estructura',
        'level': 1,
        'code': 'EST-03',
        'title': 'Presencia de Marco Teórico',
        'description': 'Debe existir una sección de marco teórico o fundamento teórico.',
        'weight': 1.0
    },
    {
        'category': 'Estructura',
        'level': 1,
        'code': 'EST-04',
        'title': 'Presencia de Metodología',
        'description': 'El informe debe describir la metodología o procedimiento experimental seguido.',
        'weight': 1.0
    },
    {
        'category': 'Estructura',
        'level': 1,
        'code': 'EST-05',
        'title': 'Presencia de Resultados',
        'description': 'Debe incluir una sección de resultados con datos obtenidos.',
        'weight': 1.0
    },
    {
        'category': 'Estructura',
        'level': 1,
        'code': 'EST-06',
        'title': 'Presencia de Conclusiones',
        'description': 'El informe debe contener conclusiones derivadas del experimento.',
        'weight': 1.0
    },
    {
        'category': 'Estructura',
        'level': 1,
        'code': 'EST-07',
        'title': 'Presencia de Bibliografía',
        'description': 'Debe incluir referencias bibliográficas consultadas.',
        'weight': 0.8
    },

    # NIVEL 2: PERTINENCIA PEDAGÓGICA (Comprensión)
    {
        'category': 'Pertinencia',
        'level': 2,
        'code': 'PER-01',
        'title': 'Definición de conceptos químicos básicos',
        'description': 'El marco teórico debe definir conceptos químicos fundamentales relevantes al experimento, como mol, concentración molar, reactivo limitante, estequiometría.',
        'weight': 1.2
    },
    {
        'category': 'Pertinencia',
        'level': 2,
        'code': 'PER-02',
        'title': 'Explicación de reacciones químicas',
        'description': 'Debe explicar las reacciones químicas involucradas en el experimento, incluyendo ecuaciones balanceadas.',
        'weight': 1.2
    },
    {
        'category': 'Pertinencia',
        'level': 2,
        'code': 'PER-03',
        'title': 'Descripción de propiedades de reactivos',
        'description': 'El informe debe describir propiedades físicas y químicas de los reactivos utilizados.',
        'weight': 1.0
    },
    {
        'category': 'Pertinencia',
        'level': 2,
        'code': 'PER-04',
        'title': 'Justificación del procedimiento experimental',
        'description': 'La metodología debe justificar por qué se siguieron los pasos específicos del experimento.',
        'weight': 1.1
    },
    {
        'category': 'Pertinencia',
        'level': 2,
        'code': 'PER-05',
        'title': 'Presentación organizada de datos',
        'description': 'Los resultados deben presentarse de forma organizada mediante tablas, gráficas o esquemas.',
        'weight': 1.0
    },
    {
        'category': 'Pertinencia',
        'level': 2,
        'code': 'PER-06',
        'title': 'Cálculos estequiométricos correctos',
        'description': 'Los cálculos químicos (estequiométricos, de concentración, etc.) deben estar correctamente desarrollados.',
        'weight': 1.3
    },
    {
        'category': 'Pertinencia',
        'level': 2,
        'code': 'PER-07',
        'title': 'Relación entre objetivos y resultados',
        'description': 'Los resultados deben relacionarse directamente con los objetivos planteados.',
        'weight': 1.2
    },
    {
        'category': 'Pertinencia',
        'level': 2,
        'code': 'PER-08',
        'title': 'Uso de terminología química apropiada',
        'description': 'El informe debe utilizar terminología química técnica y precisa.',
        'weight': 1.0
    },
    {
        'category': 'Pertinencia',
        'level': 2,
        'code': 'PER-09',
        'title': 'Identificación de variables experimentales',
        'description': 'Debe identificar variables independientes, dependientes y controladas en el experimento.',
        'weight': 1.1
    },
    {
        'category': 'Pertinencia',
        'level': 2,
        'code': 'PER-10',
        'title': 'Aplicación de leyes químicas',
        'description': 'El marco teórico debe mencionar leyes químicas aplicables (ley de conservación de masa, ley de proporciones definidas, etc.).',
        'weight': 1.2
    },

    # NIVEL 3: PROFUNDIDAD DE ANÁLISIS (Síntesis)
    {
        'category': 'Análisis',
        'level': 3,
        'code': 'ANA-01',
        'title': 'Interpretación de resultados experimentales',
        'description': 'Los resultados deben interpretarse explicando qué significan los datos obtenidos.',
        'weight': 1.4
    },
    {
        'category': 'Análisis',
        'level': 3,
        'code': 'ANA-02',
        'title': 'Comparación con valores teóricos',
        'description': 'Debe comparar resultados experimentales con valores teóricos o de la literatura.',
        'weight': 1.3
    },
    {
        'category': 'Análisis',
        'level': 3,
        'code': 'ANA-03',
        'title': 'Análisis de fuentes de error',
        'description': 'El informe debe identificar y analizar posibles fuentes de error experimental.',
        'weight': 1.3
    },
    {
        'category': 'Análisis',
        'level': 3,
        'code': 'ANA-04',
        'title': 'Cálculo de porcentaje de error',
        'description': 'Debe calcular el porcentaje de error entre valores experimentales y teóricos.',
        'weight': 1.2
    },
    {
        'category': 'Análisis',
        'level': 3,
        'code': 'ANA-05',
        'title': 'Discusión de observaciones experimentales',
        'description': 'Debe discutir observaciones durante el experimento (cambios de color, temperatura, precipitados, etc.).',
        'weight': 1.3
    },
    {
        'category': 'Análisis',
        'level': 3,
        'code': 'ANA-06',
        'title': 'Relacionar teoría con práctica',
        'description': 'El análisis debe conectar los conceptos teóricos con los resultados prácticos obtenidos.',
        'weight': 1.4
    },
    {
        'category': 'Análisis',
        'level': 3,
        'code': 'ANA-07',
        'title': 'Conclusiones fundamentadas',
        'description': 'Las conclusiones deben estar fundamentadas en los resultados y análisis realizados.',
        'weight': 1.4
    },
    {
        'category': 'Análisis',
        'level': 3,
        'code': 'ANA-08',
        'title': 'Propuestas de mejora experimental',
        'description': 'El informe debe proponer mejoras o modificaciones al procedimiento experimental.',
        'weight': 1.2
    },
    {
        'category': 'Análisis',
        'level': 3,
        'code': 'ANA-09',
        'title': 'Aplicación de conocimientos a nuevos contextos',
        'description': 'Debe demostrar capacidad de aplicar los conocimientos adquiridos a situaciones nuevas o prácticas.',
        'weight': 1.3
    },
    {
        'category': 'Análisis',
        'level': 3,
        'code': 'ANA-10',
        'title': 'Pensamiento crítico sobre resultados',
        'description': 'El análisis debe mostrar pensamiento crítico al evaluar la validez y confiabilidad de los resultados.',
        'weight': 1.4
    },
    {
        'category': 'Análisis',
        'level': 3,
        'code': 'ANA-11',
        'title': 'Explicación de fenómenos químicos observados',
        'description': 'Debe explicar a nivel molecular o atómico los fenómenos químicos observados durante el experimento.',
        'weight': 1.5
    },
    {
        'category': 'Análisis',
        'level': 3,
        'code': 'ANA-12',
        'title': 'Integración de conceptos químicos',
        'description': 'El análisis debe integrar múltiples conceptos químicos para explicar los resultados.',
        'weight': 1.4
    },

    # CRITERIOS ADICIONALES DE CALIDAD
    {
        'category': 'Presentación',
        'level': 2,
        'code': 'PRE-01',
        'title': 'Claridad en la redacción',
        'description': 'El texto debe ser claro, coherente y fácil de comprender.',
        'weight': 0.9
    },
    {
        'category': 'Presentación',
        'level': 2,
        'code': 'PRE-02',
        'title': 'Uso correcto de unidades',
        'description': 'Debe utilizar correctamente las unidades del Sistema Internacional.',
        'weight': 1.1
    },
    {
        'category': 'Presentación',
        'level': 2,
        'code': 'PRE-03',
        'title': 'Figuras y tablas apropiadas',
        'description': 'Las figuras y tablas deben tener títulos descriptivos y estar referenciadas en el texto.',
        'weight': 1.0
    },
    {
        'category': 'Metodología',
        'level': 2,
        'code': 'MET-01',
        'title': 'Descripción de materiales y equipos',
        'description': 'La metodología debe listar todos los materiales y equipos utilizados.',
        'weight': 0.9
    },
    {
        'category': 'Metodología',
        'level': 2,
        'code': 'MET-02',
        'title': 'Procedimiento detallado y reproducible',
        'description': 'El procedimiento debe ser lo suficientemente detallado para poder replicar el experimento.',
        'weight': 1.1
    },
    {
        'category': 'Metodología',
        'level': 2,
        'code': 'MET-03',
        'title': 'Consideraciones de seguridad',
        'description': 'Debe mencionar precauciones de seguridad tomadas durante el experimento.',
        'weight': 1.0
    }
]


def populate_criteria():
    """Pobla la base de datos con criterios COCOCYS"""
    try:
        logger.info("Iniciando población de criterios COCOCYS...")

        # Cargar modelo de embeddings
        logger.info(f"Cargando modelo de embeddings: {Config.EMBEDDING_MODEL}")
        model = SentenceTransformer(Config.EMBEDDING_MODEL)

        # Conectar a base de datos
        with get_db_session() as session:
            # Limpiar criterios existentes (opcional)
            existing_count = session.query(CriterionRepository.model).count()
            logger.info(f"Criterios existentes en BD: {existing_count}")

            # Insertar criterios
            inserted_count = 0
            updated_count = 0

            for criterion_data in COCOCYS_CRITERIA:
                # Generar embedding del texto
                text_to_embed = f"{criterion_data['title']}. {criterion_data['description']}"
                embedding = model.encode(text_to_embed)

                # Verificar si ya existe (por código)
                existing = session.query(CriterionRepository.model).filter_by(
                    code=criterion_data['code']
                ).first()

                criterion_data['embedding'] = embedding.tolist()

                if existing:
                    # Actualizar
                    for key, value in criterion_data.items():
                        setattr(existing, key, value)
                    updated_count += 1
                    logger.info(f"Actualizado: {criterion_data['code']} - {criterion_data['title']}")
                else:
                    # Crear nuevo
                    CriterionRepository.create(session, criterion_data)
                    inserted_count += 1
                    logger.info(f"Insertado: {criterion_data['code']} - {criterion_data['title']}")

            session.commit()

            logger.info(f"""
            ╔═══════════════════════════════════════════╗
            ║   POBLACIÓN DE CRITERIOS COMPLETADA      ║
            ╠═══════════════════════════════════════════╣
            ║  Criterios insertados: {inserted_count:3d}                ║
            ║  Criterios actualizados: {updated_count:3d}              ║
            ║  Total en BD: {inserted_count + updated_count:3d}                        ║
            ╚═══════════════════════════════════════════╝
            """)

            # Mostrar resumen por categoría
            logger.info("\nResumen por categoría:")
            from sqlalchemy import func
            categories = session.query(
                CriterionRepository.model.category,
                CriterionRepository.model.level,
                func.count(CriterionRepository.model.id)
            ).group_by(
                CriterionRepository.model.category,
                CriterionRepository.model.level
            ).all()

            for category, level, count in categories:
                logger.info(f"  - {category} (Nivel {level}): {count} criterios")

            return True

    except Exception as e:
        logger.error(f"Error poblando criterios: {str(e)}", exc_info=True)
        return False


if __name__ == '__main__':
    logger.info("=" * 60)
    logger.info("SCRIPT DE POBLACIÓN DE CRITERIOS COCOCYS")
    logger.info("=" * 60)

    success = populate_criteria()

    if success:
        logger.info("\n✅ Población completada exitosamente")
        sys.exit(0)
    else:
        logger.error("\n❌ Error durante la población")
        sys.exit(1)
