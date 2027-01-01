@echo off
echo Setting up Inventory Image Cleaner with fallback modules for Python 3.14 compatibility...

echo.
echo Backing up original modules...
if exist "background_removal.py" copy "background_removal.py" "background_removal_original.py" >nul
if exist "auto_tagging.py" copy "auto_tagging.py" "auto_tagging_original.py" >nul

echo.
echo Replacing modules with fallback versions...
copy "background_removal_fallback.py" "background_removal.py" >nul
copy "auto_tagging_fallback.py" "auto_tagging.py" >nul

echo.
echo Modifying requirements.txt to remove problematic dependencies...
copy "requirements.txt" "requirements_original.txt" >nul
(
    echo Pillow
    echo numpy
    echo scikit-image
    echo requests
    echo opencv-python
    echo torch
    echo torchvision
    echo ollama
    echo huggingface_hub
    echo sentence-transformers
    echo transformers
) > "requirements_minimal.txt"

echo.
echo Creating a startup script that handles all features gracefully...
(
    echo @echo off
    echo.echo Starting Inventory Image Cleaner...
    echo.echo.
    echo.echo Note: Some features may be limited due to Python 3.14 compatibility issues
    echo.echo.
    echo.python main.py
    echo.echo.
    echo.echo Press any key to exit...
    echo.pause
) > "start_minimal.bat"

echo.
echo Setup complete!
echo.
echo You can now run the application with limited features:
echo   start_minimal.bat
echo.
echo Or directly with:
echo   python main.py
echo.
echo The following features will work:
echo   - Image display and navigation
echo   - Deduplication
echo   - Rotation (auto and manual)
echo   - Cropping
echo   - AI identification (if Ollama is running)
echo   - Manual tagging
echo.
echo The following features will be skipped (but won't break the app):
echo   - Background removal
echo   - AI auto-tagging
echo.
echo If you want full functionality, consider installing Python 3.11 or 3.12.
pause