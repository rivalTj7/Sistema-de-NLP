#!/bin/bash

echo "🚀 Configurando Frontend COCOCYS..."

# Crear directorios
mkdir -p src/{services,context,app/{login,dashboard,upload,results/\[jobId\]}}

# Crear README
cat > README.md << 'EOF'
# COCOCYS Frontend

Sistema de evaluación inteligente de informes de laboratorio.

## Instalación

```bash
npm install
```

## Configurar Variables

```bash
cp .env.example .env.local
```

Editar `.env.local` con la URL de tu backend.

## Desarrollo

```bash
npm run dev
```

Abre [http://localhost:3000](http://localhost:3000)

## Build

```bash
npm run build
npm start
```

## Estructura

- `src/app/` - Páginas (Next.js App Router)
- `src/services/` - Servicios de API
- `src/context/` - Context API (Auth)
- `src/types/` - TypeScript types
- `src/styles/` - CSS global

## Tecnologías

- Next.js 14
- TypeScript
- Tailwind CSS
- Axios
- Recharts
- Lucide Icons
EOF

echo "✅ Setup completado"
