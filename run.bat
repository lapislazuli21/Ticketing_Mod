@echo off
title TicketingMod Print Server Controller
color 0b

echo =====================================================================
echo    ████████╗██╗ ██████╗██╗  ██╗███████╗████████╗██╗███╗   ██╗ ██████╗ 
echo    ╚══██╔══╝██║██╔════╝██║ ██╔╝██╔════╝╚══██╔══╝██║████╗  ██║██╔════╝ 
echo       ██║   ██║██║     █████╔╝ █████╗     ██║   ██║██╔██╗ ██║██║  ███╗
echo       ██║   ██║██║     ██╔═██╗ ██╔══╝     ██║   ██║██║╚██╗██║██║   ██║
echo       ██║   ██║╚██████╗██║  ██╗███████╗   ██║   ██║██║ ╚████║╚██████╔╝
echo       ╚═╝   ╚═╝ ╚═════╝╚═╝  ╚═╝╚══════╝   ╚═╝   ╚═╝╚═╝  ╚═══╝ ╚═════╝ 
echo =====================================================================
echo  [SYSTEM ACTIVE] Modular Bluetooth / ESC-POS Local Print Server V1.0
echo =====================================================================
echo.

cd /d "%~dp0"

:: Step 1: Detect Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python was not found in your system PATH!
    echo [ERROR] Please install Python 3.8+ and check "Add Python to environment variables".
    echo.
    pause
    exit /b
)

:: Step 2: Establish Virtual Environment
if not exist "venv" (
    echo [STATUS] Creating fresh Python Virtual Environment ^(venv^)...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment!
        pause
        exit /b
    )
    echo [SUCCESS] Virtual environment ready.
    echo.
    
    echo [STATUS] Activating venv and upgrading pip...
    call venv\Scripts\activate
    python -m pip install --upgrade pip
    
    echo [STATUS] Installing required dependencies...
    pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to install dependencies!
        pause
        exit /b
    )
    echo [SUCCESS] All packages installed successfully.
    echo.
) else (
    echo [STATUS] Activating existing Python environment ^(venv^)...
    call venv\Scripts\activate
)

:: Step 3: Run the local microservice
echo =====================================================================
echo  [LAUNCH] Booting TicketingMod Desktop Application...
echo  [INFO] A standalone window will appear shortly.
echo  [INFO] Close the standalone window to shut down the server.
echo =====================================================================
echo.

python desktop.py
if %errorlevel% neq 0 (
    echo.
    echo [WARNING] Server shut down or crashed.
    :: Wait 3 seconds so the user can see the error if run manually
    timeout /t 3 /nobreak > nul
)
echo.
