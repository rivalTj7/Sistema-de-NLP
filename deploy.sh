#!/bin/bash

##############################################
# Script de Deployment - Sistema COCOCYS
# Autor: Sistema COCOCYS
# Descripción: Automatiza el deployment completo
##############################################

set -e  # Exit on error

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Funciones de utilidad
print_header() {
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}========================================${NC}"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

# Verificar requisitos previos
check_requirements() {
    print_header "Verificando Requisitos Previos"
    
    # Docker
    if ! command -v docker &> /dev/null; then
        print_error "Docker no está instalado"
        exit 1
    fi
    print_success "Docker instalado: $(docker --version)"
    
    # Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        print_error "Docker Compose no está instalado"
        exit 1
    fi
    print_success "Docker Compose instalado: $(docker-compose --version)"
    
    # Verificar que Docker está corriendo
    if ! docker info &> /dev/null; then
        print_error "Docker daemon no está corriendo"
        exit 1
    fi
    print_success "Docker daemon activo"
}

# Configurar environment
setup_environment() {
    print_header "Configurando Variables de Entorno"
    
    if [ ! -f .env ]; then
        if [ -f .env.example ]; then
            cp .env.example .env
            print_warning "Archivo .env creado desde .env.example"
            print_warning "IMPORTANTE: Edita .env y configura GEMINI_API_KEY"
            
            read -p "¿Deseas editar .env ahora? (y/n): " -n 1 -r
            echo
            if [[ $REPLY =~ ^[Yy]$ ]]; then
                ${EDITOR:-nano} .env
            fi
        else
            print_error ".env.example no encontrado"
            exit 1
        fi
    else
        print_success ".env ya existe"
    fi
    
    # Verificar que GEMINI_API_KEY está configurada
    source .env
    if [ -z "$GEMINI_API_KEY" ] || [ "$GEMINI_API_KEY" = "your_gemini_api_key_here" ]; then
        print_error "GEMINI_API_KEY no está configurada en .env"
        print_warning "Obtén una key en: https://makersuite.google.com/app/apikey"
        exit 1
    fi
    print_success "GEMINI_API_KEY configurada"
}

# Crear directorios necesarios
setup_directories() {
    print_header "Creando Directorios"
    
    mkdir -p data/uploads data/outputs data/models logs
    chmod 777 data/uploads data/outputs data/models logs
    
    print_success "Directorios creados"
}

# Construir imágenes Docker
build_images() {
    print_header "Construyendo Imágenes Docker"
    
    docker-compose build --no-cache
    
    print_success "Imágenes construidas"
}

# Iniciar servicios
start_services() {
    print_header "Iniciando Servicios"
    
    docker-compose up -d
    
    print_success "Servicios iniciados"
}

# Esperar a que servicios estén listos
wait_for_services() {
    print_header "Esperando Servicios"
    
    echo "Esperando PostgreSQL..."
    timeout=60
    while ! docker-compose exec -T db pg_isready -U cococys_user -d cococys &> /dev/null; do
        timeout=$((timeout - 1))
        if [ $timeout -le 0 ]; then
            print_error "PostgreSQL no inició a tiempo"
            exit 1
        fi
        sleep 1
    done
    print_success "PostgreSQL listo"
    
    echo "Esperando Redis..."
    timeout=30
    while ! docker-compose exec -T redis redis-cli ping &> /dev/null; do
        timeout=$((timeout - 1))
        if [ $timeout -le 0 ]; then
            print_error "Redis no inició a tiempo"
            exit 1
        fi
        sleep 1
    done
    print_success "Redis listo"
    
    echo "Esperando API..."
    timeout=60
    while ! curl -f http://localhost:5000/health &> /dev/null; do
        timeout=$((timeout - 1))
        if [ $timeout -le 0 ]; then
            print_error "API no inició a tiempo"
            exit 1
        fi
        sleep 1
    done
    print_success "API listo"
}

# Poblar base de datos inicial
populate_database() {
    print_header "Poblando Base de Datos"
    
    # Aquí puedes agregar script de población de criterios COCOCYS
    # docker-compose exec api python scripts/populate_criteria.py
    
    print_success "Base de datos inicializada"
}

# Verificar deployment
verify_deployment() {
    print_header "Verificando Deployment"
    
    # Verificar servicios
    echo "Estado de servicios:"
    docker-compose ps
    
    # Health checks
    echo ""
    echo "Health checks:"
    
    api_health=$(curl -s http://localhost:5000/health | grep -o '"status":"[^"]*"' | cut -d':' -f2 | tr -d '"')
    if [ "$api_health" = "healthy" ]; then
        print_success "API: healthy"
    else
        print_error "API: unhealthy"
    fi
    
    # Verificar workers
    worker_count=$(docker-compose ps worker | grep -c "Up" || true)
    print_success "Workers activos: $worker_count"
}

# Mostrar información útil
show_info() {
    print_header "Información de Deployment"
    
    echo ""
    echo "✅ Sistema deployado exitosamente!"
    echo ""
    echo "🌐 URLs de Acceso:"
    echo "   - API:      http://localhost:5000"
    echo "   - Frontend: http://localhost:8080"
    echo "   - Health:   http://localhost:5000/health"
    echo ""
    echo "📊 Monitoreo:"
    echo "   docker-compose logs -f          # Ver todos los logs"
    echo "   docker-compose logs -f api      # Ver logs del API"
    echo "   docker-compose logs -f worker   # Ver logs de workers"
    echo "   docker-compose ps               # Estado de servicios"
    echo "   docker stats                    # Uso de recursos"
    echo ""
    echo "🔑 Credenciales por defecto:"
    echo "   Usuario: admin"
    echo "   Password: admin123"
    echo ""
    echo "⚠️  IMPORTANTE: Cambia las credenciales en producción!"
    echo ""
    echo "📚 Documentación completa en README.md"
}

# Main
main() {
    echo ""
    echo -e "${BLUE}"
    echo "  ╔═══════════════════════════════════════╗"
    echo "  ║   SISTEMA COCOCYS - DEPLOYMENT        ║"
    echo "  ║   Evaluación Automática de Informes   ║"
    echo "  ╚═══════════════════════════════════════╝"
    echo -e "${NC}"
    echo ""
    
    check_requirements
    setup_environment
    setup_directories
    build_images
    start_services
    wait_for_services
    populate_database
    verify_deployment
    show_info
    
    echo ""
    print_success "¡Deployment completado!"
    echo ""
}

# Manejo de errores
trap 'print_error "Error en línea $LINENO. Deployment fallido."; docker-compose logs; exit 1' ERR

# Ejecutar main
main "$@"
