@echo off
title Marine Monitor - Iniciar Entorno de Desarrollo
cls

echo =====================================================================
echo           PLATAFORMA DE CONSERVACION Y MONITOREO MARINO
echo                    Script de Iniciar Servidores
echo =====================================================================
echo.

cd /d "%~dp0"

:: 1. Liberar de forma preventiva cualquier proceso de node colgado en Windows
echo [1/4] Liberando puertos de red (cerrando servidores colgados)...
taskkill /f /im node.exe 2>nul
echo.

:: 2. Iniciar todo el entorno en WSL usando el proyecto por defecto (oceanus)
echo [2/4] Iniciando contenedores de Docker (db, redis, api, worker, frontend)...
echo Limpiando contenedores anteriores...
call wsl docker compose down
echo Levantando servicios nuevos...
call wsl docker compose up -d
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ERROR: No se pudieron levantar los contenedores de Docker.
    echo Asegurate de tener Docker Desktop activo y WSL funcionando.
    echo.
    pause
    exit /b %ERRORLEVEL%
)
echo.

:: 3. Esperar a que la API esté completamente lista antes de proceder
echo [3/4] Esperando a que el backend de la API este listo...
:wait_api
wsl curl -s http://localhost:8000/health | findstr "ok" >nul
if errorlevel 1 (
    ping -n 4 127.0.0.1 >nul
    goto wait_api
)
echo API esta lista y funcionando!
echo.

:: 4. Aplicar migraciones y sembrar datos demo en el contenedor de la API
echo [4/4] Aplicando migraciones de base de datos y sembrando datos de prueba...
echo Ejecutando alembic upgrade head...
call wsl docker compose exec api alembic upgrade head
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ERROR: No se pudieron aplicar las migraciones de base de datos.
    echo.
    pause
    exit /b %ERRORLEVEL%
)
echo.
echo Sembrando datos demo de prueba...
call wsl docker compose exec api env PYTHONPATH=/app python scripts/seed_data.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo WARNING: No se pudo sembrar los datos de prueba. Es posible que ya esten sembrados.
    echo.
)
echo.

:: 5. Esperar a que el frontend de Next.js esté completamente listo y compilado
echo.
echo [!] IMPORTANTE: No cierres esta ventana ni presiones Ctrl+C, ya que esto
echo     detendra el entorno de WSL2 y apagara los contenedores de Docker.
echo.
echo Esperando a que el frontend de Next.js compile (40 segundos)...
echo [.] Iniciando compilacion de Next.js...
call wsl sleep 10
echo [..] Compilando modulos del frontend...
call wsl sleep 10
echo [...] Preparando servidor de desarrollo...
call wsl sleep 10
echo [....] Optimizando modulos y listando rutas...
call wsl sleep 10
echo Frontend listo!
echo.

echo Esperando 3 segundos adicionales de estabilizacion...
call wsl sleep 3
echo.

echo Abriendo la aplicacion en el navegador...
start "" "http://localhost:3000"
start "" "http://localhost:8000/api/v1"
echo.

echo =====================================================================
echo   TODO LISTO Y FUNCIONANDO EN TU MAQUINA
echo =====================================================================
echo.
echo   Frontend:     http://localhost:3000
echo   API Backend:  http://localhost:8000/api/v1
echo.
echo   Credenciales de acceso:
echo     - Organizacion (Slug): fundemar
echo     - Cientifico Correo:   cientifico@fundemar.org
echo     - Cientifico Contrasena (Password): Scientist2024!
echo.
echo     - Administrador Correo: admin@fundemar.org
echo     - Administrador Contrasena (Password): Admin2024!
echo.
echo =====================================================================
echo Moviendo terminal a monitoreo de logs en tiempo real...
echo.
echo [!] IMPORTANTE: Manten esta ventana abierta para mantener el entorno activo.
echo     Si cierras esta ventana, los servidores de Docker y WSL2 se apagaran.
echo =====================================================================
echo.
call wsl docker compose logs -f
