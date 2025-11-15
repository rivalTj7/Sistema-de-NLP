# 🚀 QUICKSTART - Sistema COCOCYS

## ⚡ Instalación en 5 Minutos

### Paso 1: Requisitos
```bash
# Verifica que tengas Docker instalado
docker --version
docker-compose --version
```

Si no los tienes, instala:
- **Ubuntu/Debian**: `sudo apt-get install docker.io docker-compose`
- **Mac**: Descarga Docker Desktop
- **Windows**: Descarga Docker Desktop

### Paso 2: Obtener Gemini API Key (GRATIS)

1. Ve a: https://makersuite.google.com/app/apikey
2. Click en "Create API Key"
3. Copia la key generada

### Paso 3: Configurar y Desplegar

```bash
# 1. Clonar repositorio (o descomprimir ZIP)
cd cococys-system

# 2. Copiar archivo de configuración
cp .env.example .env

# 3. Editar .env y pegar tu Gemini API Key
nano .env
# Cambiar: GEMINI_API_KEY=your_gemini_api_key_here
# Por:     GEMINI_API_KEY=tu_key_real_aqui
# Guardar: Ctrl+O, Enter, Ctrl+X

# 4. Ejecutar script de deployment
./deploy.sh
```

### Paso 4: ¡Listo! 🎉

El sistema estará disponible en:
- **API**: http://localhost:5000
- **Frontend**: http://localhost:8080

### Paso 5: Probar el Sistema

#### Opción A: Usar CURL
```bash
# 1. Login
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}'

# Copia el "access_token" de la respuesta

# 2. Subir documento
curl -X POST http://localhost:5000/api/documents \
  -H "Authorization: Bearer TU_TOKEN_AQUI" \
  -F "file=@mi_informe.pdf"

# Copia el "job_id" de la respuesta

# 3. Verificar progreso
curl http://localhost:5000/api/analyses/JOB_ID_AQUI \
  -H "Authorization: Bearer TU_TOKEN_AQUI"

# 4. Descargar reporte (cuando status = "completed")
curl -o reporte.pdf \
  "http://localhost:5000/api/reports/ANALYSIS_ID?format=pdf" \
  -H "Authorization: Bearer TU_TOKEN_AQUI"
```

#### Opción B: Usar el Frontend
1. Abrir http://localhost:8080
2. Login con `admin` / `admin123`
3. Subir documento PDF o DOCX
4. Esperar análisis (~2-3 minutos)
5. Descargar reporte

---

## 🛠️ Comandos Útiles

```bash
# Ver logs en tiempo real
docker-compose logs -f

# Ver solo logs del API
docker-compose logs -f api

# Ver estado de servicios
docker-compose ps

# Reiniciar todo
docker-compose restart

# Detener sistema
docker-compose down

# Detener y eliminar datos
docker-compose down -v

# Reconstruir imágenes
docker-compose build --no-cache
docker-compose up -d
```

---

## ❓ Problemas Comunes

### Error: "Cannot connect to Docker daemon"
**Solución**: Inicia Docker
```bash
sudo systemctl start docker
```

### Error: "Address already in use"
**Solución**: Otro servicio usa el puerto 5000
```bash
# Ver qué usa el puerto
sudo lsof -i :5000

# Matar el proceso
sudo kill -9 PID_DEL_PROCESO
```

### Error: "GEMINI_API_KEY not configured"
**Solución**: Verifica que configuraste la key en `.env`
```bash
grep GEMINI_API_KEY .env
```

### Worker no procesa documentos
**Solución**: Ver logs del worker
```bash
docker-compose logs worker

# Reiniciar workers
docker-compose restart worker
```

---

## 📊 Monitoreo

### Ver uso de recursos
```bash
docker stats
```

### Ver logs de base de datos
```bash
docker-compose logs db
```

### Verificar health
```bash
curl http://localhost:5000/health
```

---

## 🔐 Seguridad IMPORTANTE

⚠️ **Antes de ir a producción:**

1. Cambiar contraseña de admin:
```sql
docker-compose exec db psql -U cococys_user -d cococys
UPDATE users SET password_hash = 'nueva_hash' WHERE username = 'admin';
```

2. Cambiar SECRET_KEY en `.env`
```bash
# Generar nueva key
python3 -c "import secrets; print(secrets.token_hex(32))"
# Pegar en .env
```

3. Cambiar password de PostgreSQL en `docker-compose.yml`

4. Habilitar HTTPS con nginx + Let's Encrypt

---

## 🆘 Soporte

- **README completo**: `README.md`
- **Documentación API**: http://localhost:5000/api/docs (cuando esté corriendo)
- **Email**: soporte@cococys.edu.gt

---

## ✅ Checklist de Deployment

- [ ] Docker y Docker Compose instalados
- [ ] Gemini API Key obtenida y configurada
- [ ] `.env` configurado correctamente
- [ ] Script `deploy.sh` ejecutado sin errores
- [ ] Todos los servicios en estado "Up" (`docker-compose ps`)
- [ ] API responde en http://localhost:5000/health
- [ ] Login funciona con admin/admin123
- [ ] Documento de prueba procesado exitosamente

**¡Listo para usar! 🚀**
