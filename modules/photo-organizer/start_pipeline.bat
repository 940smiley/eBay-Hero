@echo off
REM Startup script for the Recovered Treasures Inventory Pipeline
REM This script will check prerequisites and launch the batch processor

echo =====================================================
echo  RECOVERED TREASURES INVENTORY PIPELINE
echo =====================================================
echo.
echo This script will:
echo 1. Verify Ollama service is running
echo 2. Process all images from D:\C&D PHOTOS\Inventory-PHOTOS
echo 3. Save results to H:\INVENTORY
echo.
echo Checking prerequisites...
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Check if Ollama is running
python -c "import requests; r = requests.get('http://localhost:11434/api/tags', timeout=5); print('Ollama is running')" >nul 2>&1
if errorlevel 1 (
    echo WARNING: Ollama service is not responding.
    echo Please start Ollama in another terminal with: ollama serve
    echo.
    set /p start_ollama="Should I try to start Ollama? (y/n): "
    if /i "%start_ollama%"=="y" (
        echo Starting Ollama...
        start cmd /k "ollama serve"
        timeout /t 10
    )
)

REM Run the batch processor
echo.
echo Starting inventory processing pipeline...
python D:\C&D PHOTOS\Inventory-PHOTOS\clean-up-inventory-images-directory\batch_processor.py

echo.
echo Processing completed!
pause